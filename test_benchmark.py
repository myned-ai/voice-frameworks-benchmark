import asyncio
import hashlib
import io
import json
import struct
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import wave
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import replay
from benchmark import (
    StatsSampler,
    load_targets,
    make_schedule,
    parse_bytes,
    parse_stats,
    prepare_workload,
    select_targets,
    summarize_footprint,
)
from label_speech_end import boundary, cut, first_word_start, last_word_end, speech_end
from prepare_models import FILENAME, prepare
from prepare_sets import energy_bounds, label_problem
from replay import Clip, configure, input_frame, measure, output_pcm
from reporting import (
    clip_bootstrap,
    outcome,
    paired_differences,
    question_coverage,
    summary,
    wilson,
    write_reports,
)

HERE = Path(__file__).parent
LOUD = struct.pack("<h", 4096) * 160  # one 10 ms window at 16 kHz


def turn(framework="A", clip="clip", audible=1000.0, warmup=False, **extra):
    row = {"framework": framework, "clip_id": clip, "warmup": warmup, "status": "ok", "audible_ms": audible}
    return {**row, **extra}


class FakeSocket:
    """Simulated PCM WebSocket: replies after the speech boundary and optionally stops when interrupted."""

    def __init__(self, boundary_frames, stop_after=None, early_windows=0, partial_tail=False, short_reply=False):
        self.boundary_frames = boundary_frames
        self.stop_after = stop_after
        self.early_windows = early_windows
        self.partial_tail = partial_tail
        self.short_reply = short_reply
        self.frames = 0
        self.boundary = asyncio.Event()
        self.interrupted_at = None

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exception):
        pass

    async def recv(self):
        return '{"type": "ready", "input_rate": 16000, "output_rate": 16000}'

    async def send(self, frame):
        if isinstance(frame, str):  # a control message such as Voice Pipes' configure, not audio
            return
        self.frames += 1
        if self.frames == self.boundary_frames + 1:
            self.boundary.set()
        if self.boundary.is_set() and self.interrupted_at is None and any(frame):
            self.interrupted_at = time.monotonic()

    async def __aiter__(self):
        if self.early_windows:
            yield LOUD * self.early_windows
            if self.early_windows == 1:
                await self.boundary.wait()
                yield LOUD
            return
        yield bytes(640)
        await self.boundary.wait()
        if self.partial_tail:
            yield LOUD * 2 + b"\x00"
            return
        if self.short_reply:
            yield LOUD * 3
            await asyncio.Event().wait()
        signalled = False
        while True:
            stopped = self.interrupted_at is not None and time.monotonic() - self.interrupted_at >= self.stop_after
            if stopped and not signalled:
                signalled = True
                yield '{"type": "interrupted"}'
            yield bytes(320) if stopped else LOUD
            await asyncio.sleep(0.01)


def options(**extra):
    return SimpleNamespace(protocol="pcm-websocket", url="ws://example.test", output_rate=16000, timeout=1,
                           session_settle=0, threshold_dbfs=-45, barge_in_delay=0.05, barge_in_timeout=0.6, **extra)


class BenchmarkTests(unittest.TestCase):
    def test_matched_config_lists_all_frameworks_and_shared_services(self):
        config = HERE.joinpath("targets.matched.json").resolve()
        targets = load_targets(config)
        self.assertEqual(
            {target["id"] for target in targets},
            {"hf-s2s", "pipecat", "livekit", "livekit-early-start", "livekit-timer", "voice-pipes", "voice-pipes-smart-turn",
             "voice-pipes-bargein", "livekit-500ms-interruption", "hf-s2s-no-live", "hf-s2s-reopen",
             "livekit-195", "livekit-195-early-start", "livekit-195-vad-endpointing", "livekit-195-500ms-interruption",
             "livekit-195-model-per-session", "livekit-191-control", "livekit-191-500ms-interruption-control"},
        )
        self.assertEqual(json.loads(config.read_text())["shared_services"], ["stt", "llm", "tts"])
        adapters = {target["id"]: target["compose"].get("adapters") for target in targets}
        self.assertEqual(adapters["pipecat"], ["speech-api"])
        self.assertIsNone(adapters["voice-pipes"])
        self.assertEqual([target["id"] for target in select_targets(targets, None)],
                         ["hf-s2s", "pipecat", "livekit", "voice-pipes-bargein"])
        # A target with an "excluded" reason runs only when selected explicitly.
        marked = [{"id": "a"}, {"id": "b", "excluded": "upstream bug"}]
        self.assertEqual([t["id"] for t in select_targets(marked, None)], ["a"])
        self.assertEqual([t["id"] for t in select_targets(marked, ["b"])], ["b"])

    def test_removed_paths_stay_removed(self):
        with tempfile.TemporaryDirectory() as temp:
            config = Path(temp) / "targets.json"
            config.write_text(json.dumps({"targets": [{"name": "A", "command": ["adapter"]}]}))
            with self.assertRaisesRegex(ValueError, "invalid WebSocket protocol"):
                load_targets(config)
        self.assertFalse(hasattr(replay, "main"))

    def test_alignment_boundary_rounds_up_and_ignores_punctuation(self):
        end = last_word_end([" how", " left", "?"], [1.0, 1.5, 1.9], [0.24, 0.32, 0.32])
        self.assertAlmostEqual(end, 1.58)
        self.assertEqual(boundary(end, 40_000), 25_280)  # 1.58 s = 25,280 samples, already on a frame
        self.assertEqual(boundary(1.581, 40_000), 25_600)
        self.assertEqual(boundary(end, 25_000), 24_960)
        with self.assertRaisesRegex(ValueError, "No recognised word"):
            last_word_end(["?"], [0.1], [0.1])
        self.assertEqual(first_word_start(["?", " So", " we"], [0.1, 0.64, 1.0]), 10_240)
        clip = Clip("c", Path("c.wav"), bytes(640) + LOUD * 4, "test", None, 320)
        self.assertEqual(clip.speech(), LOUD * 4)

    def test_speech_end_follows_the_voice_past_the_label(self):
        frames, label = 320 * 320, 20 * 512 // 320 * 320
        voice = lambda *parts: [value for value, count in parts for _ in range(count)]  # noqa: E731
        end = lambda *parts: speech_end(voice(*parts), label, frames)  # noqa: E731
        self.assertEqual(end((1, 25), (0.4, 2), (0, 20)), 14_080)  # on until below 0.35: 27 windows, rounded up to 20 ms
        self.assertEqual(end((1, 18), (0, 7), (1, 5), (0, 20)), 15_360)  # the last word starts 160 ms after the label
        self.assertEqual(end((1, 18), (0, 20), (1, 5), (0, 20)), label)  # a later sound isn't part of the question
        self.assertEqual(end((1, 15), (0, 20)), label)  # never before the label
        self.assertEqual(end((1, 400),), frames)
        self.assertEqual(cut(40 * 320, 100 * 320), 50 * 320)
        self.assertEqual(cut(40 * 320, 43 * 320 + 100), 43 * 320)

    def test_recording_goes_on_after_time_zero(self):
        clip = Clip("c", Path("c.wav"), LOUD * 8, "test", None, 0, 320)
        sent = []

        class Socket:
            async def send(self, frame):
                sent.append(frame)

        async def run():
            timeline = {"max_send_lag_ms": 0.0, "speech_frames_late": 0}
            done = asyncio.Event()
            task = asyncio.create_task(replay.replay(Socket(), clip.pcm, options(), timeline, done, b"", clip.speech_end_sample))
            await done.wait()
            before = len(sent)
            await asyncio.sleep(0.1)
            task.cancel()
            return before, timeline

        before, timeline = asyncio.run(run())
        self.assertLess(before * 640, len(clip.pcm))
        frames = len(clip.pcm) // 640
        self.assertEqual(b"".join(sent[:frames]), clip.pcm)
        self.assertEqual(sent[frames], bytes(640))
        self.assertEqual(clip.metadata()["speech_end_sample"], 320)

    def test_odd_number_of_targets_is_balanced_over_twice_as_many_rounds(self):
        targets, clips = [{"id": name} for name in "abcde"], list(range(20))
        with self.assertRaisesRegex(ValueError, "twice"):
            list(make_schedule(targets, clips, 5, 1, True))
        blocks = list(make_schedule(targets, clips, 10, 1, True))
        orders = [[target["id"] for target in order] for order, _ in blocks]
        self.assertEqual(sorted(clip for _, block in blocks for clip in block), clips)
        self.assertEqual(set(Counter((order[i], i) for order in orders for i in range(5)).values()), {2})
        pairs = Counter(pair for order in orders for pair in zip(order, order[1:]))
        self.assertEqual((len(pairs), set(pairs.values())), (20, {2}))

    def test_question_coverage_and_outcomes(self):
        reference = "We had 12 towels, but I put 3 in the wash. How many are left?"
        whole = turn(reference_transcript=reference, transcript_events=[
            {"text": "We had twelve towels, but I put three"}, {"text": "in the wash. How many are left?"},
        ])
        self.assertEqual(question_coverage(whole), 1.0)
        fragment = turn(reference_transcript=reference, transcript_events=[{"text": "We had twelve towels"}])
        self.assertAlmostEqual(question_coverage(fragment), 4 / 15)
        self.assertEqual(outcome(whole), "ok")
        self.assertEqual(outcome(fragment), "fragment")
        self.assertEqual(outcome(fragment, threshold=0.2), "ok")
        self.assertEqual(outcome(turn(status="error", error_kind="premature_audible")), "premature")
        self.assertEqual(outcome(turn(status="error", error="timeout")), "error")
        self.assertEqual(outcome(turn()), "ok")  # No reference: coverage is unknown.
        self.assertEqual(outcome(turn(reference_transcript=reference)), "fragment")  # Nothing heard.

    def test_summary_uses_ok_turns_for_latency_and_reports_whole_question_rate(self):
        reference = "What is the capital of Japan?"
        rows = [
            turn(audible=100, reference_transcript=reference, transcript_events=[{"text": "What is the capital of Japan?"}]),
            turn(audible=900, clip="b", reference_transcript=reference, transcript_events=[{"text": "What is"}]),
            turn(audible=-50, clip="c", status="error", error_kind="premature_audible", error="early",
                 reference_transcript=reference, transcript_events=[{"text": "What is the capital of Japan"}]),
            turn(audible=5000, warmup=True),
        ]
        stats = summary(rows, [{"name": "A"}])["A"]
        self.assertEqual(stats["outcomes"], {"ok": 1, "fragment": 1, "premature": 1, "error": 0})
        self.assertEqual(stats["metrics"]["audible_ms"]["n"], 1)
        self.assertEqual(stats["metrics"]["audible_ms"]["p50"], 100)
        self.assertEqual(stats["transcription"]["whole_question_heard"], 2)
        self.assertEqual(stats["transcription"]["annotated_turns"], 3)
        self.assertEqual(stats["transcription"]["word_edits"], 4)

    def test_summary_keeps_warmup_and_failures_out_of_latency(self):
        rows = [turn(clip="test", audible=value) for value in range(1, 101)]
        rows += [turn(audible=1000, warmup=True), turn(status="error", error="timeout")]
        stats = summary(rows, [{"name": "A"}])["A"]
        self.assertEqual(stats["attempts"], 101)
        self.assertEqual(stats["unique_ok_clips"], 1)
        self.assertEqual(stats["metrics"]["audible_ms"]["mean"], 50.5)
        self.assertEqual(stats["metrics"]["audible_ms"]["p95"], 95)
        self.assertIsNone(summary(rows[:99], [{"name": "A"}])["A"]["metrics"]["audible_ms"]["p95"])

    def test_paired_differences_use_shared_ok_clips(self):
        rows = []
        for clip in range(12):
            rows += [turn("A", str(clip), 1000 + clip), turn("B", str(clip), 1100 + 2 * clip)]
        rows += [turn("A", "only-a", 10), turn("B", "x", 1, status="error")]
        pair, = paired_differences(rows, ["A", "B"])
        self.assertEqual(pair["clips"], 12)
        self.assertEqual(pair["median_diff"], -105.5)
        self.assertEqual(pair["mean_diff"], -105.5)
        self.assertLess(pair["mean_ci95"][0], -105.5)
        self.assertGreater(pair["mean_ci95"][1], -105.5)
        self.assertEqual(pair, paired_differences(rows, ["A", "B"])[0])
        small, = paired_differences(rows[:4], ["A", "B"])
        self.assertEqual(small["clips"], 2)
        self.assertIsNone(small["median_ci95"])

    def test_confidence_interval_resamples_clips_with_repeats(self):
        rows = [{"clip_id": str(clip), "audible_ms": clip} for clip in range(20)]
        interval = clip_bootstrap(rows, "audible_ms", 42)
        self.assertLess(interval[0], 9.5)
        self.assertGreater(interval[1], 9.5)
        self.assertEqual(interval, clip_bootstrap(rows * 4, "audible_ms", 42))
        self.assertIsNone(clip_bootstrap(rows[1:] * 10, "audible_ms", 42))

    def test_footprint_parses_docker_stats_and_summarizes(self):
        self.assertEqual(parse_bytes("1.5GiB"), 1.5 * 2**30)
        self.assertEqual(parse_bytes("12kB"), 12_000)
        output = "\n".join(json.dumps(item) for item in (
            {"Name": "p-pipecat-1", "CPUPerc": "45.50%", "MemUsage": "200MiB / 7.6GiB"},
            {"Name": "p-speech-api-1", "CPUPerc": "3.00%", "MemUsage": "100MiB / 7.6GiB"},
            {"Name": "p-stt-1", "CPUPerc": "150.00%", "MemUsage": "1GiB / 7.6GiB"},
        ))
        self.assertEqual(parse_stats(output)["p-pipecat-1"], (200 * 2**20, 45.5))
        sampler = StatsSampler(
            {"p-pipecat-1": "pipecat", "p-speech-api-1": "speech-api", "p-stt-1": "stt"},
            run=lambda *args, **kwargs: SimpleNamespace(stdout=output),
        )
        sampler.sample()
        sampler.in_turn = True
        sampler.sample()
        record = {
            "cold_start_s": 4.2, "shared_images": {"stt": 5 * 2**20},
            "roles": {"service": {"service": "pipecat", "image_bytes": 2**30, "idle_mem_bytes": 190 * 2**20},
                      "adapter": {"service": "speech-api"}},
            "samples": sampler.samples,
        }
        footprint = summarize_footprint({"Pipecat": record}, ["stt"])
        service = footprint["frameworks"]["Pipecat"]["service"]
        self.assertEqual(service["peak_mem_bytes"], 200 * 2**20)
        self.assertEqual(service["turn_cpu_percent"], 45.5)
        self.assertEqual(footprint["frameworks"]["Pipecat"]["adapter"]["turn_cpu_percent"], 3.0)
        self.assertEqual(footprint["shared"]["stt"]["mean_cpu_percent"], 150.0)
        with tempfile.TemporaryDirectory() as temp:
            write_reports(Path(temp), summary([turn("Pipecat")], [{"name": "Pipecat"}]), [], footprint)
            report = (Path(temp) / "report.md").read_text(encoding="utf-8")
        self.assertIn("## Footprint", report)
        self.assertIn("| Pipecat | 1024 | 4.2 | 190 | 200 | 45.5 | 45.5 | — | 100 | 3.0 |", report)
        self.assertIn("| stt | 5 | 1024 | 150.0 |", report)

    def test_pcm_websocket_uses_raw_audio_and_validates_the_sample_rates(self):
        async def ready():
            return json.dumps({"type": "ready", "input_rate": 16000, "output_rate": 16000})

        socket = SimpleNamespace(recv=ready)
        settings = SimpleNamespace(protocol="pcm-websocket", output_rate=16000)
        asyncio.run(configure(socket, settings))
        settings.output_rate = 24000
        with self.assertRaisesRegex(RuntimeError, "Unexpected PCM WebSocket handshake"):
            asyncio.run(configure(socket, settings))
        pcm = bytes(640)
        self.assertEqual(input_frame(pcm, 0, "pcm-websocket"), pcm)
        self.assertEqual(output_pcm(pcm, "pcm-websocket", {}), pcm)
        timeline = {}
        output_pcm('{"type": "transcript", "text": "hello"}', "pcm-websocket", timeline)
        self.assertEqual(timeline["transcript"], "hello")
        output_pcm('{"type": "transcript", "text": "world", "item_id": "2"}', "pcm-websocket", timeline)
        self.assertNotIn("early", timeline)  # only the LiveKit shim sends it, and only when asked to
        output_pcm('{"type": "early_start", "waiting": true, "used": false}', "pcm-websocket", timeline)
        self.assertEqual(timeline["early"], (True, False))
        rows = [{"framework": "A", "warmup": False, "status": "ok", "clip_id": str(n), "audible_ms": 900.0, "early_start": events}
                for n, events in enumerate(([[500.0, True, True]], [[400.0, True, False], [2000.0, False, False]], [[450.0, False, False]]))]
        early = summary(rows + [{"framework": "A", "warmup": False, "status": "ok", "clip_id": "x"}], [{"name": "A"}])["A"]["early_start"]
        # Counted: the last report before the reply was heard. The second turn committed again after it.
        self.assertEqual((early["turns_reported"], early["waiting"], early["used"], early["several_reports"]), (3, 2, 1, 1))
        self.assertEqual(timeline["transcript_events"], [{"text": "hello"}, {"text": "world", "item_id": "2"}])

    def test_premature_audible_and_early_silent_pcm_have_distinct_outcomes(self):
        clip = Clip("sample", Path("sample.wav"), bytes(1280), "test", None)

        def run_turn(socket, reply_path=None):
            with patch("replay.connect", return_value=socket):
                return asyncio.run(measure(clip, options(), reply_path))

        silent = run_turn(FakeSocket(2))
        self.assertEqual(silent["status"], "ok")
        self.assertLess(silent["first_pcm_ms"], 0)
        self.assertGreaterEqual(silent["audible_ms"], 0)
        for early_windows in (1, 2):
            premature = run_turn(FakeSocket(2, early_windows=early_windows))
            self.assertEqual(premature["error_kind"], "premature_audible")
            self.assertLess(premature["audible_ms"], 0)
        with tempfile.TemporaryDirectory() as directory:
            failed_capture = run_turn(FakeSocket(2, partial_tail=True), Path(directory) / "reply.wav")
            self.assertEqual(failed_capture["status"], "error")
            self.assertEqual(failed_capture["capture_error"], "Received a partial PCM sample")

    def test_barge_in_times_the_interruption_signal(self):
        clip = Clip("question", Path("q.wav"), bytes(1280), "test", None)
        interruption = Clip("stop", Path("s.wav"), LOUD * 20, "test", None)

        def run_turn(socket):
            with patch("replay.connect", return_value=socket):
                return asyncio.run(measure(clip, options(), None, interruption))

        signalled = run_turn(FakeSocket(2, stop_after=0.15))
        self.assertEqual(signalled["status"], "ok")
        self.assertEqual(signalled["barge_in_status"], "ok")
        self.assertEqual(signalled["barge_in_signal"], "interrupted")
        self.assertTrue(signalled["barge_in_while_playing"])
        self.assertEqual(signalled["barge_in_clip_id"], "stop")
        self.assertGreaterEqual(signalled["barge_in_signal_ms"], 140)
        self.assertLess(signalled["barge_in_signal_ms"], 400)
        self.assertGreater(signalled["barge_in_audible_after_ms"], 0)  # audio kept flowing until the signal
        ignored = run_turn(FakeSocket(2, stop_after=60))
        self.assertEqual(ignored["barge_in_status"], "timeout")
        self.assertGreater(ignored["barge_in_playback_remaining_ms"], 0)
        finished = run_turn(FakeSocket(2, short_reply=True))
        self.assertEqual(finished["barge_in_status"], "n/a")
        self.assertNotIn("barge_in_signal_ms", finished)
        premature = run_turn(FakeSocket(2, early_windows=2))
        self.assertEqual(premature["barge_in_status"], "skipped")
        rows = [turn(**row) for row in (signalled, ignored, finished, premature)]
        result = summary(rows, [{"name": "A"}])["A"]["barge_in"]
        self.assertEqual(
            (result["attempted"], result["failures"], result["reply_already_finished"], result["skipped"]), (2, 1, 1, 1),
        )
        self.assertEqual(result["signals"], {"interrupted": 1})
        self.assertEqual(result["stopped_while_playing"], 1)

    def test_full_reply_counts_every_commit_and_keeps_late_text_out_of_coverage(self):
        class Twice(FakeSocket):
            async def __aiter__(self):
                await self.boundary.wait()
                yield '{"type": "transcript", "text": "first half"}'
                yield '{"type": "turn_end"}'
                yield LOUD * 4
                await asyncio.sleep(0.05)
                yield '{"type": "transcript", "text": "second half"}'
                yield '{"type": "turn_end"}'
                yield LOUD * 4
                await asyncio.Event().wait()

        clip = Clip("sample", Path("sample.wav"), bytes(1280), "test", "first half second half")
        onsets = []

        def run_turn(**extra):
            with patch("replay.connect", return_value=Twice(2)), patch("replay.REPLY_QUIET_S", 0.1), patch("replay.MIN_WATCH_S", 0.1):
                return asyncio.run(measure(clip, options(on_audible=lambda: onsets.append(1), **extra)))

        row = run_turn(full_reply=True)
        self.assertEqual(row["commits"], 2)
        self.assertEqual(row["transcript_events"], [{"text": "first half"}])
        self.assertEqual(row["late_transcript_events"], [{"text": "second half"}])
        self.assertGreater(row["last_pcm_t"], row["audible_t"])
        self.assertEqual(run_turn()["commits"], 1)  # leaves at the first sound
        onsets.pop()

        class Superseded(FakeSocket):
            async def __aiter__(self):
                def message(kind, payload):
                    return json.dumps({"type": kind, "payload": payload})

                yield message("control", {"action": "session_ready", "negotiated": {
                    "input_sample_rate": 16000, "output_sample_rate": 16000, "audio_format": "pcm_i16_le", "channels": 1}})
                await self.boundary.wait()
                yield message("control", {"action": "state_changed", "state": "processing"})
                for text in ("first half", "second half"):
                    yield message("message", {"kind": "text", "role": "user", "text": text})
                yield replay.HEADER.pack(1, 0, 0) + LOUD * 4
                await asyncio.Event().wait()

        with patch("replay.connect", return_value=Superseded(2)), patch("replay.REPLY_QUIET_S", 0.1), patch("replay.MIN_WATCH_S", 0.1):
            settings = options(full_reply=True)
            settings.protocol = "voice-pipes"
            silent_replacement = asyncio.run(measure(clip, settings))
        self.assertEqual((silent_replacement["status"], silent_replacement["commits"]), ("ok", 2))
        self.assertEqual(len(onsets), 1)
        result = summary([turn(**row)], [{"name": "A"}])["A"]
        self.assertEqual((result["outcomes"]["fragment"], result["several_commits"], result["early_commits"]), (1, 1, 0))

    def test_wilson_interval(self):
        low, high = wilson(95, 100)
        self.assertAlmostEqual(low, 0.888, places=3)
        self.assertAlmostEqual(high, 0.978, places=3)
        self.assertEqual(wilson(30, 30)[1], 1.0)
        self.assertIsNone(wilson(0, 0))

    def test_each_question_gets_its_own_interruption(self):
        clips = [Clip(name, Path(f"{name}.wav"), bytes(640), name, None) for name in "abc"]
        speeches = [Clip(name, Path(f"{name}.wav"), bytes(640), name, None) for name in "xy"]
        args = SimpleNamespace(manifest="m", tasks=None, seed=1, warmup_manifest="w", warmups=1, barge_in=True,
                               barge_in_manifest="i", barge_in_clip=None, rounds=1, partition_rounds=False)
        with patch("replay.load_clips", side_effect=lambda path: {"m": clips, "w": clips[:1], "i": speeches}[path]):
            pairs = prepare_workload(args, [{"id": "t"}])[2]
        self.assertEqual({key: clip.id for key, clip in pairs.items()}, {"a": "x", "b": "y", "c": "x", None: "x"})

    def test_speech_labels_reject_missed_last_words_and_late_ends(self):
        quiet, loud = struct.pack("<h", 20) * 320, struct.pack("<h", 4096) * 320
        self.assertEqual(energy_bounds(quiet * 5 + loud * 10 + quiet * 5), (5 * 320, 15 * 320))
        entry = {"transcript": "how are you", "recognised": "How are you?", "label_sample": 16_000, "energy_end_ms": 900}
        self.assertIsNone(label_problem(entry))
        self.assertIsNone(label_problem({**entry, "energy_end_ms": 1500}))  # noise after the last word is cut off
        self.assertIn("after the sound", label_problem({**entry, "energy_end_ms": 500}))
        self.assertIn("last word", label_problem({**entry, "transcript": "how are you doing"}))
        self.assertIn("recognised", label_problem({**entry, "recognised": "now"}))

    def test_protocol_interruption_signals(self):
        for protocol, message, kind in (
            ("pcm-websocket", {"type": "interrupted"}, "interrupted"),
            ("hf-s2s", {"type": "input_audio_buffer.speech_started"}, "input_audio_buffer.speech_started"),
            ("hf-s2s", {"type": "response.done", "response": {"status": "cancelled"}}, "response.done:cancelled"),
            ("voice-pipes", {"type": "control", "payload": {"action": "clear_audio", "reason": "barge_in"}},
             "clear_audio:barge_in"),
        ):
            timeline = {"audible": 1.0}
            output_pcm(json.dumps(message), protocol, timeline)
            self.assertEqual(timeline["signal"], kind)

    def test_protocol_endpoint_marks(self):
        for protocol, message, kind in (
            ("pcm-websocket", {"type": "vad_stop"}, "vad_stop"),
            ("pcm-websocket", {"type": "turn_end"}, "turn_end"),
            ("hf-s2s", {"type": "input_audio_buffer.speech_stopped"}, "vad_stop"),
            ("hf-s2s", {"type": "input_audio_buffer.committed"}, "turn_end"),
            ("voice-pipes", {"type": "control", "payload": {"action": "state_changed", "state": "processing"}},
             "turn_end"),
        ):
            timeline = {}
            output_pcm(json.dumps(message), protocol, timeline)
            self.assertEqual(timeline["mark"], kind)
        timeline = {}
        output_pcm(json.dumps({"type": "input_audio_buffer.speech_stopped", "audio_end_ms": 4640}), "hf-s2s", timeline)
        self.assertEqual(timeline["server_vad_stop_audio_ms"], [4640])
        timeline = {}
        output_pcm(json.dumps({"type": "control", "payload": {"action": "state_changed", "state": "speaking"}}),
                   "voice-pipes", timeline)
        self.assertNotIn("mark", timeline)

    def test_framework_selection_uses_config_order_and_rejects_missing_ids(self):
        targets = [{"id": "hf-s2s"}, {"id": "voice-pipes"}]
        self.assertEqual(select_targets(targets, None), targets)
        self.assertEqual(select_targets(targets, ["voice-pipes"]), targets[1:])
        self.assertEqual(select_targets(targets, ["voice-pipes", "hf-s2s"]), targets)
        with self.assertRaisesRegex(ValueError, "Available: hf-s2s, voice-pipes"):
            select_targets(targets, ["pipecat"])

    def test_schedule_balances_positions_and_reuses_each_block(self):
        targets = ["A", "B", "C", "D"]
        clips = ["one", "two", "three"]
        blocks = list(make_schedule(targets, clips, 8, 42))
        self.assertEqual(blocks, list(make_schedule(targets, clips, 8, 42)))
        for position in range(len(targets)):
            self.assertCountEqual((order[position] for order, _ in blocks), targets * 2)
        for _, block in blocks:
            self.assertCountEqual(block, clips)

    def test_partitioned_schedule_balances_order_for_even_counts_and_rejects_odd(self):
        clips = list(range(30))
        for targets in (list("ABCD"), list("ABCDEF")):
            n = len(targets)
            blocks = list(make_schedule(targets, clips, n, 42, partition=True))
            self.assertCountEqual([clip for _, block in blocks for clip in block], clips)
            for position in range(n):
                self.assertCountEqual([order[position] for order, _ in blocks], targets)
            pairs = [pair for order, _ in blocks for pair in zip(order, order[1:])]
            self.assertEqual(len(set(pairs)), n * (n - 1))
            self.assertEqual(len(pairs), n * (n - 1))
        with self.assertRaisesRegex(ValueError, "twice that number"):
            list(make_schedule(list("ABCDE"), clips, 5, 42, partition=True))

    def test_model_setup_verifies_download_and_reuses_valid_file(self):
        data = b"test checkpoint"
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp) / "models"
            with patch("prepare_models.SHA256", hashlib.sha256(data).hexdigest()):
                with patch("prepare_models.urlopen", return_value=io.BytesIO(b"bad data")):
                    with self.assertRaisesRegex(ValueError, "failed SHA-256"):
                        prepare(directory)
                self.assertEqual(list(directory.iterdir()), [])
                with patch("prepare_models.urlopen", return_value=io.BytesIO(data)) as download:
                    self.assertEqual(prepare(directory).read_bytes(), data)
                    self.assertEqual(prepare(directory).read_bytes(), data)
                    self.assertEqual(download.call_count, 1)
                (directory / FILENAME).write_bytes(b"existing corrupt file")
                with self.assertRaisesRegex(ValueError, "Checksum mismatch"):
                    prepare(directory)
                self.assertEqual((directory / FILENAME).read_bytes(), b"existing corrupt file")

    def test_cli_reports_identical_workloads_and_exit_codes(self):
        from websockets.sync.server import serve

        def handler(connection):
            connection.send(json.dumps({"type": "ready", "input_rate": 16000, "output_rate": 16000}))
            replies = connection.request.path == "/ok"
            for count, _ in enumerate(connection, start=1):
                if replies and count == 5:
                    connection.send(json.dumps({"type": "transcript", "text": "one"}))
                    connection.send(LOUD * 4)

        with serve(handler, "127.0.0.1", 0) as server, tempfile.TemporaryDirectory() as temp:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            port = server.socket.getsockname()[1]
            root = Path(temp)
            manifest = []
            for name in ("one", "two", "three"):
                with wave.open(str(root / f"{name}.wav"), "wb") as audio:
                    audio.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
                    audio.writeframes(bytes(640))
                manifest.append({"id": name, "wav": f"{name}.wav", "speech_end_sample": 320, "transcript": name})
            (root / "clips.json").write_text(json.dumps(manifest), encoding="utf-8")
            targets = {"targets": [
                {"name": name, "protocol": "pcm-websocket", "url": f"ws://127.0.0.1:{port}/{path}", "output_rate": 16000}
                for name, path in (("A", "ok"), ("B", "silent"))
            ]}
            (root / "targets.json").write_text(json.dumps(targets), encoding="utf-8")

            def cli(output, *extra):
                return subprocess.run(
                    [
                        sys.executable, "-B", str(HERE / "benchmark.py"), "--config", str(root / "targets.json"),
                        "--manifest", str(root / "clips.json"), "--output", str(root / output), "--rounds", "2",
                        "--warmups", "1", "--tasks", "2", "--between-turns", "0", "--session-settle", "0",
                        "--timeout", "0.4", *extra,
                    ],
                    capture_output=True, text=True, check=False,
                )

            result = cli("run")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(cli("strict", "--strict").returncode, 1)
            stats = json.loads((root / "run" / "summary.json").read_text(encoding="utf-8"))
            self.assertEqual(stats["frameworks"]["A"]["attempts"], 4)
            self.assertEqual(stats["frameworks"]["B"]["outcomes"]["error"], 4)
            self.assertEqual(stats["paired_audible_ms"][0]["clips"], 0)
            rows = [json.loads(line) for line in (root / "run" / "turns.jsonl").read_text(encoding="utf-8").splitlines()]
            self.assertEqual(len(rows), 12)
            for round_number in (1, 2):
                def workload(name):
                    return [
                        (row["clip_id"], row["wav_sha256"], row["warmup"]) for row in rows
                        if row["framework"] == name and row["round"] == round_number
                    ]
                self.assertEqual(workload("A"), workload("B"))
            report = (root / "run" / "report.md").read_text(encoding="utf-8")
            for heading in ("## Turn outcomes", "## Paired differences", "## Question heard (70% of words)"):
                self.assertIn(heading, report)


if __name__ == "__main__":
    unittest.main()
