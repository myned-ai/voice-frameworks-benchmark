"""Tests for the concurrency test's scheduling, analysis and simulated STT matching."""

import json
import os
import sys
import unittest
import wave
from pathlib import Path

import concurrency

HERE = Path(__file__).resolve().parent
FIXTURES = HERE / "runs" / "human-questions"


class ScheduleTests(unittest.TestCase):
    def test_caller_specs_are_seeded_and_cover_the_turns(self):
        clips = [f"c{i}" for i in range(30)]
        first = concurrency.caller_specs(4, 40, clips, ["w0", "w1"], 7, 12.0, (0.3, 0.9), 100.0)
        again = concurrency.caller_specs(4, 40, clips, ["w0", "w1"], 7, 12.0, (0.3, 0.9), 100.0)
        self.assertEqual(first, again)
        self.assertEqual(len(first), 4)
        for spec in first:
            self.assertEqual(spec["turns"][0][1], True)
            self.assertEqual(len(spec["turns"]), 11)
            self.assertTrue(100.0 <= spec["start_at"] <= 112.0)
            self.assertEqual(len(spec["think"]), len(spec["turns"]))
        single = concurrency.caller_specs(1, 40, clips, ["w0"], 7, 12.0, (0.3, 0.9), 5.0)
        self.assertEqual(single[0]["start_at"], 5.0)
        self.assertEqual(sum(not warmup for _, warmup in single[0]["turns"]), 40)

    def test_block_order_rotates_across_passes_and_levels(self):
        names = ["a", "b", "c", "d"]
        orders = [concurrency.block_order(names, p, 0, 1) for p in (1, 2, 3, 4)]
        self.assertEqual({order[0] for order in orders}, set(names))
        self.assertEqual(concurrency.block_order(names, 1, 1, 1), concurrency.block_order(names, 2, 0, 1))


class AnalysisTests(unittest.TestCase):
    def test_interval_overlap(self):
        mean, peak = concurrency.interval_overlap([(0, 10), (5, 15), (20, 30)], 0, 20)
        self.assertAlmostEqual(mean, 20 / 20)
        self.assertEqual(peak, 2)
        self.assertEqual(concurrency.interval_overlap([], 0, 1), (0.0, 0))

    def test_loaded_window_spans_all_callers(self):
        rows = [
            {"caller": 0, "warmup": True, "speech_start_t": 0, "turn_end_t": 5},
            {"caller": 0, "warmup": False, "speech_start_t": 6, "turn_end_t": 10},
            {"caller": 0, "warmup": False, "speech_start_t": 11, "turn_end_t": 30},
            {"caller": 1, "warmup": False, "speech_start_t": 8, "turn_end_t": 20},
            {"caller": 1, "warmup": False, "speech_start_t": 21, "turn_end_t": 25},
        ]
        self.assertEqual(concurrency.loaded_window(rows), (8, 25))

    def test_sessions_per_process_only_where_the_server_reports_its_process(self):
        sessions = [{"server_pid": 7}, {"server_pid": 9}, {"server_pid": 7}]
        self.assertEqual(concurrency.analyze_block([], sessions, [], "livekit", None, 0.7)["sessions_per_process"], [2, 1])
        self.assertNotIn("sessions_per_process", concurrency.analyze_block([], [{}, {}], [], "pipecat", None, 0.7))


@unittest.skipUnless((FIXTURES / "clips.aligned.json").is_file(), "human fixtures not present")
class SimulatedSttTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(HERE / "sim-providers"))
        os.environ["SIM_MANIFESTS"] = str(FIXTURES / "clips.aligned.json")
        import sim

        cls.sim = sim
        cls.fixtures = sim.load_fixtures()
        cls.entries = json.loads((FIXTURES / "clips.aligned.json").read_text(encoding="utf-8"))

    def pcm(self, entry):
        with wave.open(str(FIXTURES / entry["wav"]), "rb") as audio:
            return audio.readframes(entry["cut_sample"])

    def test_whole_utterance_returns_reference(self):
        for entry in self.entries[:10]:
            pcm = self.pcm(entry)
            segment = pcm[2 * entry["speech_start_sample"]:] + bytes(19200)
            env = self.sim.envelope(segment)
            score, fixture, start = self.sim.match(self.fixtures, env)
            text, share = self.sim.transcript_for(fixture, start, len(env))
            self.assertEqual(fixture.id, entry["id"])
            self.assertEqual(text, entry["transcript"])

    def test_partial_segment_returns_proportional_words(self):
        entry = self.entries[0]
        pcm = self.pcm(entry)
        middle = (entry["speech_start_sample"] + entry["speech_end_sample"]) // 2
        env = self.sim.envelope(pcm[2 * entry["speech_start_sample"]: 2 * middle])
        score, fixture, start = self.sim.match(self.fixtures, env)
        text, share = self.sim.transcript_for(fixture, start, len(env))
        self.assertEqual(fixture.id, entry["id"])
        self.assertTrue(entry["transcript"].startswith(text))
        self.assertLess(share, 0.7)


if __name__ == "__main__":
    unittest.main()
