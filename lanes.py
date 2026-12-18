"""Run the benchmark in parallel on one large Linux machine, then merge the jobs into one report per test.

A lane is an isolated copy of the stack: its own Compose project, ports, model services, client and CPU cores.
The plan is a queue of jobs that the lanes take from the top. A job runs every framework of its test one after
another, so load from the other lanes falls on each of them.

    python lanes.py run --output runs/rerun         # every job; writes runs/rerun/DONE at the end
    python lanes.py merge --output runs/rerun       # one report per test
"""

import argparse
import json
import os
import queue
import re
import shutil
import signal
import statistics
import subprocess
import sys
import threading
import time
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
FRAMEWORKS = ("hf-s2s", "pipecat", "livekit", "voice-pipes-bargein")
PASSES = 3
# Physical cores per role. Each CPU of a Compose limit gets its own core, so hyperthreads never slow the models.
REAL = (("framework", 2), ("stt", 2), ("llm", 4), ("tts", 2), ("client", 1))  # the adapter shares the client's core
# Concurrency jobs use light stand-ins for the models, which share six cores with the adapter.
SIMULATED = (("framework", 2), ("client", 3), ("models", 6))
# The four-core row gives Pipecat and LiveKit twice the framework cores, one server process per core.
SIMULATED_FOUR = (("framework", 4), ("client", 3), ("models", 4))
LANE_CORES = sum(cores for _, cores in REAL)


def parse_topology(text):
    """`lscpu -p=CPU,CORE,SOCKET,NODE` -> {node: [[cpu, sibling], ...]}."""
    cores = defaultdict(list)
    for line in text.splitlines():
        if line and not line.startswith("#"):
            cpu, core, socket, node = (int(value or 0) for value in line.split(","))
            cores[(node, socket, core)].append(cpu)
    nodes = defaultdict(list)
    for (node, _, _), cpus in sorted(cores.items()):
        nodes[node].append(sorted(cpus))
    return dict(nodes)


def take(cores, layout):
    return {role: ",".join(str(cpu) for _ in range(size) for cpu in cores.pop(0)) for role, size in layout}


def allocate(nodes, count):
    """Give each lane whole physical cores on one NUMA node, as {"real": cpus by role, "simulated": cpus by role}."""
    blocks = [cores[i:i + LANE_CORES] for cores in nodes.values()
              for i in range(0, len(cores) - LANE_CORES + 1, LANE_CORES)]
    if len(blocks) < count:
        raise SystemExit(f"This machine has room for {len(blocks)} lanes, not {count}")
    lanes = []
    for cores in blocks[:count]:
        real, simulated, four = take(list(cores), REAL), take(list(cores), SIMULATED), take(list(cores), SIMULATED_FOUR)
        real["speech-api"] = real["client"]
        for lane in (simulated, four):
            lane.update(dict.fromkeys(("stt", "llm", "tts", "speech-api"), lane.pop("models")))
        lanes.append({"real": real, "simulated": simulated, "simulated4": four})
    return lanes


def lane_compose(text, lane, cpus):
    """Shift the published ports and pin each service to the cores of its role."""
    service, lines = None, []
    for line in text.splitlines():
        if match := re.fullmatch(r"  ([a-z0-9-]+):", line):
            service = match[1]
        line = re.sub(r'"127\.0\.0\.1:(\d+):', lambda m: f'"127.0.0.1:{int(m[1]) + 1000 * lane}:', line)
        lines.append(line)
        if re.fullmatch(r"    cpus: (\d+|\$\{FW_CPUS:-\d+\})", line):
            lines.append(f'    cpuset: "{cpus.get(service, cpus["framework"])}"')
    return "\n".join(lines) + "\n"


def lane_targets(text, lane):
    """Shift the port of every URL: the frameworks and the language model's warm-up address."""
    return re.sub(r"://127\.0\.0\.1:(\d+)/", lambda m: f"://127.0.0.1:{int(m[1]) + 1000 * lane}/", text)


def prepare(root, lane, kind, cpus):
    folder = root / "lanes" / f"{lane:02d}-{kind}"
    if folder.exists():
        shutil.rmtree(folder)
    shutil.copytree(HERE, folder, ignore=shutil.ignore_patterns("runs", "results", "models", "__pycache__", "*.md", ".git"))
    for name in ("models", "runs/sets", "runs/human-questions"):
        (folder / name).parent.mkdir(exist_ok=True)
        (folder / name).symlink_to(HERE / name)
    (folder / "compose.yaml").write_text(
        lane_compose((HERE / "compose.yaml").read_text(encoding="utf-8"), lane, cpus), encoding="utf-8")
    for name in ("targets.matched.json", "targets.defaults.json"):
        (folder / name).write_text(lane_targets((HERE / name).read_text(encoding="utf-8"), lane), encoding="utf-8")
    return folder


def rounds(test, clips, count, frameworks, *extra, config="targets.matched.json"):
    """One job per round. Together the rounds use every clip of the set once per framework, in balanced order."""
    flags = [part for name in frameworks for part in ("--framework", name)]
    return [(f"{test}-r{n:02d}", "real", {}, [
        "benchmark.py", "--config", config, *flags, "--manifest", f"runs/{clips}.json",
        "--warmup-manifest", "runs/sets/warmups/clips.json", "--rounds", str(count), "--only-round", str(n),
        "--partition-rounds", "--warmups", "3", "--capture-replies", *extra]) for n in range(1, count + 1)]


def concurrency(name, *extra, env=None, frameworks=FRAMEWORKS, kind="simulated"):
    flags = [part for framework in frameworks for part in ("--framework", framework)]
    return (f"concurrency-{name}", kind, env or {}, ["concurrency.py", *flags, *extra])


def plan():
    """(name, kind of lane, environment, arguments) of every job, longest tests first."""
    full = "--full-reply"
    defaults = tuple(name.removesuffix("-bargein") + "-defaults" for name in FRAMEWORKS)
    levels = ("--levels", "1,8,16,32,48,64", "--turns-per-caller", "4", "--passes", str(PASSES))
    jobs = [concurrency(f"soak-{name}", "--levels", "8", "--turns-per-caller", "265", "--passes", "1", frameworks=(name,))
            for name in FRAMEWORKS]
    for number in range(1, PASSES + 1):
        for label, part in (("low", "1"), ("mid", "8,16"), ("high", "32,48,64")):
            jobs.append(concurrency(f"one-p{number}-{label}", *levels, "--only-pass", str(number), "--only-levels", part))
        jobs.append(concurrency(f"two-p{number}", *levels, "--only-pass", str(number), "--only-levels", "8,16,32,48,64",
                                env={"FW_PROCESSES": "2"}, frameworks=("pipecat", "livekit")))
        jobs.append(concurrency(f"four-p{number}", *levels, "--only-pass", str(number), "--only-levels", "32,48,64",
                                env={"FW_PROCESSES": "4", "FW_CPUS": "4"}, frameworks=("pipecat", "livekit"),
                                kind="simulated4"))
        jobs.append(concurrency(f"nolive-p{number}", *levels, "--only-pass", str(number), "--only-levels", "32,48,64",
                                frameworks=("hf-s2s-no-live",)))
    jobs.append(("adapter-timing", "real", {}, ["adapter_timing.py", "--manifest", "runs/sets/rab/clips.json"]))
    jobs += rounds("questions", "sets/rab/clips", 10, (*FRAMEWORKS, "livekit-early-start"), full)
    jobs += rounds("defaults-questions", "sets/rab/clips", 8, defaults, full, config="targets.defaults.json")
    jobs += rounds("commoneval", "sets/commoneval/clips", 8, FRAMEWORKS, full)
    jobs += rounds("pauses", "sets/pauses/clips", 8, FRAMEWORKS, full)
    jobs += rounds("defaults-pauses", "sets/pauses/clips", 8, defaults, full, config="targets.defaults.json")
    jobs += rounds("pauses-hf-reopen", "sets/pauses/clips", 8, ("hf-s2s", "hf-s2s-reopen"), full)
    jobs += rounds("questions-hf-reopen", "sets/rab/clips", 10, ("hf-s2s", "hf-s2s-reopen"), full)
    jobs += rounds("commoneval-hf-reopen", "sets/commoneval/clips", 8, ("hf-s2s", "hf-s2s-reopen"), full)
    for test in ("interruptions", "backchannels"):
        # The 30 short questions of version 1 start the replies.
        jobs += rounds(test, "human-questions/clips.aligned", 10, (*FRAMEWORKS, "livekit-500ms-interruption"),
                       "--barge-in-manifest", f"runs/sets/{test}/clips.json")
    return jobs


def plan_followup():
    """The follow-up run (CHANGELOG.md, 0.2.0): every LiveKit test on livekit-agents 1.9.5. LiveKit 1.9.1 with the
    published settings and Voice Pipes run in the same jobs as controls: in every test with real models, and in the
    first pass of the one- and two-process tests of simultaneous conversations. The other frameworks are not run."""
    full = "--full-reply"
    new, old, control = "livekit-195", "livekit-191-control", "voice-pipes-bargein"
    levels = ("--levels", "1,8,16,32,48,64", "--turns-per-caller", "4", "--passes", str(PASSES))
    soak = ("--levels", "8", "--turns-per-caller", "265", "--passes", "1")
    # The one-hour test and one pass of one process also with a model per session, as published, so the effect of
    # the version can be told from the effect of sharing the model.
    # In the first pass the published LiveKit 1.9.1 server ("livekit") and Voice Pipes run in the same jobs, so the new
    # numbers can be set beside numbers from the same machine and day.
    first = (new, f"{new}-model-per-session", "livekit", control)
    # The two-process jobs lead the queue: the split of sessions between the processes is read from them.
    jobs = [concurrency(f"two-p{number}", *levels, "--only-pass", str(number), "--only-levels", "8,16,32,48,64",
                        env={"FW_PROCESSES": "2"}, frameworks=(new, "livekit") if number == 1 else (new,))
            for number in range(1, PASSES + 1)]
    jobs += [concurrency(f"soak-{name}", *soak, frameworks=(name,)) for name in (new, f"{new}-model-per-session")]
    for number in range(1, PASSES + 1):
        for label, part in (("low", "1"), ("mid", "8,16"), ("high", "32,48,64")):
            jobs.append(concurrency(f"one-p{number}-{label}", *levels, "--only-pass", str(number), "--only-levels", part,
                                    frameworks=first if number == 1 else (new,)))
        jobs.append(concurrency(f"four-p{number}", *levels, "--only-pass", str(number), "--only-levels", "32,48,64",
                                env={"FW_PROCESSES": "4", "FW_CPUS": "4"}, frameworks=(new,), kind="simulated4"))
    jobs += rounds("questions", "sets/rab/clips", 10,
                   (new, f"{new}-early-start", f"{new}-vad-endpointing", old, control), full)
    jobs += rounds("defaults-questions", "sets/rab/clips", 8, (f"{new}-defaults", "voice-pipes-defaults"), full,
                   config="targets.defaults.json")
    jobs += rounds("commoneval", "sets/commoneval/clips", 8, (new, f"{new}-vad-endpointing", old, control), full)
    jobs += rounds("pauses", "sets/pauses/clips", 8, (new, f"{new}-vad-endpointing", old, control), full)
    jobs += rounds("defaults-pauses", "sets/pauses/clips", 8, (f"{new}-defaults", "voice-pipes-defaults"), full,
                   config="targets.defaults.json")
    for test in ("interruptions", "backchannels"):
        jobs += rounds(test, "human-questions/clips.aligned", 10,
                       (new, f"{new}-500ms-interruption", old, "livekit-191-500ms-interruption-control", control),
                       "--barge-in-manifest", f"runs/sets/{test}/clips.json")
    # The published follow-up on backchannels: the client keeps listening for 3.5 s after the stop signal.
    jobs += rounds("backchannels-long", "human-questions/clips.aligned", 10, (new,),
                   "--barge-in-manifest", "runs/sets/backchannels/clips.json", "--barge-in-timeout", "8", "--quiet-gap", "3.5")
    return jobs


PLANS = {"main": plan, "followup": plan_followup}


def launch(folder, cpus, arguments, log, env=None):
    command = ["taskset", "-c", cpus["client"], sys.executable, *arguments]
    return subprocess.Popen(command, cwd=folder, stdout=log.open("w"), stderr=subprocess.STDOUT, start_new_session=True,
                            env={**os.environ, **(env or {})})


def work(root, jobs, count, stagger=5):
    """Run the jobs on the lanes. Returns {job: exit code} and writes it to progress.json after every job."""
    nodes = parse_topology(subprocess.check_output(["lscpu", "-p=CPU,CORE,SOCKET,NODE"], text=True))
    lanes = allocate(nodes, count)
    root.mkdir(parents=True, exist_ok=True)
    (root / "topology.json").write_text(json.dumps({"nodes": nodes, "lanes": lanes}, indent=2), encoding="utf-8")
    waiting = queue.Queue()
    for job in jobs:
        waiting.put(job)
    results, lock = {}, threading.Lock()

    def lane_worker(number, lane):
        folders = {kind: prepare(root, number, kind, cpus) for kind, cpus in lane.items()}
        time.sleep(stagger * number)
        while True:
            try:
                name, kind, env, arguments = waiting.get_nowait()
            except queue.Empty:
                return
            started = time.time()
            process = launch(folders[kind], lane[kind], [*arguments, "--output", str(root / name)], root / f"{name}.log", env)
            code = process.wait()
            with lock:
                results[name] = {"exit": code, "lane": number, "started": started, "minutes": round((time.time() - started) / 60, 1)}
                (root / "progress.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
                print(f"{len(results)}/{len(jobs)} {name} exit {code} lane {number}", flush=True)

    threads = [threading.Thread(target=lane_worker, args=(number, lane)) for number, lane in enumerate(lanes, start=1)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    return {name: result["exit"] for name, result in results.items()}


def save_source(root, name="main"):
    """The commit of the benchmark, whether files differ from it, and the plan when it is not the published one."""
    git = lambda *command: subprocess.check_output(["git", "-C", str(HERE), *command], text=True).strip()  # noqa: E731
    root.mkdir(parents=True, exist_ok=True)
    (root / "source.json").write_text(json.dumps(
        {"commit": git("rev-parse", "HEAD"), "changed_files": git("status", "--porcelain", ".").splitlines(),
         **({"plan": name} if name != "main" else {})}, indent=2), encoding="utf-8")


def run(root, count, only, plan=plan, name="main"):
    save_source(root, name)
    jobs = [job for job in plan() if not only or re.search(only, job[0])]
    codes = {}
    try:
        codes = work(root, jobs, count)
    finally:
        failed = [name for name, *_ in jobs if codes.get(name) != 0]
        (root / "DONE").write_text(json.dumps({"jobs": len(jobs), "failed": failed}) + "\n", encoding="utf-8")
        print("Failed jobs: " + ", ".join(failed) if failed else "All jobs finished", flush=True)
    return int(bool(failed))


def merge_footprints(items):
    """Cold start and idle memory: median over lanes. CPU: mean. Peak memory: maximum."""
    rules = {"cold_start_s": statistics.median, "idle_mem_bytes": statistics.median, "turn_cpu_percent": statistics.fmean,
             "full_turn_cpu_percent": statistics.fmean,
             "mean_cpu_percent": statistics.fmean, "peak_mem_bytes": max, "samples": sum}

    def combine(values, key=None):
        values = [value for value in values if value is not None]
        if values and isinstance(values[0], dict):
            return {name: combine([value.get(name) for value in values], name) for name in values[0]}
        return rules.get(key, lambda found: found[0])(values) if values else None

    return combine(items)


def read_lines(path):
    return [line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def memory_over_time(block, service, minutes=5):
    """Mean memory of a service in the first and last minutes under load, in bytes, and the time between the two."""
    samples = [(at, memory) for at, name, memory, _ in block["samples"] if name == service]
    ready = max(session["ready_t"] for session in block["sessions"] if session.get("ready_t"))
    closed = min(session["close_t"] for session in block["sessions"])
    loaded = [(at, memory) for at, memory in samples if ready <= at <= closed]
    first = [memory for at, memory in loaded if at <= ready + 60 * minutes]
    last = [memory for at, memory in loaded if at >= closed - 60 * minutes]
    if not first or not last:
        return None
    return {"first_bytes": statistics.fmean(first), "last_bytes": statistics.fmean(last),
            "peak_bytes": max(memory for _, memory in loaded), "minutes": (closed - ready) / 60}


def merge(root, plan=plan, name="main"):
    source = root / "source.json"
    ran = json.loads(source.read_text(encoding="utf-8")).get("plan", "main") if source.exists() else name
    if ran != name:
        raise SystemExit(f"{root} was run with --plan {ran}; merge it with the same plan")
    import concurrency_report
    import reporting

    tests, simulated = defaultdict(list), defaultdict(list)
    for name, kind, *_ in plan():
        if (root / name / "run.json").exists():
            (tests if kind == "real" else simulated)[name.rsplit("-", 1)[0] if kind == "real" else name.split("-")[1]].append(name)
    for test, names in tests.items():
        output = root / f"merged-{test}"
        output.mkdir(exist_ok=True)
        lines = [line for name in names for line in read_lines(root / name / "turns.jsonl")]
        rows = [json.loads(line) for line in lines]
        meta = json.loads((root / names[0] / "run.json").read_text(encoding="utf-8"))
        seen = {target["name"]: sorted(row["clip_id"] for row in rows if row["framework"] == target["name"] and not row["warmup"])
                for target in meta["targets"]}
        clips = sorted(clip["clip_id"] for clip in meta["clips"])
        for name, found in seen.items():
            if found != clips:
                raise SystemExit(f"{test}: {name} has {len(found)} turns, expected each of {len(clips)} clips once")
        (output / "turns.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
        footprint = merge_footprints(
            [json.loads((root / name / "summary.json").read_text(encoding="utf-8"))["footprint"] for name in names])
        reporting.write_reports(output, reporting.summary(rows, meta["targets"]), reporting.paired_differences(rows, list(seen)),
                                footprint)
    for label, names in simulated.items():
        output = root / f"merged-concurrency-{label}"
        output.mkdir(exist_ok=True)
        for file in ("turns.jsonl", "blocks.jsonl"):
            lines = [line for name in names for line in read_lines(root / name / file)]
            (output / file).write_text("\n".join(lines) + "\n", encoding="utf-8")
        meta = json.loads((root / names[0] / "run.json").read_text(encoding="utf-8"))
        by_id = {target["id"]: target for name in names
                 for target in json.loads((root / name / "run.json").read_text(encoding="utf-8"))["targets"]}
        (output / "run.json").write_text(json.dumps({**meta, "targets": list(by_id.values())}, indent=2), encoding="utf-8")
        concurrency_report.write(output)
        if label == "soak":
            blocks = [json.loads(line) for line in read_lines(output / "blocks.jsonl")]
            memory = {block["framework"]: memory_over_time(block, by_id[block["framework_id"]]["compose"]["service"])
                      for block in blocks}
            (output / "memory.json").write_text(json.dumps(memory, indent=2) + "\n", encoding="utf-8")
    print("Reports: " + ", ".join(path.name for path in sorted(root.glob("merged-*"))))
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("run", "merge"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--lanes", type=int, default=8)
    parser.add_argument("--only", help="Run only the jobs whose name matches this regular expression")
    parser.add_argument("--plan", choices=tuple(PLANS), default="main",
                        help="main: the published run. followup: LiveKit Agents 1.9.5 with same-day controls")
    args = parser.parse_args()
    signal.signal(signal.SIGINT, signal.default_int_handler)  # nohup in a script leaves SIGINT ignored in every lane
    root = args.output.resolve()
    if args.command == "merge":
        return merge(root, PLANS[args.plan], args.plan)
    return run(root, args.lanes, args.only, PLANS[args.plan], args.plan)


if __name__ == "__main__":
    raise SystemExit(main())
