from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from . import live, open_growth, open_line


class TestSchedule(TestCase):
    def test_isolation_is_explicit_and_never_used_for_an_app_launch(self):
        parser = live.argument_parser()
        args = parser.parse_args(open_line.command(Path("s"), Path("o"), Path("p"), 50, 0.12))
        self.assertEqual(live.rest_phases(args, False, None), {2})
        for independent, task, phases in [
            (True, None, [2]),
            (False, "question", [2]),
            (False, None, [2, 2]),
            (False, None, [1]),
            (False, None, [-1]),
            (False, None, [len(args.apps)]),
        ]:
            args.rest_phase = phases
            with self.assertRaises(ValueError):
                live.rest_phases(args, independent, task)
        self.assertEqual(live.rest_phases(parser.parse_args(["s", "o"]), True, None), set())

    def test_stop_file_storage_and_time_guards(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            g = open_line.GIB

            def limit(offset, used, free):
                return open_line.limit(root, offset, 72000, used * g, free * g, 96 * g)

            self.assertIsNone(limit(1500, 8, 450))
            self.assertEqual(limit(72000, 8, 450), "target")
            self.assertEqual(limit(500, 95, 450), "storage")
            self.assertEqual(limit(500, 8, 120), "storage")
            (root / "STOP").touch()
            self.assertEqual(limit(500, 8, 450), "stop_requested")

    def test_counterfactuals_do_not_change_source_config(self):
        base = {"hemispheres": {"sizes": [64] * 4, "bridges": 1, "tissue": {"Clusters": 4}}}
        for v in open_growth.CONDITIONS:
            c = open_growth.configure(base, 17, v)
            self.assertEqual(c["neuromodulation"], v == "modulated")
            self.assertEqual(c["pair_stdp"], v != "modulated")
            self.assertEqual(c["fixed_topology"], v == "fixed")
            self.assertEqual(c["hemispheres"]["bridges"], int(v != "local"))
        self.assertEqual(base["hemispheres"]["bridges"], 1)
        self.assertEqual(base["hemispheres"]["tissue"], {"Clusters": 4})
        with self.assertRaises(ValueError):
            open_growth.configure(base, 3, "unknown")

    def test_growth_requires_identical_initial_budget(self):
        a, b = {"initial": 2783, "actions": [[], ["kp_6"]]}, {"initial": 2783, "actions": [[], []]}
        self.assertEqual(
            open_growth.compare({"paired": a, "other": b})["other"]["different_actions"], 1
        )
        with self.assertRaises(ValueError):
            open_growth.compare({"paired": a, "other": {"initial": 2784}})

    def test_device_timing_accounts_for_pointer_only_key_state(self):
        from .open_sync import expected

        events, pointer, blocked = expected(["kp_6", "kp_7"], [32767, 1])
        self.assertEqual(pointer, [32767, 1])
        self.assertEqual(blocked, "kp_6")
        self.assertEqual(
            events,
            [
                ("keys", []),
                ("abs", pointer),
                ("button", ["wheel-up", True]),
                ("button", ["wheel-up", False]),
            ],
        )
        events, pointer, blocked = expected(["q", "kp_4"], pointer)
        self.assertEqual(events, [("keys", ["q"]), ("abs", [31743, 1]), ("keys", [])])
        self.assertIsNone(blocked)
