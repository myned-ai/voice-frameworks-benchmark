"""Aggregate raw benchmark turns and write reproducible result tables."""

import csv
import json
import math
import random
import re
import statistics
import unicodedata
from collections import Counter, defaultdict
from itertools import combinations

METRICS = ("audible_ms", "first_pcm_ms", "quiet_start_ms", "turn_end_ms", "vad_stop_ms", "max_send_lag_ms")
OUTCOMES = ("ok", "fragment", "premature", "error")
P95_MIN_TURNS = 100
BOOTSTRAP_MIN_CLIPS = 20
PAIRED_MIN_CLIPS = 10
AUDIBLE_DEADLINE_MS = 2000
COVERAGE_THRESHOLD = 0.7
ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


def bootstrap(blocks, statistic, seed, draws=2000):
    """Percentile interval of a statistic over resampled clips (one block of values per clip)."""
    rng = random.Random(seed)
    values = sorted(statistic(rng.choices(blocks, k=len(blocks))) for _ in range(draws))
    return [values[math.ceil(draws * q) - 1] for q in (0.025, 0.975)]


def clip_bootstrap(rows, metric, seed):
    by_clip = defaultdict(list)
    for row in rows:
        if metric in row:
            by_clip[row["clip_id"]].append(row[metric])
    if len(by_clip) < BOOTSTRAP_MIN_CLIPS:
        return None
    # Resample whole clips, retaining their repeated observations within each draw.
    blocks = [(sum(values), len(values)) for values in by_clip.values()]
    return bootstrap(blocks, lambda draw: sum(s for s, _ in draw) / sum(n for _, n in draw), seed)


def wilson(successes, total, z=1.96):
    """95% Wilson interval of a proportion, as [low, high]."""
    if not total:
        return None
    share, spread = successes / total, z * z / total
    middle = (share + spread / 2) / (1 + spread)
    half = z * math.sqrt(share * (1 - share) / total + spread / (4 * total)) / (1 + spread)
    return [max(0.0, middle - half), min(1.0, middle + half)]


def number_words(number):
    if number < 20:
        return [ONES[number]]
    if number < 100:
        return [TENS[number // 10]] + ([ONES[number % 10]] if number % 10 else [])
    rest = number_words(number % 100) if number % 100 else []
    return [ONES[number // 100], "hundred", *rest]


def transcript_words(text):
    normalized = unicodedata.normalize("NFKC", text).casefold().replace("’", "'")
    return re.findall(r"[^\W_]+(?:'[^\W_]+)*", normalized)


def spoken_words(text):
    """Transcript words with standalone integers below 1000 spelled out, so '12' matches 'twelve'."""
    words = []
    for word in transcript_words(text):
        words += number_words(int(word)) if word.isdigit() and int(word) < 1000 else [word]
    return words


def word_edits(reference, hypothesis):
    previous = list(range(len(hypothesis) + 1))
    for index, expected in enumerate(reference, start=1):
        current = [index]
        for position, actual in enumerate(hypothesis, start=1):
            current.append(min(
                previous[position] + 1, current[-1] + 1,
                previous[position - 1] + (expected != actual),
            ))
        previous = current
    return previous[-1]


def heard_text(row):
    """All transcript events captured on the turn, in arrival order."""
    events = row.get("transcript_events")
    if events is None:
        return row.get("transcript")
    return " ".join(event["text"] for event in events if isinstance(event.get("text"), str))


def question_coverage(row):
    """Fraction of reference words (as a multiset) present in the concatenated transcript events."""
    reference = spoken_words(row.get("reference_transcript") or "")
    if not reference:
        return None
    heard = Counter(spoken_words(heard_text(row) or ""))
    return sum((Counter(reference) & heard).values()) / len(reference)


def outcome(row, threshold=COVERAGE_THRESHOLD):
    if row.get("error_kind") == "premature_audible":
        return "premature"
    if row["status"] != "ok":
        return "error"
    coverage = question_coverage(row)
    return "fragment" if coverage is not None and coverage < threshold else "ok"


def transcription_summary(rows, threshold):
    annotated = whole = edits = words = 0
    for row in rows:
        reference = spoken_words(row.get("reference_transcript") or "")
        if not reference:
            continue
        annotated += 1
        whole += question_coverage(row) >= threshold
        words += len(reference)
        edits += word_edits(reference, spoken_words(heard_text(row) or ""))
    return {
        "annotated_turns": annotated,
        "whole_question_heard": whole,
        "whole_question_rate": whole / annotated if annotated else None,
        "word_edits": edits,
        "reference_words": words,
        "word_error_rate": edits / words if words else None,
    }


def distribution(values):
    values = sorted(values)
    return {
        "n": len(values), "p50": statistics.median(values), "mean": statistics.fmean(values),
        "stdev": statistics.stdev(values) if len(values) > 1 else None,
        "p95": values[math.ceil(len(values) * 0.95) - 1] if len(values) >= P95_MIN_TURNS else None,
    }


def barge_in_summary(rows):
    statuses = Counter(row.get("barge_in_status") for row in rows if "barge_in_status" in row)
    attempted = [row for row in rows if row.get("barge_in_status") in ("ok", "timeout")]
    signals = [row["barge_in_signal_ms"] for row in attempted if row["barge_in_status"] == "ok"]
    leftover = [row["barge_in_audible_after_ms"] for row in attempted if "barge_in_audible_after_ms" in row]
    return {
        "attempted": len(attempted),
        "failures": statuses["timeout"],
        "reply_already_finished": statuses["n/a"],
        "skipped": statuses["skipped"],
        "signal_ms": distribution(signals) if signals else None,
        "audible_after_ms": distribution(leftover) if leftover else None,
        # Stopped before the reply would have finished playing: the goal for an interruption, a fault for a backchannel.
        "stopped_while_playing": sum(bool(row.get("barge_in_while_playing")) for row in attempted),
        "stopped_ci95": wilson(sum(bool(row.get("barge_in_while_playing")) for row in attempted), len(attempted)),
        "signals": dict(Counter(row["barge_in_signal"] for row in attempted if "barge_in_signal" in row)),
    }


def summary(rows, targets, seed=42, threshold=COVERAGE_THRESHOLD):
    results = {}
    for target in targets:
        name = target["name"]
        measured = [row for row in rows if row["framework"] == name and not row["warmup"]]
        ok = [row for row in measured if outcome(row, threshold) == "ok"]
        results[name] = {
            "attempts": len(measured),
            "outcomes": {kind: sum(outcome(row, threshold) == kind for row in measured) for kind in OUTCOMES},
            "ok_ci95": wilson(len(ok), len(measured)),
            "premature_ci95": wilson(sum(outcome(row, threshold) == "premature" for row in measured), len(measured)),
            "several_commits": sum(row.get("commits", 0) > 1 for row in measured),
            "early_commits": sum(any(kind == "turn_end" and at < 0 for at, kind in row.get("endpoint_events", []))
                                 for row in measured),
            # One-token requests of the harness itself, sent before each connection. No other number contains them.
            "harness_llm_warmups": distribution(found) if (found := [
                row["llm_warmup_ms"] for row in rows if row["framework"] == name and "llm_warmup_ms" in row]) else None,
            "unique_ok_clips": len({row["clip_id"] for row in ok}),
            "pre_boundary_pcm": sum(row.get("first_pcm_ms", 0) < 0 for row in measured),
            "ok_within_2s": sum(0 <= row.get("audible_ms", math.inf) <= AUDIBLE_DEADLINE_MS for row in ok),
            "errors": dict(Counter(row.get("error", "unspecified error") for row in measured if row["status"] != "ok")),
            "transcription": transcription_summary(measured, threshold),
            "metrics": {},
        }
        for metric in METRICS:
            values = [row[metric] for row in ok if metric in row]
            if values:
                results[name]["metrics"][metric] = {**distribution(values), "mean_ci95": clip_bootstrap(ok, metric, seed)}
        if any("barge_in_status" in row for row in measured):
            results[name]["barge_in"] = barge_in_summary(measured)
        if reported := [row for row in measured if row.get("early_start")]:
            def answered(row):
                # The report of the commit that produced the timed reply: the last one before the reply was heard.
                heard = row.get("audible_ms", math.inf)
                return ([event for event in row["early_start"] if event[0] <= heard] or row["early_start"])[-1]

            in_ok = [row for row in reported if outcome(row, threshold) == "ok"]
            results[name]["early_start"] = {
                "turns_reported": len(reported), "waiting": sum(answered(row)[1] for row in reported),
                "used": sum(answered(row)[2] for row in reported),
                "several_reports": sum(len(row["early_start"]) > 1 for row in reported),
                "ok_turns_reported": len(in_ok), "ok_waiting": sum(answered(row)[1] for row in in_ok),
                "ok_used": sum(answered(row)[2] for row in in_ok),
            }
    return results


def paired_differences(rows, names, seed=42, threshold=COVERAGE_THRESHOLD, metric="audible_ms"):
    """A minus B on turns both answered: same clip, same round. Each clip contributes its mean difference."""
    per_turn = defaultdict(lambda: defaultdict(list))
    for row in rows:
        if not row["warmup"] and metric in row and outcome(row, threshold) == "ok":
            per_turn[row["framework"]][(row["clip_id"], row.get("round"))].append(row[metric])
    pairs = []
    for first, second in combinations(names, 2):
        by_clip = defaultdict(list)
        for turn in per_turn[first].keys() & per_turn[second].keys():
            by_clip[turn[0]].append(statistics.fmean(per_turn[first][turn]) - statistics.fmean(per_turn[second][turn]))
        diffs = [statistics.fmean(sorted(by_clip[clip])) for clip in sorted(by_clip)]
        pair = {"a": first, "b": second, "clips": len(diffs), "median_diff": None, "mean_diff": None,
                "median_ci95": None, "mean_ci95": None}
        if diffs:
            pair.update(median_diff=statistics.median(diffs), mean_diff=statistics.fmean(diffs))
        if len(diffs) >= PAIRED_MIN_CLIPS:
            pair["median_ci95"] = bootstrap(diffs, statistics.median, seed)
            pair["mean_ci95"] = bootstrap(diffs, statistics.fmean, seed)
        pairs.append(pair)
    return pairs


def number(value, digits=1, suffix=""):
    return "—" if value is None else f"{value:.{digits}f}{suffix}"


def interval(values):
    return f"{values[0]:.0f} to {values[1]:.0f}" if values else "—"


def rate_interval(values):
    return f"{values[0]:.1%} to {values[1]:.1%}" if values else "—"


def percent(value):
    return "—" if value is None else f"{value:.0%}"


def mib(value):
    return "—" if value is None else f"{value / 2**20:.0f}"


def footprint_lines(footprint):
    lines = [
        "", "## Footprint", "",
        "Memory and CPU come from `docker stats` samples of the framework container during its blocks. Idle is the sample "
        "before its first turn; CPU is the mean over samples taken from the start of the question to the first sound, and over "
        "the whole turn including the reply when --full-reply is on (100% = one core). Cold start is the "
        "wall time of the first `docker compose up --wait` of the framework service, with shared model services already "
        "healthy. The adapter columns show the shared OpenAI Audio adapter for the stacks that use it; it stays up across "
        "those stacks, so its memory includes their combined history.", "",
        "| Framework | Image MiB | Cold start s | Idle MiB | Peak MiB | CPU % in turns | CPU % with reply | Adapter idle MiB | Adapter peak MiB | Adapter CPU % in turns |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for name, item in footprint.get("frameworks", {}).items():
        service = item.get("service") or {}
        adapter = item.get("adapter") or {}
        lines.append(
            f"| {name} | {mib(service.get('image_bytes'))} | {number(item.get('cold_start_s'))} | "
            f"{mib(service.get('idle_mem_bytes'))} | {mib(service.get('peak_mem_bytes'))} | "
            f"{number(service.get('turn_cpu_percent'))} | {number(service.get('full_turn_cpu_percent'))} | {mib(adapter.get('idle_mem_bytes'))} | "
            f"{mib(adapter.get('peak_mem_bytes'))} | {number(adapter.get('turn_cpu_percent'))} |"
        )
    if shared := footprint.get("shared"):
        lines += [
            "", "Shared model services, sampled across the whole run and excluded from the framework rows:", "",
            "| Service | Image MiB | Peak MiB | Mean CPU % |", "| --- | ---: | ---: | ---: |",
        ]
        for service, item in shared.items():
            lines.append(
                f"| {service} | {mib(item.get('image_bytes'))} | {mib(item.get('peak_mem_bytes'))} | "
                f"{number(item.get('mean_cpu_percent'))} |"
            )
    return lines


def write_reports(output, results, paired=(), footprint=None, threshold=COVERAGE_THRESHOLD):
    document = {"coverage_threshold": threshold, "frameworks": results, "paired_audible_ms": list(paired)}
    if footprint:
        document["footprint"] = footprint
    (output / "summary.json").write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    table = [
        "# Voice framework benchmark",
        "",
        f"A turn is **ok** when audible reply onset follows the speech boundary and the transcript events captured "
        f"before the onset contain at least {threshold:.0%} of the reference words. **Fragment** turns replied after the "
        "boundary to an incomplete question; **premature** turns were audible before the boundary; **error** covers "
        "no audible reply and other failures. Latencies are in milliseconds over ok turns only.",
        "",
        "| Framework | Metric | ok / attempted | Unique ok clips | p50 | Mean | Mean 95% CI | SD | p95 |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    fields = ("p50", "mean", "stdev", "p95")
    with (output / "summary.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(("framework", "metric", "ok", "attempted", "unique_ok_clips", *fields, "mean_ci95_low", "mean_ci95_high"))
        for name, result in results.items():
            for metric, values in (result["metrics"] or {"audible_ms": {"n": 0}}).items():
                numbers = [values.get(field) for field in fields]
                ci = values.get("mean_ci95")
                writer.writerow((name, metric, values["n"], result["attempts"], result["unique_ok_clips"], *numbers, *(ci or [None, None])))
                table.append(
                    f"| {name} | {metric} | {values['n']} / {result['attempts']} | {result['unique_ok_clips']} | "
                    + " | ".join([number(numbers[0]), number(numbers[1]), interval(ci), number(numbers[2]), number(numbers[3])])
                    + " |"
                )
    table += [
        "", f"P95 requires {P95_MIN_TURNS} ok turns; the mean interval resamples whole clips and requires "
        f"{BOOTSTRAP_MIN_CLIPS} distinct clips.",
        "", "## Turn outcomes", "",
        "| Framework | ok | ok 95% CI | Fragment | Premature | Error | Pre-boundary PCM | Committed before the end | Committed more than once | ok with onset within 2 s / attempted |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for name, result in results.items():
        counts = result["outcomes"]
        table.append(
            f"| {name} | {counts['ok']} | {rate_interval(result['ok_ci95'])} | {counts['fragment']} | {counts['premature']} | {counts['error']} | "
            f"{result['pre_boundary_pcm']} | {result['early_commits']} | {result['several_commits']} | {result['ok_within_2s']} / {result['attempts']} |"
        )
    if any("early_start" in result for result in results.values()):
        table += [
            "", "## Early start", "",
            "From LiveKit's state when it ended the turn, for the last commit before the reply was heard. Waiting: an "
            "early reply had been started and was still pending. Used: LiveKit took that reply instead of generating a new "
            "one. An early reply that was started and cancelled before the turn ended is not counted. In brackets: the "
            "same counts over ok turns, the ones the reply times come from.", "",
            "| Framework | Turns reported / attempted | Early reply waiting | Early reply used | Turns with several commits |",
            "| --- | ---: | ---: | ---: | ---: |",
        ]
        for name, result in results.items():
            if early := result.get("early_start"):
                table.append(
                    f"| {name} | {early['turns_reported']} / {result['attempts']} ({early['ok_turns_reported']} ok) | "
                    f"{early['waiting']} ({early['ok_waiting']}) | {early['used']} ({early['ok_used']}) | {early['several_reports']} |")
    if paired:
        table += [
            "", "## Paired differences in audible onset", "",
            f"A minus B in ms on clips where both had ok turns (negative: A is faster). Intervals resample clips "
            f"(2,000 draws, seeded) and require {PAIRED_MIN_CLIPS} shared clips.", "",
            "| A | B | Shared clips | Median diff | Median 95% CI | Mean diff | Mean 95% CI |",
            "| --- | --- | ---: | ---: | ---: | ---: | ---: |",
        ]
        for pair in paired:
            table.append(
                f"| {pair['a']} | {pair['b']} | {pair['clips']} | {number(pair['median_diff'])} | "
                f"{interval(pair['median_ci95'])} | {number(pair['mean_diff'])} | {interval(pair['mean_ci95'])} |"
            )
    if any(result["transcription"]["annotated_turns"] for result in results.values()):
        table += [
            "", "## Question heard (70% of words)", "",
            f"Share of measured turns whose concatenated transcript events cover at least {threshold:.0%} of the "
            "reference words (integers spelled out on both sides). Word edits compare the same concatenation with "
            "the reference.", "",
            "| Framework | Question heard (70% of words) | Rate | Word edits / reference words | Word error rate |",
            "| --- | ---: | ---: | ---: | ---: |",
        ]
        for name, result in results.items():
            item = result["transcription"]
            table.append(
                f"| {name} | {item['whole_question_heard']} / {item['annotated_turns']} | {percent(item['whole_question_rate'])} | "
                f"{item['word_edits']} / {item['reference_words']} | {percent(item['word_error_rate'])} |"
            )
    if any("barge_in" in result for result in results.values()):
        table += [
            "", "## Barge-in", "",
            "The client interrupts after a fixed delay of audible reply by streaming a second clip. The signal time runs "
            "from the first interruption frame to the framework's stop-playback message as received by the client "
            "(Voice Pipes `clear_audio`, Hugging Face `input_audio_buffer.speech_started` or a cancelled "
            "`response.done`, Pipecat's `InterruptionFrame` and LiveKit's `AudioOutput.clear_buffer` forwarded by the "
            "benchmark shims as `interrupted`). It measures server-side cancellation signalling, not client playback "
            "buffers. Failures sent no signal within the timeout although the reply would still have been playing; "
            "\"Reply already finished\" turns would have finished playing (first PCM plus received audio duration) "
            "before the interruption; skipped turns had no audible reply after the boundary. Audible after interruption "
            "is the median audible audio received after the interruption started.", "",
            "| Framework | Signalled / attempted | Signal p50 | Signal mean | Signal p95 | Failures | Reply already finished | Skipped | Audible after interruption p50 (ms) | Stopped while playing |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
        for name, result in results.items():
            item = result.get("barge_in")
            if not item:
                continue
            signal = item["signal_ms"] or {}
            leftover = item["audible_after_ms"] or {}
            table.append(
                f"| {name} | {item['attempted'] - item['failures']} / {item['attempted']} | {number(signal.get('p50'))} | "
                f"{number(signal.get('mean'))} | {number(signal.get('p95'))} | {item['failures']} | "
                f"{item['reply_already_finished']} | {item['skipped']} | {number(leftover.get('p50'), 0)} | "
                f"{item['stopped_while_playing']} / {item['attempted']} |"
            )
    if footprint:
        table += footprint_lines(footprint)
    (output / "report.md").write_text("\n".join(table) + "\n", encoding="utf-8")
