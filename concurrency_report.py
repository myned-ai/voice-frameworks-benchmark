"""Aggregate a concurrency run (blocks.jsonl, turns.jsonl) into report.md, summary.json and charts."""

import json
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path

import reporting

MIB = 2**20


def pooled(values, p95_min=reporting.P95_MIN_TURNS):
    values = sorted(values)
    if not values:
        return {"n": 0}
    return {"n": len(values), "p50": statistics.median(values), "mean": statistics.fmean(values),
            "p95": values[math.ceil(len(values) * 0.95) - 1] if len(values) >= p95_min else None}


def mean(values):
    values = [value for value in values if value is not None]
    return statistics.fmean(values) if values else None


def summarize(run):
    blocks = [json.loads(line) for line in (run / "blocks.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    turns = [json.loads(line) for line in (run / "turns.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    meta = json.loads((run / "run.json").read_text(encoding="utf-8"))
    threshold = float(meta["options"].get("coverage_threshold", reporting.COVERAGE_THRESHOLD))
    groups = defaultdict(list)
    for block in blocks:
        groups[(block["framework"], block["level"])].append(block)
    by_turn = defaultdict(list)
    for row in turns:
        if not row["warmup"]:
            by_turn[(row["framework"], row["level"])].append(row)
    summary = []
    for (framework, level), items in sorted(groups.items(), key=lambda item: (item[0][1], item[0][0])):
        analyses = [block["analysis"] for block in items if "analysis" in block]
        rows = by_turn[(framework, level)]
        ok = [row for row in rows if reporting.outcome(row, threshold) == "ok"]
        outcomes = defaultdict(int)
        for analysis in analyses:
            for kind, count in analysis["outcomes"].items():
                outcomes[kind] += count
        lags = sorted(row.get("max_send_lag_ms", 0) for row in rows)
        sims = defaultdict(int)
        for block in items:
            for kind, count in (block.get("sim_requests") or {}).items():
                sims[kind] += count
        summary.append({
            "framework": framework, "level": level, "passes": len(items),
            "startup_errors": [block["startup_error"] for block in items if block.get("startup_error")],
            "session_errors": [error for analysis in analyses for error in analysis.get("session_errors", [])],
            "attempted": len(rows), "ok": len(ok), "outcomes": dict(outcomes),
            "timeouts": sum(analysis.get("timeouts", 0) for analysis in analyses),
            "ok_turns_per_s": mean(analysis.get("ok_turns_per_s") for analysis in analyses),
            "audible_ms": pooled([row["audible_ms"] for row in ok if "audible_ms" in row]),
            "reply_complete_ms": pooled([row["reply_complete_ms"] for row in ok if "reply_complete_ms" in row]),
            "turn_end_ms": pooled([row["turn_end_ms"] for row in ok if "turn_end_ms" in row]),
            "framework_cpu_percent": mean(a.get("framework_cpu_percent") for a in analyses),
            "framework_cpu_samples": sum(a.get("framework_cpu_samples", 0) for a in analyses),
            "framework_peak_mem_bytes": max((a.get("framework_peak_mem_bytes") or 0 for a in analyses), default=None),
            "framework_idle_mem_bytes": mean((block.get("idle_mem_bytes") or {}).get(block_service(block, meta)) for block in items),
            "adapter_cpu_percent": mean(a.get("adapter_cpu_percent") for a in analyses),
            "adapter_peak_mem_bytes": max((a.get("adapter_peak_mem_bytes") or 0 for a in analyses), default=0) or None,
            **{f"{s}_cpu_percent": mean(a.get(f"{s}_cpu_percent") for a in analyses) for s in ("stt", "llm", "tts")},
            "turns_active_mean": mean(a.get("turns_active_mean") for a in analyses),
            "turns_active_max": max((a.get("turns_active_max") or 0 for a in analyses), default=None),
            "sessions_open_mean": mean(a.get("sessions_open_mean") for a in analyses),
            "sessions_open_max": max((a.get("sessions_open_max") or 0 for a in analyses), default=None),
            "speaking_mean": mean(a.get("speaking_mean") for a in analyses),
            "window_s": mean(a.get("window_s") for a in analyses),
            "send_lag_p50_ms": statistics.median(lags) if lags else None,
            "send_lag_max_ms": lags[-1] if lags else None,
            "session_send_lag_max_ms": max((a.get("session_max_send_lag_ms") or 0 for a in analyses), default=None),
            "late_speech_frames": sum(a.get("late_speech_frames", 0) for a in analyses),
            "sim_requests": dict(sims),
            "start_s": mean(block.get("start_s") for block in items),
        })
        if split := [a["sessions_per_process"] for a in analyses if "sessions_per_process" in a]:
            summary[-1]["sessions_per_process"] = split
    return meta, summary


def block_service(block, meta):
    for target in meta["targets"]:
        if target["id"] == block["framework_id"]:
            return target["compose"]["service"]
    return None


def fmt(value, digits=0, scale=1.0):
    if value is None:
        return "—"
    return f"{value / scale:.{digits}f}"


def table(summary):
    lines = [
        "| Sessions | Framework | ok / attempted | Failures (kind) | ok turns/s | Onset p50 ms | Onset p95 ms | "
        "Framework CPU % | Framework peak MiB | Adapter CPU % | Adapter peak MiB | Overlap: active turns mean / max | "
        "Open sessions mean | Send lag p50 / max ms |",
        "| ---: | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for item in summary:
        failures = ", ".join(f"{kind} {count}" for kind, count in sorted(item["outcomes"].items()) if kind != "ok") or "—"
        if item["startup_errors"]:
            failures = f"startup failed x{len(item['startup_errors'])}; " + failures
        lines.append(
            f"| {item['level']} | {item['framework']} | {item['ok']} / {item['attempted']} | {failures} | "
            f"{fmt(item['ok_turns_per_s'], 3)} | {fmt(item['audible_ms'].get('p50'))} | {fmt(item['audible_ms'].get('p95'))} | "
            f"{fmt(item['framework_cpu_percent'], 1)} | {fmt(item['framework_peak_mem_bytes'], 0, MIB)} | "
            f"{fmt(item['adapter_cpu_percent'], 1)} | {fmt(item['adapter_peak_mem_bytes'], 0, MIB)} | "
            f"{fmt(item['turns_active_mean'], 2)} / {item['turns_active_max'] if item['turns_active_max'] is not None else '—'} | "
            f"{fmt(item['sessions_open_mean'], 2)} | {fmt(item['send_lag_p50_ms'], 1)} / {fmt(item['send_lag_max_ms'], 1)} |"
        )
    return lines


def detail(summary):
    lines = [
        "| Sessions | Framework | Passes | Mean window s | Idle MiB | Start s | Turn-end p50 ms | Reply complete p50 ms | "
        "Speaking overlap mean | Late speech frames | Sim requests stt / llm / tts | Low-score STT matches | "
        "stt / llm / tts CPU % |",
        "| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | --- |",
    ]
    for item in summary:
        sims = item["sim_requests"]
        lines.append(
            f"| {item['level']} | {item['framework']} | {item['passes']} | {fmt(item['window_s'], 0)} | "
            f"{fmt(item['framework_idle_mem_bytes'], 0, MIB)} | {fmt(item['start_s'], 1)} | "
            f"{fmt(item['turn_end_ms'].get('p50'))} | {fmt(item['reply_complete_ms'].get('p50'))} | "
            f"{fmt(item['speaking_mean'], 2)} | {item['late_speech_frames']} | "
            f"{sims.get('stt', 0)} / {sims.get('llm', 0)} / {sims.get('tts', 0)} | {sims.get('stt_low_score', 0)} | "
            f"{fmt(item['stt_cpu_percent'], 1)} / {fmt(item['llm_cpu_percent'], 1)} / {fmt(item['tts_cpu_percent'], 1)} |"
        )
    return lines


def charts(run, summary):
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return []
    frameworks = sorted({item["framework"] for item in summary})
    short = [framework.split(" (")[0] for framework in frameworks]
    labels = {framework: name if short.count(name) == 1 else framework for framework, name in zip(frameworks, short)}
    panels = [("ok_turns_per_s", "Completed ok turns/s", lambda v: v),
              ("onset_p50", "Audible onset p50 (ms)", lambda v: v),
              ("framework_cpu_percent", "Framework CPU (% of one core)", lambda v: v),
              ("framework_peak_mem_bytes", "Framework peak memory (MiB)", lambda v: v / MIB)]
    colors = ["#2a6fdb", "#e07b39", "#3a9d5d", "#9b59b6"]
    figure, axes = plt.subplots(2, 2, figsize=(11, 7.5))
    for axis, (key, title, transform) in zip(axes.flat, panels):
        for color, framework in zip(colors, frameworks):
            items = [item for item in summary if item["framework"] == framework]
            points = []
            for item in items:
                value = item["audible_ms"].get("p50") if key == "onset_p50" else item.get(key)
                if value is not None:
                    points.append((item["level"], transform(value)))
            if points:
                axis.plot(*zip(*points), marker="o", color=color, label=labels[framework])
        axis.set_xscale("log", base=2)
        levels = sorted({item["level"] for item in summary})
        axis.set_xticks(levels, [str(level) for level in levels])
        axis.set_xlabel("Concurrent sessions")
        axis.set_title(title, fontsize=10)
        axis.grid(alpha=0.3)
        axis.set_ylim(0, 1.1 * axis.dataLim.y1)
    axes.flat[0].legend(fontsize=8)
    figure.suptitle("Concurrency, simulated providers", fontsize=11)
    figure.tight_layout()
    path = run / "concurrency.png"
    figure.savefig(path, dpi=120)
    plt.close(figure)
    return [path.name]


def write(run):
    run = Path(run)
    meta, summary = summarize(run)
    (run / "summary.json").write_text(json.dumps(summary, indent=2, default=str) + "\n", encoding="utf-8")
    images = charts(run, summary)
    options = meta["options"]
    lines = [
        "# Concurrency (simulated providers)", "",
        f"Levels {meta['levels']}, {options.get('passes')} passes, {options.get('turns')} measured turns per framework, "
        f"level and pass, or more (each caller: one warm-up turn, then ceil(turns / N) measured turns, or "
        f"--turns-per-caller if that is larger). Method and caveats: "
        f"docs/concurrency.md.", "",
        "ok = audible onset after the speech boundary, >= 70% of the reference words heard before the onset, and >= 90% "
        "of the reply audio received. Onset is pooled over passes (p95 only with >= 100 ok turns). CPU is the mean of "
        "`docker stats` samples inside each block's loaded window (all callers in their measured turns), averaged over "
        "passes; 100% = one core, the framework limit is 200% (400% in the four-core runs). Peak memory is the maximum over the block. Overlap is the "
        "time-weighted number of turns in progress (speech start to reply played out) inside the window.", "",
        *table(summary), "",
        "## Detail", "",
        *detail(summary), "",
    ]
    split = [item for item in summary if item.get("sessions_per_process")]
    if split:
        lines += ["## Sessions per server process", "",
                  "Sessions each server process accepted, most first, one list per pass.", ""]
        lines += [f"- {item['framework']}, {item['level']} sessions: "
                  + "; ".join(" / ".join(str(count) for count in counts) for counts in item["sessions_per_process"])
                  for item in split]
        lines.append("")
    errors = [(item["framework"], item["level"], error) for item in summary
              for error in item["session_errors"] + item["startup_errors"]]
    if errors:
        lines += ["## Session and startup errors", ""]
        lines += [f"- {framework}, {level} sessions: {error}" for framework, level, error in errors[:40]]
        lines.append("")
    for image in images:
        lines += [f"![Concurrency]({image})", ""]
    (run / "report.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    write(Path(sys.argv[1]))
