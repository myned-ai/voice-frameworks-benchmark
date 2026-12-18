# /// script
# requires-python = ">=3.11"
# dependencies = ["websockets==15.0.1", "numpy", "matplotlib"]
# ///
"""Concurrency test: N staggered, persistent conversations per framework against simulated providers.

Separate from benchmark.py (single-session mode is untouched). Each level N runs N virtual callers. A caller
opens one WebSocket session, streams 20 ms frames continuously (speech, then digital silence), speaks one
warm-up turn and then its measured turns. Each turn waits for the whole reply and for its playback time at
the client before a short think pause, so the socket is held through complete replies. Callers start at
seeded random offsets. The model services are replaced by compose.concurrency.yaml with paced simulators.
See docs/concurrency.md.
"""

import argparse
import asyncio
import json
import math
import multiprocessing as mp
import os
import platform
import random
import statistics
import struct
import subprocess
import sys
import time
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import replay
import reporting

HERE = Path(__file__).resolve().parent
COMPOSE_FILES = ("compose.yaml", "compose.concurrency.yaml")
SHARED = ("stt", "llm", "tts")
DEFAULT_FRAMEWORKS = ("hf-s2s", "pipecat", "livekit", "voice-pipes-bargein")
# Voiced reply audio from the simulators: 33 characters x 73.7 ms -> 30 Pocket frames of 80 ms (plus 200 ms of
# trailing silence, which is not required for a complete reply).
REPLY_AUDIO_S = 2.4
COMPLETE_SHARE = 0.98
INCOMPLETE_SHARE = 0.9


# ── Client ──────────────────────────────────────────────────


class Session:
    """One persistent conversation: a real-time sender and a receiver that attributes events to the open turn."""

    def __init__(self, socket, opts):
        self.socket = socket
        self.opts = opts
        self.loop = asyncio.get_running_loop()
        self.turn = None  # timeline of the open turn
        self.idle = {}  # events that arrive between turns
        self.pcm = b""
        self.pos = 0
        self.end = 0  # byte of the PCM that is time zero
        self.max_lag_ms = 0.0
        self.expected_bytes = int(opts.reply_audio_s * opts.output_rate) * 2
        samples = opts.output_rate // 100
        self.window_bytes = 2 * samples
        self.samples = samples
        self.threshold = (32768 * 10 ** (opts.threshold_dbfs / 20)) ** 2 * samples

    async def send_loop(self):
        started = self.loop.time()
        seq = 0
        while True:
            scheduled = started + seq * replay.FRAME_SECONDS
            await asyncio.sleep(max(0.0, scheduled - self.loop.time()))
            now = self.loop.time()
            lag_ms = (now - scheduled) * 1000
            self.max_lag_ms = max(self.max_lag_ms, lag_ms)
            turn = self.turn
            chunk = b""
            if turn is not None:
                if self.pos == 0:
                    turn["speech_start"] = now
                if self.pos >= self.end and "speech_end" not in turn:
                    turn["speech_end"] = now
                    turn["speech_finished"].set()
                if self.pos < len(self.pcm):
                    chunk = self.pcm[self.pos:self.pos + replay.FRAME_BYTES]
                    self.pos += replay.FRAME_BYTES
                    turn["max_send_lag_ms"] = max(turn["max_send_lag_ms"], lag_ms)
                    turn["speech_frames_late"] += lag_ms >= replay.FRAME_SECONDS * 1000
            await self.socket.send(replay.input_frame(chunk or bytes(replay.FRAME_BYTES), seq, self.opts.protocol))
            seq += 1

    async def receive_loop(self):
        async for message in self.socket:
            at = self.loop.time()
            turn = self.turn
            sink = turn if turn is not None else self.idle
            try:
                pcm = replay.output_pcm(message, self.opts.protocol, sink)
            except (RuntimeError, ValueError, KeyError) as exc:
                sink.setdefault("protocol_errors", []).append(str(exc)[:200])
                pcm = b""
            if signal := sink.pop("signal", None):
                sink.setdefault("signal_events", []).append((at, signal))
            if mark := sink.pop("mark", None):
                sink.setdefault("endpoint_events", []).append((at, mark))
            if "transcript_events" in sink and len(sink["transcript_events"]) > len(sink.setdefault("transcript_times", [])):
                sink["transcript_times"] += [at] * (len(sink["transcript_events"]) - len(sink["transcript_times"]))
            if not pcm:
                continue
            # The previous reply's trailing silence can land just after a turn opens; no reply can start in its
            # first second of speech, so count that audio as stray.
            if turn is None or at - turn.get("speech_start", at) < 1.0:
                self.idle["stray_pcm_bytes"] = self.idle.get("stray_pcm_bytes", 0) + len(pcm)
                continue
            turn.setdefault("first_pcm", at)
            turn["last_pcm"] = at
            turn["pcm_bytes"] = turn.get("pcm_bytes", 0) + len(pcm)
            if "audible" not in turn:
                pending = turn.setdefault("pending", bytearray())
                pending.extend(pcm)
                while len(pending) >= self.window_bytes and "audible" not in turn:
                    samples = struct.unpack(f"<{self.samples}h", pending[:self.window_bytes])
                    del pending[:self.window_bytes]
                    turn["windows"] = turn.get("windows", 0) + 1
                    if sum(sample * sample for sample in samples) < self.threshold:
                        turn.pop("first_loud", None)
                    elif "first_loud" not in turn:
                        # Heard when playback from the first PCM reaches this window, or when it arrives if later.
                        turn["first_loud"] = max(at, turn["first_pcm"] + (turn["windows"] - 1) / 100)
                    else:
                        turn["audible"] = turn["first_loud"]
            if "audible" in turn and turn["pcm_bytes"] >= COMPLETE_SHARE * self.expected_bytes:
                turn.setdefault("reply_complete", at)
        raise ConnectionError("Server closed the session")

    async def run_turn(self, clip, alive):
        opts = self.opts
        turn = {"max_send_lag_ms": 0.0, "speech_frames_late": 0, "speech_finished": asyncio.Event()}
        self.pcm = clip.speech()
        self.end = 2 * (clip.speech_end_sample - clip.speech_start_sample)
        self.pos = 0
        self.turn = turn
        row = clip.metadata()
        row["speech_audio_ms"] = round(1000 * self.end / (2 * replay.INPUT_RATE), 1)
        try:
            boundary = asyncio.create_task(turn["speech_finished"].wait())
            done, _ = await asyncio.wait({boundary, alive}, timeout=len(self.pcm) / (2 * replay.INPUT_RATE) + opts.timeout,
                                         return_when=asyncio.FIRST_COMPLETED)
            boundary.cancel()
            if alive in done:
                alive.result()
            if not turn["speech_finished"].is_set():
                raise TimeoutError("Input replay did not reach the speech boundary")
            speech_end = turn["speech_end"]
            while True:
                if alive.done():
                    alive.result()
                now = self.loop.time()
                if "audible" not in turn:
                    if now - speech_end > opts.timeout:
                        raise TimeoutError("No audible response by deadline")
                else:
                    if "reply_complete" in turn:
                        break
                    if now - turn["last_pcm"] >= opts.idle_gap:
                        break
                    if now - turn["audible"] > opts.reply_audio_s + opts.timeout:
                        break
                await asyncio.sleep(0.02)
            # A listening user speaks again only after the reply has played out.
            playback_end = turn["first_pcm"] + turn["pcm_bytes"] / (2 * opts.output_rate)
            await asyncio.sleep(max(0.0, playback_end - self.loop.time()))
            row["reply_complete"] = turn["pcm_bytes"] >= INCOMPLETE_SHARE * self.expected_bytes
            if turn["audible"] < speech_end:
                row.update(status="error", error="Audible reply before speech boundary", error_kind="premature_audible")
            elif not row["reply_complete"]:
                row.update(status="error", error="Reply audio incomplete", error_kind="incomplete_reply")
            else:
                row["status"] = "ok"
        except Exception as exc:  # noqa: BLE001 - recorded on the turn
            row.update(status="error", error=f"{type(exc).__name__}: {exc}")
            if alive.done():
                row["error_kind"] = "session_closed"
        finally:
            self.turn = None
        row["turn_end_t"] = self.loop.time()
        speech_end = turn.get("speech_end")
        row["speech_start_t"] = turn.get("speech_start")
        row["speech_end_t"] = speech_end
        if speech_end is not None:
            for field in ("first_pcm", "audible", "reply_complete", "last_pcm"):
                if field in turn:
                    row[f"{field}_ms"] = round((turn[field] - speech_end) * 1000, 3)
            onset = turn.get("audible", math.inf)
            for kind in ("vad_stop", "turn_end"):
                marks = [at for at, mark in turn.get("endpoint_events", []) if mark == kind and at <= onset]
                if marks:
                    row[f"{kind}_ms"] = round((marks[-1] - speech_end) * 1000, 3)
        # Transcripts heard before the audible onset, as in the single-session client.
        events = turn.get("transcript_events", [])
        times = turn.get("transcript_times", [])
        row["transcript_events"] = [event for event, at in zip(events, times) if at <= turn.get("audible", math.inf)]
        row["reply_audio_ms"] = round(1000 * turn.get("pcm_bytes", 0) / (2 * opts.output_rate), 1)
        row["max_send_lag_ms"] = round(turn["max_send_lag_ms"], 3)
        row["speech_frames_late"] = turn["speech_frames_late"]
        if turn.get("protocol_errors"):
            row["protocol_errors"] = turn["protocol_errors"][:5]
        return row


async def caller(spec, opts, clips):
    """Run one virtual caller's warm-up and measured turns on one persistent session."""
    loop = asyncio.get_running_loop()
    await asyncio.sleep(max(0.0, spec["start_at"] - loop.time()))
    rows = []
    base = {"framework": opts.name, "level": opts.level, "pass": opts.pass_number, "caller": spec["caller"]}
    session_info = {**base, "start_late_ms": round((loop.time() - spec["start_at"]) * 1000, 1)}
    turns = [(clips[clip_id], warmup) for clip_id, warmup in spec["turns"]]
    try:
        session_info["connect_t"] = loop.time()
        async with replay.connect(opts.url, compression=None, open_timeout=opts.timeout, max_size=None) as socket:
            server_pid = await asyncio.wait_for(replay.configure(socket, opts), opts.timeout)
            if server_pid is not None:
                session_info["server_pid"] = server_pid
            session_info["ready_t"] = loop.time()
            await asyncio.sleep(opts.session_settle)
            session = Session(socket, opts)
            sender = asyncio.create_task(session.send_loop())
            receiver = asyncio.create_task(session.receive_loop())
            alive = asyncio.ensure_future(asyncio.wait({sender, receiver}, return_when=asyncio.FIRST_COMPLETED))

            async def watch():
                done, _ = await alive
                for task in done:
                    task.result()
                raise ConnectionError("Session task ended")

            watcher = asyncio.create_task(watch())
            try:
                for index, (clip, warmup) in enumerate(turns):
                    row = await session.run_turn(clip, watcher)
                    rows.append({**base, "turn": index, "warmup": warmup, **row})
                    if watcher.done():
                        break
                    await asyncio.sleep(spec["think"][index])
            finally:
                for task in (sender, receiver, watcher, alive):
                    task.cancel()
                await asyncio.gather(sender, receiver, watcher, alive, return_exceptions=True)
            session_info["max_send_lag_ms"] = round(session.max_lag_ms, 3)
            session_info["stray_pcm_bytes"] = session.idle.get("stray_pcm_bytes", 0)
            if session.idle.get("protocol_errors"):
                session_info["idle_protocol_errors"] = session.idle["protocol_errors"][:5]
    except Exception as exc:  # noqa: BLE001 - every failure becomes a recorded session error
        session_info["error"] = f"{type(exc).__name__}: {exc}"[:300]
    session_info["close_t"] = loop.time()
    for index in range(len(rows), len(turns)):
        clip, warmup = turns[index]
        rows.append({**base, "turn": index, "warmup": warmup, **clip.metadata(), "status": "error",
                     "error": f"Session failed: {session_info.get('error', 'ended early')}", "error_kind": "session_failed"})
    return rows, session_info


def worker_main(specs, opts_dict, manifests, queue):
    clips = {clip.id: clip for manifest in manifests for clip in replay.load_clips(Path(manifest))}
    opts = SimpleNamespace(**opts_dict)

    async def run_all():
        return await asyncio.gather(*(caller(spec, opts, clips) for spec in specs))

    try:
        queue.put(("ok", asyncio.run(run_all())))
    except BaseException as exc:  # noqa: BLE001
        queue.put(("error", repr(exc)))


def run_clients(specs, opts_dict, manifests, workers):
    """Spread callers over worker processes so the client never becomes the bottleneck."""
    context = mp.get_context("spawn")
    queue = context.Queue()
    groups = [specs[index::workers] for index in range(workers)]
    processes = [context.Process(target=worker_main, args=(group, opts_dict, manifests, queue), daemon=True)
                 for group in groups if group]
    for process in processes:
        process.start()
    results = []
    errors = []
    for _ in processes:
        status, payload = queue.get()
        if status == "ok":
            results += payload
        else:
            errors.append(payload)
    for process in processes:
        process.join(timeout=30)
    return results, errors


# ── Schedule and analysis ───────────────────────────────────


def block_order(frameworks, pass_number, level_index, seed):
    order = list(frameworks)
    random.Random(seed).shuffle(order)
    offset = (pass_number - 1 + level_index) % len(order)
    return order[offset:] + order[:offset]


def caller_specs(level, turns, clips, warmups, seed, stagger_s, think, start_at):
    """Seeded callers: start offsets, one warm-up then measured clips, and think pauses."""
    rng = random.Random(seed)
    per_caller = math.ceil(turns / level)
    order = clips.copy()
    rng.shuffle(order)
    specs = []
    for index in range(level):
        offset = 0.0 if level == 1 else rng.uniform(0, stagger_s)
        measured = [order[(index * per_caller + turn) % len(order)] for turn in range(per_caller)]
        sequence = [(warmups[index % len(warmups)], True)] + [(clip, False) for clip in measured]
        specs.append({
            "caller": index, "start_at": start_at + offset, "offset_s": round(offset, 3),
            "turns": sequence, "think": [round(rng.uniform(*think), 3) for _ in sequence],
        })
    return specs


def loaded_window(rows):
    """From the moment every caller has begun measured turns to the moment the first caller finishes them."""
    starts, ends = defaultdict(list), defaultdict(list)
    for row in rows:
        if not row["warmup"] and row.get("speech_start_t") is not None:
            starts[row["caller"]].append(row["speech_start_t"])
            ends[row["caller"]].append(row["turn_end_t"])
    if not starts:
        return None
    start = max(min(values) for values in starts.values())
    end = min(max(values) for values in ends.values())
    if end <= start:
        start = min(min(values) for values in starts.values())
        end = max(max(values) for values in ends.values())
    return start, end


def interval_overlap(intervals, start, end):
    """Time-weighted mean and maximum number of open intervals inside [start, end]."""
    edges = []
    for a, b in intervals:
        a, b = max(a, start), min(b, end)
        if b > a:
            edges += [(a, 1), (b, -1)]
    edges.sort()
    level = peak = 0
    area = 0.0
    previous = start
    for at, delta in edges:
        area += level * (at - previous)
        previous = at
        level += delta
        peak = max(peak, level)
    return (area / (end - start) if end > start else 0.0), peak


def mean_in(samples, service, start, end):
    values = [cpu for at, name, _, cpu in samples if name == service and start <= at <= end]
    return (statistics.fmean(values), len(values)) if values else (None, 0)


def peak_mem(samples, service):
    return max((memory for _, name, memory, _ in samples if name == service), default=None)


def analyze_block(rows, sessions, samples, framework_service, adapter, threshold):
    window = loaded_window(rows)
    measured = [row for row in rows if not row["warmup"]]
    outcomes = defaultdict(int)
    for row in measured:
        kind = reporting.outcome(row, threshold)
        outcomes[row.get("error_kind") if kind == "error" and row.get("error_kind") else kind] += 1
    ok = [row for row in measured if reporting.outcome(row, threshold) == "ok"]
    result = {"attempted": len(measured), "ok": len(ok), "outcomes": dict(outcomes),
              "timeouts": sum("deadline" in (row.get("error") or "") for row in measured),
              "max_send_lag_ms": max((row.get("max_send_lag_ms", 0) for row in measured), default=None),
              "session_max_send_lag_ms": max((s.get("max_send_lag_ms", 0) for s in sessions), default=None),
              "late_speech_frames": sum(row.get("speech_frames_late", 0) for row in measured),
              "session_errors": [s["error"] for s in sessions if s.get("error")]}
    pids = [s["server_pid"] for s in sessions if "server_pid" in s]
    if pids:
        # Sessions each server process accepted, most first (shims that report their process id).
        result["sessions_per_process"] = sorted((pids.count(pid) for pid in set(pids)), reverse=True)
        result["sessions_per_process"] += [0] * (int(os.environ.get("FW_PROCESSES", "1")) - len(set(pids)))
    if window:
        start, end = window
        result["window_s"] = round(end - start, 2)
        in_window = [row for row in ok if start <= row["turn_end_t"] <= end]
        result["ok_turns_in_window"] = len(in_window)
        result["ok_turns_per_s"] = len(in_window) / (end - start) if end > start else None
        turns = [(row["speech_start_t"], row["turn_end_t"]) for row in rows if row.get("speech_start_t") is not None]
        speaking = [(row["speech_start_t"], row["speech_end_t"]) for row in rows if row.get("speech_end_t") is not None]
        opened = [(s["ready_t"], s["close_t"]) for s in sessions if s.get("ready_t")]
        result["sessions_open_mean"], result["sessions_open_max"] = interval_overlap(opened, start, end)
        result["turns_active_mean"], result["turns_active_max"] = interval_overlap(turns, start, end)
        result["speaking_mean"], result["speaking_max"] = interval_overlap(speaking, start, end)
        for role, service in (("framework", framework_service), ("adapter", adapter), *((s, s) for s in SHARED)):
            if service:
                cpu, count = mean_in(samples, service, start, end)
                result[f"{role}_cpu_percent"] = cpu
                result[f"{role}_cpu_samples"] = count
                result[f"{role}_peak_mem_bytes"] = peak_mem(samples, service)
    for metric in ("audible_ms", "first_pcm_ms", "turn_end_ms", "reply_complete_ms"):
        values = sorted(row[metric] for row in ok if metric in row)
        if values:
            result[metric] = {"n": len(values), "p50": statistics.median(values), "mean": statistics.fmean(values)}
    return result


# ── Orchestration ───────────────────────────────────────────


class Compose:
    def __init__(self, project, log):
        self.base = ["docker", "compose", "--project-name", project]
        for name in COMPOSE_FILES:
            self.base += ["-f", str(HERE / name)]
        self.base += ["--profile", "*"]
        self.log = log

    def run(self, args, env=None, timeout=300, capture=False):
        import os

        print("\n$ " + subprocess.list2cmdline(args), file=self.log, flush=True)
        result = subprocess.run(self.base + args, env={**os.environ, **(env or {})}, timeout=timeout, check=True,
                                stdout=subprocess.PIPE if capture else self.log, stderr=subprocess.STDOUT, text=True)
        return result.stdout if capture else None

    def containers(self):
        output = self.run(["ps", "--format", "json"], capture=True)
        items = json.loads(output) if output.strip().startswith("[") else [json.loads(line) for line in output.splitlines() if line.strip()]
        return {item["Name"]: item["Service"] for item in items}


def make_sampler(containers, interval):
    import benchmark

    class TimedSampler(benchmark.StatsSampler):
        def sample(self):
            result = self.runner(["docker", "stats", "--no-stream", "--format", "json", *self.containers],
                                 capture_output=True, text=True, timeout=30, check=True)
            at = time.monotonic()
            rows = [(at, self.containers[name], memory, cpu)
                    for name, (memory, cpu) in benchmark.parse_stats(result.stdout).items() if name in self.containers]
            self.samples += rows
            return rows

    return TimedSampler(containers, interval)


def sim_counts(compose, since, save=None):
    """Requests per stand-in model. save gets (recognition request) dicts; a score below 0.8 is an uncertain clip match."""
    output = compose.run(["logs", "--no-color", "--no-log-prefix", "--since", since, *SHARED], capture=True, timeout=60)
    counts = defaultdict(int)
    scores = []
    for line in output.splitlines():
        if line.startswith("SIM "):
            kind, _, payload = line[4:].partition(" ")
            counts[kind] += 1
            if kind == "stt":
                request = json.loads(payload)
                scores.append(request.get("score", 0))
                if save:
                    save(request)
    return {**counts, "stt_low_score": sum(score < 0.8 for score in scores)}


def run_block(compose, target, level, pass_number, args, clips, warmups, raw, blocks, log):
    service = target["compose"]["service"]
    adapter = (target["compose"].get("adapters") or [None])[0]
    env = {**target.get("env", {}), "CONC_SESSIONS": str(level)}
    since = (datetime.now(timezone.utc) - timedelta(seconds=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    info = {"framework": target["name"], "framework_id": target["id"], "level": level, "pass": pass_number}
    print(f"Pass {pass_number} level {level}: {target['name']}", flush=True)
    try:
        if adapter:
            compose.run(["up", "-d", "--wait", "--no-build", "--no-deps", "--force-recreate", adapter], env=env)
        started = time.monotonic()
        compose.run(["up", "-d", "--wait", "--wait-timeout", "600", "--no-build", "--no-deps", "--force-recreate", service],
                    env=env, timeout=660)
        info["start_s"] = round(time.monotonic() - started, 2)
        info["images"] = json.loads(compose.run(["images", "--format", "json"], capture=True))
        services = json.loads(compose.run(["config", "--format", "json"], env=env, capture=True))["services"]
        info["settings"] = {name: services[name] for name in (service, adapter, *SHARED) if name}
    except (subprocess.SubprocessError, OSError) as exc:
        info["startup_error"] = str(exc)
        print(json.dumps(info), file=blocks, flush=True)
        return info
    sampler = None
    try:
        by_name = compose.containers()
        watched = {name: owner for name, owner in by_name.items() if owner in {service, adapter, *SHARED}}
        sampler = make_sampler(watched, args.stats_interval)
        idle = sampler.sample()
        info["idle_mem_bytes"] = {owner: memory for _, owner, memory, _ in idle}
        sampler.start()
        seed = args.seed * 1000 + pass_number * 100 + level
        specs = caller_specs(level, max(args.turns, level * args.turns_per_caller), [c.id for c in clips], [c.id for c in warmups], seed,
                             args.stagger, (args.think_min, args.think_max), time.monotonic() + args.client_spawn_s)
        opts = {"name": target["name"], "level": level, "pass_number": pass_number, "protocol": target["protocol"],
                "url": target["url"], "output_rate": target["output_rate"], "timeout": args.timeout,
                "session_settle": args.session_settle, "threshold_dbfs": args.threshold_dbfs,
                "idle_gap": args.idle_gap, "reply_audio_s": args.reply_audio_s}
        workers = min(level, args.max_workers)
        # start_at values are on time.monotonic(), which is system-wide (QueryPerformanceCounter) on Windows.
        results, errors = run_clients(specs, opts, [str(args.manifest), str(args.warmup_manifest)], workers)
    finally:
        if sampler:
            sampler.stop()
    rows = [row for caller_rows, _ in results for row in caller_rows]
    sessions = [session for _, session in results]
    for row in rows:
        print(json.dumps(row, allow_nan=False), file=raw, flush=True)
    info.update(callers=[{k: s[k] for k in ("caller", "offset_s")} for s in specs], workers=workers,
                worker_errors=errors, sessions=sessions,
                samples=[[round(at, 3), owner, memory, cpu] for at, owner, memory, cpu in sampler.samples])
    info["analysis"] = analyze_block(rows, sessions, sampler.samples, service, adapter, args.coverage_threshold)
    try:
        with (args.output / "stt.jsonl").open("a", encoding="utf-8") as file:
            info["sim_requests"] = sim_counts(compose, since, lambda request: print(json.dumps(
                {"framework": target["name"], "level": level, "pass": pass_number, **request}), file=file))
        compose.run(["logs", "--no-color", "--tail", "40", service], timeout=60)
    except (subprocess.SubprocessError, OSError) as exc:
        info["sim_requests_error"] = str(exc)
    finally:
        compose.run(["stop", service, *([adapter] if adapter else [])], timeout=120)
    print(json.dumps(info), file=blocks, flush=True)
    a = info["analysis"]
    print(f"  ok {a['ok']}/{a['attempted']} onset p50 {a.get('audible_ms', {}).get('p50', float('nan')):.0f} ms "
          f"cpu {a.get('framework_cpu_percent') or float('nan'):.1f}% overlap {a.get('turns_active_mean', 0):.2f} "
          f"sim {info.get('sim_requests')}", flush=True)
    return info


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=HERE / "targets.matched.json")
    parser.add_argument("--framework", action="append", help="Framework ID; repeat. Default: the four compared stacks")
    parser.add_argument("--manifest", type=Path, default=HERE / "runs/human-questions/clips.aligned.json")
    parser.add_argument("--warmup-manifest", type=Path, default=HERE / "runs/human-questions/warmups.aligned.json")
    parser.add_argument("--output", type=Path, help="New directory under runs/, named concurrency-*")
    parser.add_argument("--levels", default="1,2,4,8")
    parser.add_argument("--passes", type=int, default=3)
    parser.add_argument("--only-pass", type=int, help="Run one pass of the --passes schedule (parallel lanes, see lanes.py)")
    parser.add_argument("--only-levels", help="Run only these levels of --levels, comma-separated")
    parser.add_argument("--turns", type=int, default=40, help="Measured turns per framework, level and pass")
    parser.add_argument("--turns-per-caller", type=int, default=0,
                        help="Raise --turns to this many per caller, so every caller overlaps at high levels")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--stagger", type=float, default=12.0, help="Callers start uniformly within this many seconds")
    parser.add_argument("--think-min", type=float, default=0.3)
    parser.add_argument("--think-max", type=float, default=0.9)
    parser.add_argument("--timeout", type=float, default=15)
    parser.add_argument("--idle-gap", type=float, default=1.5, help="Seconds without reply PCM that end an incomplete reply")
    parser.add_argument("--reply-audio-s", type=float, default=REPLY_AUDIO_S)
    parser.add_argument("--session-settle", type=float, default=1)
    parser.add_argument("--threshold-dbfs", type=float, default=-45)
    parser.add_argument("--coverage-threshold", type=float, default=reporting.COVERAGE_THRESHOLD)
    parser.add_argument("--stats-interval", type=float, default=0.5)
    parser.add_argument("--max-workers", type=int, default=4, help="Client processes")
    parser.add_argument("--client-spawn-s", type=float, default=4.0, help="Head start for client processes to spawn")
    parser.add_argument("--build", action="store_true", help="Build the simulator image first")
    parser.add_argument("--report-only", type=Path, help="Rewrite the report of an existing concurrency run")
    args = parser.parse_args()
    if args.report_only:
        import concurrency_report

        concurrency_report.write(args.report_only)
        return 0
    if not args.output or not args.output.name.startswith("concurrency-"):
        parser.error("--output must be a new directory named concurrency-*")
    import benchmark

    targets = benchmark.select_targets(benchmark.load_targets(args.config), args.framework or list(DEFAULT_FRAMEWORKS))
    levels = [int(level) for level in args.levels.split(",")]
    clips = replay.load_clips(args.manifest)
    warmups = replay.load_clips(args.warmup_manifest)
    args.output.mkdir(parents=True, exist_ok=False)
    cpuinfo = Path("/proc/cpuinfo")
    cpu = next((line.split(":", 1)[1].strip() for line in cpuinfo.read_text(encoding="utf-8").splitlines()
                if line.startswith("model name")), None) if cpuinfo.is_file() else None
    meta = {"started_utc": datetime.now(timezone.utc).isoformat(), "host": platform.platform(), "cpu_model": cpu,
            "options": {k: str(v) for k, v in vars(args).items()},
            "targets": targets, "levels": levels, "compose_files": COMPOSE_FILES, "argv": sys.argv}
    (args.output / "run.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    compose = None
    with (args.output / "turns.jsonl").open("w", encoding="utf-8") as raw, \
            (args.output / "blocks.jsonl").open("w", encoding="utf-8") as blocks, \
            (args.output / "docker.log").open("w", encoding="utf-8") as log:
        compose = Compose("vfb-conc-" + uuid4().hex[:8], log)
        try:
            if args.build:
                compose.run(["build", "stt"], timeout=900)
            compose.run(["up", "-d", "--wait", "--no-build", *SHARED], timeout=300)
            images = compose.run(["images", "--format", "json"], capture=True)
            meta["shared_images"] = images
            (args.output / "run.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
            by_id = {target["id"]: target for target in targets}
            for pass_number in [args.only_pass] if args.only_pass else range(1, args.passes + 1):
                for level_index, level in enumerate(levels):
                    if args.only_levels and str(level) not in args.only_levels.split(","):
                        continue
                    for framework in block_order(list(by_id), pass_number, level_index, args.seed):
                        run_block(compose, by_id[framework], level, pass_number, args, clips, warmups, raw, blocks, log)
        finally:
            try:
                compose.run(["logs", "--no-color", "--tail", "50"], timeout=60)
            except (subprocess.SubprocessError, OSError):
                pass
            compose.run(["down"], timeout=180)
            meta["finished_utc"] = datetime.now(timezone.utc).isoformat()
            (args.output / "run.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    import concurrency_report

    concurrency_report.write(args.output)
    print(f"Report: {args.output / 'report.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
