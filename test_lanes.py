import json
import unittest
from pathlib import Path

import lanes
from benchmark import load_targets, make_schedule

HERE = Path(__file__).resolve().parent


def topology(nodes, cores):
    total = nodes * cores
    return "# header\n" + "\n".join(
        f"{cpu},{cpu % total},{cpu % total // cores // 2},{cpu % total // cores}" for cpu in range(2 * total))


class LaneTests(unittest.TestCase):
    def test_lanes_use_whole_cores_and_stay_on_one_node(self):
        nodes = lanes.parse_topology(topology(4, 22))
        node_of = {cpu: node for node, cores in nodes.items() for core in cores for cpu in core}
        sibling = {cpu: core for cores in nodes.values() for core in cores for cpu in core}
        used = []
        for lane in lanes.allocate(nodes, 8):
            own = {}
            for kind, roles in lane.items():
                self.assertEqual(set(roles), {"framework", "stt", "llm", "tts", "speech-api", "client"})
                groups = {frozenset(int(cpu) for cpu in value.split(",")) for value in roles.values()}
                own[kind] = [cpu for group in groups for cpu in group]
                self.assertEqual(len(own[kind]), len(set(own[kind])))  # roles never overlap
                self.assertTrue(all(set(sibling[cpu]) <= group for group in groups for cpu in group))
            self.assertEqual(set(own["real"]), set(own["simulated"]))
            self.assertEqual(lane["real"]["framework"], lane["simulated"]["framework"])
            self.assertEqual(len({node_of[cpu] for cpu in own["real"]}), 1)
            used += own["real"]
        self.assertEqual(len(used), len(set(used)))
        with self.assertRaises(SystemExit):
            lanes.allocate(nodes, 9)

    def test_compose_shifts_ports_and_pins_every_limited_service(self):
        source = (HERE / "compose.yaml").read_text(encoding="utf-8")
        cpus = {role: role for role in ("framework", "stt", "llm", "tts", "speech-api", "client")}
        text = lanes.lane_compose(source, 3, cpus)
        self.assertIn('"127.0.0.1:11803:8800"', text)
        self.assertNotIn('"127.0.0.1:8803:', text)
        self.assertEqual(text.count("cpuset:"), source.count("    cpus: "))
        for service in ("stt", "llm", "tts", "speech-api"):
            self.assertEqual(text.count(f'cpuset: "{service}"'), 1)

    def test_every_address_moves_to_the_ports_of_the_lane(self):
        ports = set()
        for name in ("targets.matched.json", "targets.defaults.json"):
            text = lanes.lane_targets((HERE / name).read_text(encoding="utf-8"), 3)
            config = json.loads(text)
            ports |= {url.split(":")[2].split("/")[0] for url in (config["llm_warmup_url"], *(t["url"] for t in config["targets"]))}
        self.assertEqual(ports, {"11089", "11765", "11800", "11802", "11803", "11810", "11820", "11821"})

    def test_plan_names_existing_targets_and_covers_every_round_pass_and_level_once(self):
        jobs = lanes.plan()
        self.assertEqual(len({name for name, *_ in jobs}), len(jobs))
        for name, _, _, arguments in jobs:
            config = arguments[arguments.index("--config") + 1] if "--config" in arguments else "targets.matched.json"
            known = {target["id"] for target in load_targets(HERE / config)}
            chosen = [arguments[i + 1] for i, value in enumerate(arguments) if value == "--framework"]
            self.assertLessEqual(set(chosen), known, name)
        self.assertEqual(sum(name.startswith("questions-r") for name, *_ in jobs), 10)
        self.assertFalse([name for name, _, _, arguments in jobs if "livekit-timer" in arguments])  # opt-in only
        levels = [(arguments[arguments.index("--only-pass") + 1], level) for name, _, _, arguments in jobs if "-one-" in name
                  for level in arguments[arguments.index("--only-levels") + 1].split(",")]
        self.assertCountEqual(levels, [(str(n), str(level)) for n in (1, 2, 3) for level in (1, 8, 16, 32, 48, 64)])

    def test_followup_plan_runs_only_livekit_and_the_voice_pipes_control(self):
        jobs = lanes.plan_followup()
        self.assertEqual(len({name for name, *_ in jobs}), len(jobs))
        chosen = set()
        for name, _, _, arguments in jobs:
            config = arguments[arguments.index("--config") + 1] if "--config" in arguments else "targets.matched.json"
            known = {target["id"] for target in load_targets(HERE / config)}
            picked = {arguments[i + 1] for i, value in enumerate(arguments) if value == "--framework"}
            self.assertLessEqual(picked, known, name)
            chosen |= picked
            if "--rounds" in arguments:
                # Every job must build its schedule: the order of the targets is balanced only for some round counts.
                count = int(arguments[arguments.index("--rounds") + 1])
                self.assertEqual(len(list(make_schedule(sorted(picked), list(range(200)), count, 42, partition=True))), count, name)
        self.assertEqual(chosen, {"livekit-195", "livekit-195-early-start", "livekit-195-vad-endpointing",
                                  "livekit-195-500ms-interruption", "livekit-195-defaults", "livekit-195-model-per-session",
                                  "livekit-191-control", "livekit-191-500ms-interruption-control", "livekit", "voice-pipes-bargein",
                                  "voice-pipes-defaults"})
        self.assertTrue(all("-two-" in name for name, *_ in jobs[:3]))  # the session split is read from these first
        # The published plan is untouched: it never selects a 1.9.5 target.
        self.assertFalse([name for name, _, _, arguments in lanes.plan() if any("livekit-195" in a for a in arguments)])

    def test_memory_over_time_compares_the_first_and_last_minutes_under_load(self):
        block = {"sessions": [{"ready_t": 0, "close_t": 3600}, {"ready_t": 10, "close_t": 3590}],
                 "samples": [[t, name, 100 + t if name == "livekit" else 1, 0.0] for t in range(0, 3700, 10)
                             for name in ("livekit", "stt")]}
        result = lanes.memory_over_time(block, "livekit")
        self.assertEqual((result["first_bytes"], result["last_bytes"], result["peak_bytes"]), (260, 3540, 3690))

    def test_footprints_merge_by_metric(self):
        merged = lanes.merge_footprints([
            {"a": {"cold_start_s": s, "service": {"turn_cpu_percent": c, "peak_mem_bytes": p, "service": "x"}}}
            for s, c, p in ((1, 2, 5), (2, 4, 9), (9, 6, 7))])
        self.assertEqual(merged, {"a": {"cold_start_s": 2, "service": {"turn_cpu_percent": 4, "peak_mem_bytes": 9, "service": "x"}}})


if __name__ == "__main__":
    unittest.main()
