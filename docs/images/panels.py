"""Draw the logo, badges and every figure from the published results, in one theme: python docs/images/panels.py"""
import json
import random
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parent.parent
RUN = ROOT / "results" / "rerun"
FOLLOWUP = "../followup/"  # LiveKit Agents 1.9.5, the run of 2026-12-18
LIVEKIT = "LiveKit Agents 1.9.5"
sys.path.insert(0, str(ROOT))
import reporting  # noqa: E402  the same ok rule as the reports

FONT = "font-family=\"-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif\""
# The one palette for every figure, badge and diagram in the repository.
THEMES = {"light": dict(bg="#f8f6f1", ink="#14213d", soft="#55607a", accent="#1f7a5c", bar="#aab2c5", track="#e9e6de", line="#dedad0"),
          "dark": dict(bg="#14213d", ink="#f5f1e8", soft="#b3bcd1", accent="#7fd8b5", bar="#7c88a6", track="#243152", line="#2c3a5e")}
W = 640  # narrow enough that the text stays readable on a phone
# Alphabetical, the order of every table and figure.
ORDER = (("Hugging Face Speech-to-Speech", "HF Speech-to-Speech"), (LIVEKIT, "LiveKit"), ("Pipecat", "Pipecat"),
         ("Voice Pipes", "Voice Pipes"))
SHOWN = [shown for _, shown in ORDER]
MIN_SHARE = 0.9  # a median reply time is shown only where at least this share of turns completed


def load(path):
    return json.loads((RUN / path).read_text(encoding="utf-8"))


def text(x, y, value, size, fill, extra=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" {extra}>{value}</text>'


def save(name, width, height, body, background=None):
    card = f'<rect width="{width}" height="{height}" rx="12" fill="{background}"/>\n' if background else ""
    (HERE / name).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
                             f'viewBox="0 0 {width} {height}" {FONT}>\n{card}' + "\n".join(b for b in body if b) + "\n</svg>\n",
                             encoding="utf-8", newline="\n")


def head(c, label, title):
    return [text(24, 34, label.upper(), 12, c["accent"], 'font-weight="700" letter-spacing="1.5"'),
            text(24, 64, title, 22, c["ink"], 'font-weight="700"')]


def group(c, y, title, rows, label, top=None, inside=None):
    """A titled group of four bars. Every framework has the same bar colour. `inside` writes a remark on one bar."""
    top = top or max(v for _, v in rows)
    out = [text(24, y, title, 13, c["soft"], 'font-weight="600"')]
    for i, (name, v) in enumerate(rows):
        row = y + 26 + i * 34
        out += [text(24, row + 5, name, 15, c["ink"]),
                f'<rect x="200" y="{row - 9}" width="{max(3, 330 * v / top):.1f}" height="18" rx="3" fill="{c["bar"]}"/>',
                text(208, row + 4, (inside or {}).get(name, ""), 11.5, c["ink"]) if (inside or {}).get(name) else "",
                text(W - 24, row + 5, label(v), 15, c["ink"], 'font-weight="700" text-anchor="end"')]
    return out


def rule(c, y):
    return f'<rect x="24" y="{y}" width="{W - 48}" height="1" fill="{c["line"]}"/>'


def note(c, y, lines):
    return [f'<rect x="24" y="{y - 13}" width="3" height="{18 * len(lines) + 2}" fill="{c["accent"]}"/>'] + [
        text(36, y + 18 * i, line, 13, c["soft"]) for i, line in enumerate(lines)]


def reply_medians(path, names):
    turns = [json.loads(line) for line in (RUN / path).read_text(encoding="utf-8").splitlines()]
    return [statistics.median(t["audible_ms"] / 1000 for t in turns
                              if t["framework"] == name and not t["warmup"] and reporting.outcome(t) == "ok") for name in names]


def ok_times(path, name):
    turns = [json.loads(line) for line in (RUN / path).read_text(encoding="utf-8").splitlines()]
    return [t["audible_ms"] / 1000 for t in turns if t["framework"] == name and not t["warmup"] and reporting.outcome(t) == "ok"]


FOOTPRINT = {**load("questions/summary.json")["footprint"]["frameworks"],
             LIVEKIT: load(FOLLOWUP + "questions/summary.json")["footprint"]["frameworks"][LIVEKIT]}
# The Hugging Face row is the follow-up run with turn reopening on, and LiveKit's the run on 1.9.5, as in the README table.
TURNS = [ok_times("questions-hf-reopen/turns.jsonl", "Hugging Face Speech-to-Speech (turn reopening on)")] + [
    ok_times((FOLLOWUP if key == LIVEKIT else "") + "questions/turns.jsonl", key) for key, _ in ORDER[1:]]
MATCHED = [statistics.median(v) for v in TURNS]
DEFAULTS = [statistics.median(ok_times(path + "defaults-questions/turns.jsonl", name)) for path, name in (
    ("", "HF Speech-to-Speech defaults"), (FOLLOWUP, "LiveKit Agents 1.9.5 defaults"), ("", "Pipecat defaults"),
    ("", "Voice Pipes defaults + early cancel"))]


def load_rows(run):
    """The rows of one test of simultaneous conversations: LiveKit 1.9.5 from its own run, the others from the main run."""
    rows = [r for r in load(f"concurrency-{run}/summary.json") if "LiveKit" not in r["framework"]]
    return rows + ([r for r in load(f"{FOLLOWUP}concurrency-{run}/summary.json") if r["framework"] == LIVEKIT] if run != "nolive" else [])


SCALING = {(r["framework"], r["level"]): r["framework_cpu_percent"] for r in load_rows("one") if r["level"] <= 32}
LEVELS = (32, 48, 64)
LOAD = {(run, r["framework"], r["level"]): r for run in ("one", "four", "nolive")
        for r in load_rows(run) if r["level"] in LEVELS}
LOAD_ROWS = (("HF Speech-to-Speech", "one", "Hugging Face Speech-to-Speech", "1 process, 2 cores"),
             ("HF Speech-to-Speech", "nolive", "Hugging Face Speech-to-Speech (live transcription off)", "live transcription off"),
             ("LiveKit", "one", LIVEKIT, "our server: 1 process, 2 cores"),
             ("LiveKit", "four", LIVEKIT, "4 processes, 4 cores"),
             ("Pipecat", "one", "Pipecat", "our server: 1 process, 2 cores"),
             ("Pipecat", "four", "Pipecat", "4 processes, 4 cores"),
             ("Voice Pipes", "one", "Voice Pipes", "1 process, 2 cores"))

save("logo.svg", 64, 64, [f'<rect x="{x}" y="{32 - h / 2}" width="6" height="{h}" rx="3" fill="#1f7a5c"/>'
                          for x, h in ((5, 18), (17, 36), (29, 56), (41, 36), (53, 18))])
for name, label, width in (("apache", "Apache-2.0", 98), ("python", "Python", 74), ("docker", "Docker", 74), ("cpu", "CPU inference", 116)):
    # One file per badge, so the colours are mid-tones that read on a light and on a dark page.
    save(f"badge-{name}.svg", width, 26, [f'<rect x="0.75" y="0.75" width="{width - 1.5}" height="24.5" rx="12.25" fill="none" stroke="#8a93a8" stroke-width="1.5"/>',
                                          text(width / 2, 17.5, label, 13, "#7b859c", 'font-weight="600" text-anchor="middle"')])

for theme, c in THEMES.items():
    body = head(c, "Runtime footprint · one conversation", "Framework CPU and memory, lower is better")
    body += group(c, 100, "CPU during a turn, % of one core",
                  [(shown, FOOTPRINT[key]["service"]["turn_cpu_percent"]) for key, shown in ORDER], lambda v: f"{v:.1f}%")
    body += [rule(c, 258)] + group(c, 286, "Peak memory",
                                   [(shown, FOOTPRINT[key]["service"]["peak_mem_bytes"] / 2**20) for key, shown in ORDER],
                                   lambda v: f"{v:,.0f} MiB", inside={"HF Speech-to-Speech": "built to hold its models in this process"})
    body += note(c, 462, ["Framework process only. The shared models used far more CPU, and are not counted.",
                          "Voice Pipes ran a build with only the features this benchmark uses. See the notes."])
    save(f"footprint-{theme}.svg", W, 500, body, c["bg"])

    top = max(MATCHED + DEFAULTS)
    body = head(c, "Reply time · questions", "Median time to the first sound of the reply")
    body += group(c, 100, "Matched settings: all four end a turn by the same rule", list(zip(SHOWN, MATCHED)), lambda v: f"{v:.2f} s", top)
    body += [rule(c, 258)] + group(c, 286, "Each framework's default settings", list(zip(SHOWN, DEFAULTS)), lambda v: f"{v:.2f} s", top)
    body += note(c, 462, ["Lower is better. One scale, from zero. Defaults wait different silences before replying.",
                          "Part of Pipecat's and HF's matched gap comes from our setup; see the notes."])
    save(f"reply-{theme}.svg", W, 500, body, c["bg"])

    columns = (398, 484, 570)
    body = head(c, "Simultaneous conversations · stand-in models", "Turns completed, and median reply time")
    body += [text(24, 100, "Simultaneous conversations", 13, c["soft"], 'font-weight="600"')]
    body += [text(x, 100, level, 13, c["soft"], 'font-weight="600" text-anchor="middle"') for x, level in zip(columns, LEVELS)]
    for i, (name, run, key, sub) in enumerate(LOAD_ROWS):
        y = 136 + i * 54
        body += [rule(c, y - 26), text(24, y, name, 15, c["ink"]), text(24, y + 16, sub, 11.5, c["soft"])]
        for x, level in zip(columns, LEVELS):
            row = LOAD[(run, key, level)]
            done, tried = row["ok"], row["attempted"]
            share = "100%" if done == tried else f"{min(99, round(100 * done / tried))}%"
            body += [f'<rect x="{x - 34}" y="{y - 16}" width="68" height="24" rx="4" fill="{c["track"]}"/>',
                     f'<rect x="{x - 34}" y="{y - 16}" width="{68 * done / tried:.1f}" height="24" rx="4" fill="{c["bar"]}"/>' if done else "",
                     text(x, y + 1, share, 14, c["ink"], 'font-weight="700" text-anchor="middle"'),
                     text(x, y + 22, f'{row["audible_ms"]["p50"] / 1000:.1f} s' if done >= MIN_SHARE * tried else "–", 11.5, c["soft"], 'text-anchor="middle"')]
    end = 136 + len(LOAD_ROWS) * 54
    body += note(c, end + 4, ["Stand-in models with a fixed delay: the frameworks' own overhead, not a deployment",
                             "with real models and not the most any framework can serve. Reply time is shown",
                             "where at least 90% of turns completed."])
    save(f"concurrency-{theme}.svg", W, end + 64, body, c["bg"])

    # One dot per turn: the distribution behind the matched medians.
    left, right, top_s = 200, W - 24, 4.5
    sx = lambda v: left + (right - left) * v / top_s
    body = head(c, "Reply time · questions · matched settings", "Every turn that heard the question")
    rng = random.Random(1)
    for tick in range(5):
        body += [f'<rect x="{sx(tick):.1f}" y="92" width="1" height="232" fill="{c["line"]}"/>',
                 text(f"{sx(tick):.1f}", 342, f"{tick} s", 12, c["soft"], 'text-anchor="middle"')]
    for i, (name, values) in enumerate(zip(SHOWN, TURNS)):
        y = 132 + i * 56
        body += [text(24, y + 5, name, 15, c["ink"]), text(24, y + 21, f"{len(values)} turns", 11.5, c["soft"])]
        body += [f'<circle cx="{sx(v):.1f}" cy="{y + rng.uniform(-13, 13):.1f}" r="2.6" fill="{c["bar"]}" fill-opacity="0.6"/>' for v in values]
        mid = statistics.median(values)
        body += [f'<rect x="{sx(mid) - 1.25:.1f}" y="{y - 19}" width="2.5" height="38" rx="1.25" fill="{c["ink"]}"/>',
                 text(f"{sx(mid):.1f}", y - 24, f"{mid:.2f} s", 12.5, c["ink"], 'font-weight="700" text-anchor="middle"')]
    body += note(c, 378, ["End of the question to the first sound of the reply. The line is the median; lower",
                          "is better. Only turns that heard the question count, so compare frameworks with",
                          "the paired differences in the table below."])
    save(f"reply-turns-{theme}.svg", W, 438, body, c["bg"])

    # Framework CPU as conversations are added.
    x0, x1, y0, y1 = 64, 436, 330, 110
    px = lambda level: x0 + (x1 - x0) * (level - 1) / 31
    py = lambda cpu: y0 - (y0 - y1) * cpu / 200
    body = head(c, "Simultaneous conversations · stand-in models", "Framework CPU as conversations are added")
    for cpu in (0, 50, 100, 150, 200):
        dash = ' stroke-dasharray="4 3"' if cpu == 200 else ""
        body += [f'<line x1="{x0}" y1="{py(cpu):.1f}" x2="{x1}" y2="{py(cpu):.1f}" stroke="{c["soft"] if cpu == 200 else c["line"]}"{dash}/>',
                 text(x0 - 10, py(cpu) + 4, f"{cpu}%", 12, c["soft"], 'text-anchor="end"')]
    body += [text(x0 + 6, py(200) - 7, "Limit: 2 cores", 12, c["soft"])]
    body += [text(f"{px(level):.1f}", y0 + 20, level, 12, c["soft"], 'text-anchor="middle"') for level in (1, 8, 16, 32)]
    body += [text((x0 + x1) / 2, y0 + 40, "Simultaneous conversations", 12, c["soft"], 'text-anchor="middle"')]
    ends = sorted((SCALING[(key, 32)], shown) for key, shown in ORDER)
    labels = []
    for cpu, shown in ends:  # keep the end labels at least 17 px apart
        y = py(cpu) + 4
        labels.append((min(y, labels[-1][0] - 17) if labels else y, cpu, shown))
    for key, shown in ORDER:
        points = [(px(level), py(SCALING[(key, level)])) for level in (1, 8, 16, 32)]
        body += [f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in points)}" fill="none" stroke="{c["soft"]}" stroke-width="2" stroke-linejoin="round"/>']
        body += [f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.5" fill="{c["soft"]}" stroke="{c["bg"]}" stroke-width="1.5"/>' for x, y in points]
    body += [text(x1 + 12, f"{y:.1f}", f'{shown} <tspan font-weight="700">{cpu:.0f}%</tspan>', 13, c["ink"]) for y, cpu, shown in labels]
    body += note(c, 404, ["Framework container only, one process on two cores; 100% is one core. Lower is",
                          "better. The models are fixed-delay stand-ins, so this is not a real deployment."])
    save(f"concurrency-cpu-{theme}.svg", W, 446, body, c["bg"])

    # The setup, in place of a diagram in another style.
    def box(x, y, w, h, title, lines=(), fill=None):
        out = [f'<rect x="{x + .5}" y="{y + .5}" width="{w}" height="{h}" rx="8" fill="{fill or "none"}" stroke="{c["accent"] if fill else c["soft"]}"/>']
        if lines:
            out += [text(x + 14, y + 26, title, 14, c["ink"], 'font-weight="700"')]
            out += [text(x + 14, y + 46 + 15 * i, line, 12, c["soft"]) for i, line in enumerate(lines) if line]
        else:
            out += [text(x + w / 2, y + h / 2 + 4.5, title, 13.5, c["ink"], 'font-weight="600" text-anchor="middle"')]
        return out

    def arrow(x, y, length):
        return [f'<rect x="{x}" y="{y - 1.5}" width="{length - 8}" height="3" fill="{c["ink"]}"/>',
                f'<path d="M{x + length - 10} {y - 6} L{x + length} {y} L{x + length - 10} {y + 6} Z" fill="{c["ink"]}"/>']

    body = head(c, "The setup", "Same speech, same models, same machine")
    body += box(24, 137, 120, 72, "Test client", ("Replays recorded", "speech"))
    for i, name in enumerate(SHOWN):
        body += box(172, 98 + i * 40, 168, 30, name)
    body += arrow(148, 173, 20)
    # Three frameworks reach the speech models through the adapter; Voice Pipes goes straight to them.
    body += [f'<rect x="368.5" y="98.5" width="84" height="110" rx="8" fill="none" stroke="{c["soft"]}" stroke-dasharray="5 3"/>',
             text(410.5, 149, "Our audio", 13, c["ink"], 'font-weight="600" text-anchor="middle"'),
             text(410.5, 166, "adapter", 13, c["ink"], 'font-weight="600" text-anchor="middle"')]
    for i in range(3):
        body += arrow(344, 113 + i * 40, 20)
    body += arrow(456, 153, 20) + arrow(344, 233, 132)
    body += box(480, 98, 135, 150, "Shared models", ("Parakeet", "recognition", "", "Qwen, llama.cpp", "language model", "", "Pocket TTS · voice"), c["track"])
    body += [text(24, 290, "One Google Cloud c3-highcpu-176  ·  two CPU cores per framework  ·  no GPU", 13, c["ink"], 'font-weight="600"')]
    body += note(c, 326, ["The adapter carries recognition and the voice for three frameworks; Voice Pipes",
                          "calls those two directly. All four call the language model directly."])
    save(f"setup-{theme}.svg", W, 364, body, c["bg"])
