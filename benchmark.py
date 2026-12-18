# /// script
# requires-python = ">=3.11"
# dependencies = ["websockets==15.0.1"]
# ///
"""Run identical speech fixtures against multiple voice framework targets."""

import argparse
import asyncio
import hashlib
import json
import math
import os
import platform
import random
import re
import statistics
import subprocess
import sys
import threading
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from urllib.request import Request, urlopen
from uuid import uuid4

import replay
import reporting

# The system prompt of every stack in this benchmark.
PROMPT = "Answer the question in one short, complete sentence."
UNITS = {"b": 1, "kb": 1e3, "mb": 1e6, "gb": 1e9, "kib": 2**10, "mib": 2**20, "gib": 2**30}


def load_targets(config):
    targets = json.loads(config.read_text(encoding="utf-8"))["targets"]
    if not isinstance(targets, list) or not targets:
        raise ValueError("Expected a nonempty list of targets")
    names = set()
    ids = set()
    for target in targets:
        name = target["name"]
        if not isinstance(name, str) or not name.strip() or name in names or any(c in name for c in "|\r\n"):
            raise ValueError(f"Expected a unique target name without table delimiters: {name!r}")
        names.add(name)
        target_id = target.get("id", re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-"))
        if (
            not isinstance(target_id, str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", target_id)
            or target_id in ids
        ):
            raise ValueError(f"{name}: expected a unique lowercase framework ID: {target_id!r}")
        target["id"] = target_id
        ids.add(target_id)
        if target.get("protocol") not in replay.PROTOCOLS or not target.get("url", "").startswith(("ws://", "wss://")):
            raise ValueError(f"{name}: invalid WebSocket protocol or URL")
        if target.get("output_rate") not in (16_000, 24_000, 48_000):
            raise ValueError(f"{name}: output_rate must match the server (16000, 24000 or 48000)")
        if compose := target.get("compose"):
            if not compose.get("service") or not compose.get("file"):
                raise ValueError(f"{name}: Compose requires file and service")
            if not (config.parent / compose["file"]).is_file():
                raise ValueError(f"{name}: Compose file does not exist")
    return targets


def select_targets(targets, requested):
    if not requested:
        # A target marked "excluded" (with the reason) runs only when selected by --framework.
        return [target for target in targets if not target.get("excluded")]
    available = {target["id"] for target in targets}
    missing = set(requested) - available
    if missing:
        raise ValueError(
            f"Frameworks missing from this config: {', '.join(sorted(missing))}. "
            f"Available: {', '.join(sorted(available))}"
        )
    return [target for target in targets if target["id"] in requested]


def warm_llm(url):
    """Send the one-token request with which Voice Pipes opens every session; returns its time in ms.

    Voice Pipes can't turn its own off, so every framework gets one before it connects (docs/methodology.md).
    """
    body = {"model": "qwen2.5-1.5b-instruct", "temperature": 0, "max_tokens": 1, "stream": False,
            "messages": [{"role": "system", "content": PROMPT}, {"role": "user", "content": "."}]}
    started = time.monotonic()
    with urlopen(Request(url, json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=15) as response:
        response.read()
    return round((time.monotonic() - started) * 1000, 3)


def make_schedule(targets, clips, rounds, seed, partition=False):
    rng = random.Random(seed)
    order = targets.copy()
    rng.shuffle(order)
    if partition:
        if len(clips) < rounds:
            raise ValueError("Partitioned rounds require at least one clip per round")
        sequences = len(targets) * (2 if len(targets) % 2 and len(targets) > 1 else 1)
        if rounds < sequences or rounds % sequences:
            raise ValueError("Partitioned rounds must be a positive multiple of the number of targets, or of twice that "
                             "number when it is odd")
        shuffled = clips.copy()
        rng.shuffle(shuffled)
        # Williams design: offsets 0, +1, -1, +2, ... form a cyclic Latin square in which, for an even number
        # of targets, every target occupies each position once and follows every other target exactly once.
        # An odd number needs the same square again in reverse; then both counts are two.
        positions = [offset // 2 + 1 if offset % 2 else -offset // 2 for offset in range(len(order))]
        for index in range(rounds):
            row = [order[(index + position) % len(order)] for position in positions]
            yield row[::-1] if index % sequences >= len(order) else row, shuffled[index::rounds]
        return
    for index in range(rounds):
        if index and index % len(targets) == 0:
            rng.shuffle(order)
        offset = index % len(targets)
        block = clips.copy()
        rng.shuffle(block)
        yield order[offset:] + order[:offset], block


def compose_command(compose, config, project):
    command = ["docker", "compose", "--project-name", project, "-f", str(config.parent / compose["file"])]
    if compose.get("profile"):
        command += ["--profile", compose["profile"]]
    return command


def docker(command, log, *, timeout, env=None):
    print("\n$ " + subprocess.list2cmdline(command), file=log, flush=True)
    subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, timeout=timeout, check=True, env={**os.environ, **(env or {})})


# ── Footprint ───────────────────────────────────────────────


def parse_bytes(text):
    match = re.fullmatch(r"\s*([\d.]+)\s*([a-zA-Z]*)\s*", text)
    if not match or match[2].lower() not in UNITS:
        raise ValueError(f"Unrecognised size: {text!r}")
    return float(match[1]) * UNITS[match[2].lower()]


def parse_stats(output):
    """Map container name to (memory bytes, CPU percent of one core) from `docker stats --format json`."""
    stats = {}
    for line in output.splitlines():
        if line.strip():
            item = json.loads(line)
            stats[item["Name"]] = (parse_bytes(item["MemUsage"].split("/")[0]), float(item["CPUPerc"].rstrip("%")))
    return stats


def json_lines(output):
    output = output.strip()
    if output.startswith("["):
        return json.loads(output)
    return [json.loads(line) for line in output.splitlines() if line.strip()]


class StatsSampler(threading.Thread):
    """Poll `docker stats --no-stream` for the given containers until stopped."""

    def __init__(self, containers, interval=0.5, run=subprocess.run):
        super().__init__(daemon=True)
        self.containers = containers  # container name -> service
        self.interval = interval
        self.runner = run
        self.in_turn = False  # False, True up to the first sound, then "reply"
        self.samples = []  # (service, memory bytes, CPU percent, in_turn, monotonic time)
        self.halt = threading.Event()

    def sample(self):
        result = self.runner(
            ["docker", "stats", "--no-stream", "--format", "json", *self.containers],
            capture_output=True, text=True, timeout=30, check=True,
        )
        in_turn = self.in_turn
        at = round(time.monotonic(), 3)
        stats = parse_stats(result.stdout)
        rows = [(self.containers[name], memory, cpu, in_turn, at) for name, (memory, cpu) in stats.items() if name in self.containers]
        self.samples += rows
        return rows

    def run(self):
        while not self.halt.is_set():
            started = time.monotonic()
            try:
                self.sample()
            except (OSError, ValueError, KeyError, subprocess.SubprocessError):
                pass
            self.halt.wait(max(0.0, self.interval - (time.monotonic() - started)))

    def stop(self):
        self.halt.set()
        self.join(timeout=35)


def summarize_footprint(records, shared_services):
    """records: target name -> {cold_start_s, roles: {role: {service, image_bytes, idle_mem_bytes}}, samples}."""
    footprint = {"frameworks": {}, "shared": {}}
    shared_samples = defaultdict(list)
    shared_images = {}
    for name, record in records.items():
        entry = {"cold_start_s": record.get("cold_start_s")}
        for role, info in record["roles"].items():
            samples = [sample for sample in record["samples"] if sample[0] == info["service"]]
            turn_cpu = [sample[2] for sample in samples if sample[3] and sample[3] != "reply"]
            full_cpu = [sample[2] for sample in samples if sample[3]]
            entry[role] = {
                "service": info["service"], "image_bytes": info.get("image_bytes"),
                "idle_mem_bytes": info.get("idle_mem_bytes"),
                "peak_mem_bytes": max((sample[1] for sample in samples), default=None),
                "turn_cpu_percent": statistics.fmean(turn_cpu) if turn_cpu else None,
                "full_turn_cpu_percent": statistics.fmean(full_cpu) if full_cpu else None,
                "samples": len(samples),
            }
        footprint["frameworks"][name] = entry
        for service in shared_services:
            shared_samples[service] += [sample for sample in record["samples"] if sample[0] == service]
            shared_images.setdefault(service, record.get("shared_images", {}).get(service))
    for service in shared_services:
        samples = shared_samples[service]
        footprint["shared"][service] = {
            "image_bytes": shared_images.get(service),
            "peak_mem_bytes": max((sample[1] for sample in samples), default=None),
            "mean_cpu_percent": statistics.fmean(sample[2] for sample in samples) if samples else None,
            "samples": len(samples),
        }
    return footprint


class ComposeRuntime:
    """Starts and stops Compose-managed targets under one project and records their footprint."""

    def __init__(self, args, shared_services, log):
        self.args = args
        self.shared = shared_services
        self.log = log
        self.project = "voice-framework-bench-" + uuid4().hex[:12]
        self.active = set()
        self.records = {}
        self.images = {}
        self.sampler = None

    def output(self, command):
        return subprocess.run(command, capture_output=True, text=True, timeout=60, check=True).stdout

    def image_bytes(self, container):
        image = self.output(["docker", "inspect", "--format", "{{.Image}}", container]).strip()
        if image not in self.images:
            self.images[image] = int(self.output(["docker", "image", "inspect", "--format", "{{.Size}}", image]).strip())
        return self.images[image]

    def containers(self, command):
        return {item["Name"]: item["Service"] for item in json_lines(self.output(command + ["ps", "--format", "json"]))}

    def start(self, target, first):
        """Start shared services untimed, then time the framework service until healthy. Returns an error or None."""
        compose = target["compose"]
        command = compose_command(compose, self.args.config, self.project)
        self.active.add(tuple(compose_command({**compose, "profile": "*"}, self.args.config, self.project)))
        wait = ["-d", "--wait", "--wait-timeout", str(self.args.startup_timeout)]
        build = self.args.build and first
        try:
            dependencies = [*self.shared, *compose.get("adapters", [])]
            if dependencies:
                docker(command + ["up", *wait, "--build" if build else "--no-build", *dependencies], self.log,
                       timeout=self.args.startup_timeout + 600)
            if build:
                docker(command + ["build", compose["service"]], self.log, timeout=1800)
            started = time.monotonic()
            docker(command + ["up", *wait, "--no-build", compose["service"]], self.log,
                   timeout=self.args.startup_timeout + 60, env=target.get("env"))
            elapsed = time.monotonic() - started
            if first:
                self.save_settings(target, command)
        except (subprocess.SubprocessError, OSError) as exc:
            return f"Compose startup failed: {exc}"
        record = self.records.setdefault(target["name"], {"roles": {}, "samples": [], "shared_images": {}})
        if first:
            record["cold_start_s"] = elapsed
        try:
            by_name = self.containers(command)
            roles = {"service": compose["service"], **({"adapter": compose["adapters"][0]} if compose.get("adapters") else {})}
            for role, service in roles.items():
                container = next(name for name, owner in by_name.items() if owner == service)
                info = record["roles"].setdefault(role, {"service": service})
                info.setdefault("image_bytes", self.image_bytes(container))
            for name, service in by_name.items():
                if service in self.shared:
                    record["shared_images"].setdefault(service, self.image_bytes(name))
            watched = {name: service for name, service in by_name.items() if service in {*roles.values(), *self.shared}}
            self.sampler = StatsSampler(watched)
            for service, memory, *_ in self.sampler.sample():
                for info in record["roles"].values():
                    if info["service"] == service:
                        info.setdefault("idle_mem_bytes", memory)
            self.sampler.start()
        except (OSError, ValueError, KeyError, StopIteration, subprocess.SubprocessError) as exc:
            self.sampler = None
            print(f"Could not start resource sampling: {exc}", file=self.log, flush=True)
        return None

    def save_settings(self, target, command):
        """Save what this target ran with: resolved Compose services, image IDs and the files they were built from."""
        compose = target["compose"]
        names = [compose["service"], *compose.get("adapters", []), *self.shared]
        services = json.loads(subprocess.run(command + ["config", "--format", "json"], capture_output=True, text=True, timeout=60,
                                             check=True, env={**os.environ, **target.get("env", {})}).stdout)["services"]
        files = {}
        for name in names:
            folder = Path((services[name].get("build") or {}).get("context") or "missing")
            files.update({f"{folder.name}/{path.name}": path.read_text(encoding="utf-8")
                          for path in sorted(folder.glob("*")) if path.suffix in (".py", ".toml") or path.name == "Dockerfile"})
        folder = self.args.output / "settings"
        folder.mkdir(exist_ok=True)
        (folder / f"{target['id']}.json").write_text(json.dumps({
            "target": target, "services": {name: services[name] for name in names}, "images": self.image_ids(target),
            "files": files}, indent=2) + "\n", encoding="utf-8")

    def save_recognitions(self, target, number, since):
        """Append one line per recognition request of this block, from the log of the shared recogniser."""
        command = compose_command(target["compose"], self.args.config, self.project)
        output = subprocess.run(command + ["logs", "--no-color", "--no-log-prefix", "--since", since, "stt"],
                                capture_output=True, text=True, timeout=60, check=True).stdout
        with (self.args.output / "stt.jsonl").open("a", encoding="utf-8") as file:
            for line in output.splitlines():
                if line.startswith("STT "):
                    print(json.dumps({"framework": target["name"], "round": number, **json.loads(line[4:])}), file=file)

    def stop(self, target):
        compose = target["compose"]
        if self.sampler:
            self.sampler.stop()
            self.records[target["name"]]["samples"] += self.sampler.samples
            with (self.args.output / "samples.jsonl").open("a", encoding="utf-8") as file:
                for service, memory, cpu, in_turn, at in self.sampler.samples:
                    print(json.dumps({"framework": target["name"], "t": at, "service": service, "mem_bytes": memory,
                                      "cpu_percent": cpu, "in_turn": in_turn}), file=file)
            self.sampler = None
        command = compose_command(compose, self.args.config, self.project)
        # Another target on the same service replaces this container, and its log with it. Save the log first.
        try:
            docker(command + ["logs", "--no-color", "--tail", "2000", compose["service"]], self.log, timeout=30)
        except (OSError, subprocess.SubprocessError) as exc:
            print(f"Could not save the log of {compose['service']}: {exc}", file=self.log, flush=True)
        # A failed stop would let the next target compete for resources. End the run in that case.
        docker(command + ["stop", compose["service"], *compose.get("stop_with", [])], self.log, timeout=90)

    def in_turn(self, value):
        if self.sampler:
            self.sampler.in_turn = value

    def image_ids(self, target):
        command = compose_command(target["compose"], self.args.config, self.project)
        return json.loads(subprocess.check_output(command + ["images", "--format", "json"], timeout=30))

    def cleanup(self):
        failed = False
        for command in sorted(self.active):
            try:
                docker([*command, "logs", "--no-color", "--tail", "2000"], self.log, timeout=30)
            except (OSError, subprocess.SubprocessError) as exc:
                print(f"Could not save Compose logs: {exc}", file=sys.stderr)
            try:
                docker([*command, "down"], self.log, timeout=90)
            except (OSError, subprocess.SubprocessError) as exc:
                print(f"Compose cleanup failed: {exc}", file=sys.stderr)
                failed = True
        return failed

    def footprint(self):
        return summarize_footprint(self.records, self.shared) if self.records else None


# ── Run ─────────────────────────────────────────────────────


async def measure_target(target, clip, args, reply_path=None, interruption=None, on_audible=None):
    options = SimpleNamespace(
        protocol=target["protocol"], url=target["url"], output_rate=target["output_rate"],
        timeout=args.timeout, session_settle=args.session_settle, threshold_dbfs=args.threshold_dbfs,
        barge_in_delay=args.barge_in_delay, barge_in_timeout=args.barge_in_timeout, quiet_gap=args.quiet_gap,
        full_reply=args.full_reply, on_audible=on_audible,
    )
    return await replay.measure(clip, options, reply_path, interruption)


def prepare_workload(args, targets):
    clips = replay.load_clips(args.manifest)
    all_clips = clips
    if args.tasks is not None:
        if args.tasks > len(clips):
            raise ValueError(f"--tasks exceeds the {len(clips)} available clips")
        clips = random.Random(args.seed).sample(clips, args.tasks)
    measured_hashes = {clip.sha256 for clip in clips}
    if args.warmup_manifest:
        warmup_clips = replay.load_clips(args.warmup_manifest)
    else:
        warmup_clips = [clip for clip in all_clips if clip.sha256 not in measured_hashes] or clips
    warmups = [warmup_clips[i % len(warmup_clips)] for i in range(args.warmups)]
    interruption = None  # clip ID -> interrupting clip; None stands for every other clip
    if args.barge_in_manifest:
        speeches = replay.load_clips(args.barge_in_manifest)
        interruption = {clip.id: speeches[index % len(speeches)] for index, clip in enumerate(all_clips)}
        interruption[None] = speeches[0]
    elif args.barge_in:
        if args.barge_in_clip:
            matches = [clip for clip in warmup_clips + all_clips if clip.id == args.barge_in_clip]
            if not matches:
                raise ValueError(f"--barge-in-clip {args.barge_in_clip!r} is not in the manifests")
            interruption = {None: matches[0]}
        else:
            interruption = {None: warmup_clips[0]}
    schedule = list(make_schedule(targets, clips, args.rounds, args.seed, args.partition_rounds))
    return clips, warmups, interruption, schedule


def run_metadata(args, targets, clips, warmups, interruption, schedule):
    compose_files = {target["compose"]["file"] for target in targets if target.get("compose")}
    digest = lambda path: hashlib.sha256(Path(path).read_bytes()).hexdigest()  # noqa: E731
    return {
        "started_utc": datetime.now(timezone.utc).isoformat(), "host": platform.platform(),
        "machine": platform.machine(), "host_logical_cpus": os.cpu_count(),
        "python": platform.python_version(),
        # --quiet-gap is recorded only when it is not the default, so the metadata of the published runs is unchanged.
        "options": {name: value for name, value in vars(args).items()
                    if (name, value) != ("quiet_gap", replay.QUIET_GAP_S)},
        "runner_sha256": digest(__file__), "replay_sha256": digest(replay.__file__),
        "reporting_sha256": digest(reporting.__file__), "target_config_sha256": digest(args.config),
        "compose_file_sha256": {name: digest(args.config.parent / name) for name in sorted(compose_files)},
        "runtime_images": {},
        "targets": targets, "clips": [clip.metadata() for clip in clips],
        "warmup_clips": [clip.metadata() for clip in warmups],
        "barge_in_clips": {key or "other": clip.metadata() for key, clip in (interruption or {}).items()},
        "schedule": [
            {"targets": [target["name"] for target in order], "clips": [clip.id for clip in block]}
            for order, block in schedule
        ],
    }


async def run_block(target, number, turns, args, runtime, raw, rows, interruption):
    """Measure one target's warm-ups and block. Returns the startup error, if any."""
    startup_error = None
    since = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")
    if runtime and target.get("compose"):
        first = target["name"] not in runtime.records
        startup_error = runtime.start(target, first)
    try:
        for index, clip in enumerate(turns):
            warmup = index < args.warmups
            if startup_error:
                row = {**clip.metadata(), "status": "error", "error": startup_error}
            else:
                reply_path = None
                if args.capture_replies and not warmup:
                    reply_path = args.output / "replies" / f"{len(rows) + 1:06d}-{target['id']}.wav"
                try:
                    warmed = {"llm_warmup_ms": await asyncio.to_thread(warm_llm, args.llm_warmup)} if args.llm_warmup else {}
                    if runtime:
                        runtime.in_turn(True)
                    row = await measure_target(
                        target, clip, args, reply_path, interruption and interruption.get(clip.id, interruption[None]),
                        (lambda: runtime.in_turn("reply")) if runtime else None,
                    )
                    row.update(warmed)
                except OSError as exc:
                    row = {**clip.metadata(), "status": "error", "error": f"LLM warm-up failed: {exc}"}
                finally:
                    if runtime:
                        runtime.in_turn(False)
            row.update(framework=target["name"], round=number, warmup=warmup)
            print(json.dumps(row, allow_nan=False), file=raw, flush=True)
            rows.append(row)
            if not startup_error and index + 1 < len(turns):
                await asyncio.sleep(args.between_turns)
    finally:
        if startup_error:
            print(startup_error, file=sys.stderr)
        if runtime and target.get("compose"):
            try:
                runtime.save_recognitions(target, number, since)
            except (OSError, ValueError, subprocess.SubprocessError) as exc:
                print(f"Could not save the recogniser's log: {exc}", file=sys.stderr)
            runtime.stop(target)
    return startup_error


async def run(args):
    config = json.loads(args.config.read_text(encoding="utf-8"))
    args.llm_warmup = config.get("llm_warmup_url")
    targets = select_targets(load_targets(args.config), args.framework)
    managed = [target for target in targets if target.get("compose")]
    if managed and len(managed) != len(targets):
        raise ValueError("Use either managed Compose targets or already running targets for the whole run")
    clips, warmups, interruption, schedule = prepare_workload(args, targets)
    args.output.mkdir(parents=True, exist_ok=False)
    if args.capture_replies:
        (args.output / "replies").mkdir()
    metadata = run_metadata(args, targets, clips, warmups, interruption, schedule)

    def write_metadata():
        (args.output / "run.json").write_text(json.dumps(metadata, indent=2, default=str) + "\n", encoding="utf-8")

    write_metadata()
    rows = []
    setup_failed = cleanup_failed = False
    with (args.output / "turns.jsonl").open("w", encoding="utf-8") as raw, (
        args.output / "docker.log"
    ).open("w", encoding="utf-8") as log:
        runtime = ComposeRuntime(args, config.get("shared_services", []), log) if managed else None
        try:
            for number, (order, block) in enumerate(schedule, start=1):
                if args.only_round and number != args.only_round:
                    continue
                for target in order:
                    print(f"Round {number}/{args.rounds} - {target['name']}", flush=True)
                    error = await run_block(target, number, warmups + block, args, runtime, raw, rows, interruption)
                    setup_failed |= error is not None
                    if runtime and not error and target["name"] not in metadata["runtime_images"]:
                        try:
                            metadata["runtime_images"][target["name"]] = runtime.image_ids(target)
                            write_metadata()
                        except (subprocess.SubprocessError, OSError, ValueError) as exc:
                            print(f"Could not record Compose image IDs: {exc}", file=log)
        finally:
            if runtime:
                cleanup_failed = runtime.cleanup()
            threshold = args.coverage_threshold
            names = [target["name"] for target in targets]
            reporting.write_reports(
                args.output, reporting.summary(rows, targets, args.seed, threshold),
                reporting.paired_differences(rows, names, args.seed, threshold),
                runtime.footprint() if runtime else None, threshold,
            )
    print(f"Report: {args.output / 'report.md'}")
    measured_failure = any(
        reporting.outcome(row, args.coverage_threshold) != "ok" for row in rows if not row["warmup"]
    )
    return int(setup_failed or cleanup_failed or (args.strict and measured_failure))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path(__file__).with_name("targets.matched.json"))
    parser.add_argument(
        "--framework", action="append", help="Run a framework ID from the target config. Repeat for multiple frameworks.",
    )
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True, help="New directory for the report and raw records")
    parser.add_argument("--tasks", type=int, help="Number of distinct manifest clips, default all")
    parser.add_argument("--rounds", type=int, default=8)
    parser.add_argument("--only-round", type=int, help="Run one round of the --rounds schedule (parallel lanes, see lanes.py)")
    parser.add_argument("--partition-rounds", action="store_true", help="Split clips across balanced rounds without repeating them")
    parser.add_argument("--warmups", type=int, default=3, help="Warm-up turns per target in each round")
    parser.add_argument("--warmup-manifest", type=Path, help="Optional separate corpus for warming the stack")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--timeout", type=float, default=15)
    parser.add_argument("--capture-replies", action="store_true", help="Save the reply PCM of every measured turn as WAV")
    parser.add_argument("--full-reply", action="store_true", help="Stay connected until the whole reply has played, "
                        "to measure CPU over the reply and count every turn commit")
    parser.add_argument("--session-settle", type=float, default=1)
    parser.add_argument("--between-turns", type=float, default=2, help="Idle seconds between fresh sessions")
    parser.add_argument("--threshold-dbfs", type=float, default=-45)
    parser.add_argument("--coverage-threshold", type=float, default=reporting.COVERAGE_THRESHOLD,
                        help="Share of reference words the captured transcripts must contain for an ok turn")
    parser.add_argument("--barge-in", action="store_true", help="Interrupt each audible reply and time the stop-playback signal")
    parser.add_argument("--barge-in-clip", help="Clip ID used as the interruption, default the first warm-up clip")
    parser.add_argument("--barge-in-manifest", type=Path, help="Interrupting clips, one per question, in manifest order")
    parser.add_argument("--barge-in-delay", type=float, default=0.2, help="Seconds of audible reply before interrupting")
    parser.add_argument("--barge-in-timeout", type=float, default=5, help="Seconds after the interruption to wait for the signal")
    parser.add_argument("--quiet-gap", type=float, default=replay.QUIET_GAP_S,
                        help="Seconds without audible reply after the stop signal before the client stops listening")
    parser.add_argument("--startup-timeout", type=int, default=180)
    parser.add_argument("--build", action="store_true", help="Build Compose targets on their first round")
    parser.add_argument("--strict", action="store_true", help="Exit 1 when any measured turn is not ok")
    args = parser.parse_args()
    args.config = args.config.resolve()
    args.manifest = args.manifest.resolve()
    if (
        args.rounds < 1 or args.warmups < 0 or args.startup_timeout < 1
        or (args.tasks is not None and args.tasks < 1)
        or (args.only_round is not None and not 1 <= args.only_round <= args.rounds)
        or not (math.isfinite(args.timeout) and args.timeout > 0)
        or not (math.isfinite(args.session_settle) and args.session_settle >= 0)
        or not (math.isfinite(args.between_turns) and args.between_turns >= 0)
        or not -96 <= args.threshold_dbfs <= 0
        or not 0 < args.coverage_threshold <= 1
        or not (args.barge_in_delay >= 0 and args.barge_in_timeout > 0 and args.quiet_gap > 0)
    ):
        parser.error("Invalid run count, timeout, session-settle, threshold or barge-in setting")
    args.barge_in |= args.barge_in_manifest is not None
    try:
        return asyncio.run(run(args))
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        parser.exit(2, f"Benchmark setup or execution failed: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
