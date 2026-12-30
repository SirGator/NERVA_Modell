"""Regression checks for the split history, motor-only interventions and paired outcomes."""

import importlib.util
from collections import Counter
from copy import deepcopy
from unittest import TestCase, skipUnless

from sensory_organization.trials import read

from . import audit_motor_input as audit
from . import motor_input as study
from . import motor_position as location


class MotorInputTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = read(study.RESULT)

    def test_predefined_pairs(self):
        result = audit.audit(self.rows)
        summary = result["summary"]["64_distributed"]["1200"]
        self.assertEqual(len(result["starts"]["64_distributed"]), 12)
        compare = summary["vga"]["g35_vs_g50"]
        self.assertEqual(compare["wins_ties_losses"], [0, 12, 0])
        self.assertEqual(compare["saturated_both"], 7)
        self.assertEqual(compare["different_outputs"], 0)
        self.assertEqual(compare["different_counts"], 1)
        frozen = summary["vga"]["fixed"]
        self.assertEqual(frozen["spiking_cells"], 49)
        self.assertEqual(frozen["selected_channels"], 22)
        self.assertEqual(frozen["outputs"], 72)

    def test_input_band_excludes_firing_target_and_nonnegative_cells(self):
        row = self.rows[3]["checkpoints"][-1]
        panel = deepcopy(row["panel"])
        states = [v["local_state"] for v in panel["targets"].values()]
        for state in states:
            state.update(current=-1.0, firing_rate=0.0, input_rate=0.0)
        for state, rate in zip(states, [34.99, 35, 49.99, 50, 45, 43]):
            state["input_rate"] = rate
        states[4]["firing_rate"] = 8
        states[5]["current"] = 0
        panel["changed"] = 104
        self.assertEqual(audit.state(panel, set(row["keys"]), True)["eligible"], 2)
        panel["changed"] -= 1
        with self.assertRaises(ValueError):
            audit.state(panel, set(row["keys"]), True)

    def test_clock_feedback_configuration_and_cells(self):
        row = self.rows[3]
        mutations = [
            lambda a: a["config"].update(distributed=False),
            lambda a: a["checkpoints"][0].update(end=199),
            lambda a: a["checkpoints"][0]["windows"][0].__setitem__(0, 2561),
            lambda a: a["checkpoints"][0]["windows"][0].__setitem__(1, 526),
            lambda a: a["checkpoints"][1].update(previous=["unexpected"]),
            lambda a: a["checkpoints"][0]["packets"].pop(),
            lambda a: a["checkpoints"][0]["packets"][0].update(raw=-1),
            lambda a: a["checkpoints"][0]["panel"]["responses"].pop("intact"),
            lambda a: a["checkpoints"][0]["panel"]["targets"].popitem(),
            lambda a: next(iter(a["checkpoints"][0]["panel"]["targets"].values()))[
                "local_state"
            ].update(input_rate=float("nan")),
        ]
        for change in mutations:
            other = deepcopy(row)
            change(other)
            with self.subTest(change=change), self.assertRaises(ValueError):
                audit.line(study.CASES[3], other)

    def test_incomplete_history_and_swapped_keyboard(self):
        first = self.rows[0]
        with self.assertRaisesRegex(ValueError, "incomplete history"):
            audit.audit([first | {"checkpoints": []}])
        swapped = deepcopy(self.rows[1])
        for segment in swapped["checkpoints"]:
            segment["keys"].reverse()
        with self.assertRaisesRegex(ValueError, "keyboard"):
            audit.audit([first, swapped])

    def test_validated_motor_channel_requires_a_spike(self):
        saved = self.rows[3]["checkpoints"][-1]
        panel = deepcopy(saved["panel"])
        tr = panel["responses"]["intact"][0][0]
        tr["motor"] = [1] + [0] * 104
        for keys in (["unknown"], saved["keys"][:1] * 2, saved["keys"][1:2]):
            tr["keys"] = keys
            with self.assertRaises(ValueError):
                audit.responses(panel, saved["keys"], "vga")

    def test_restored_uninterrupted_run_includes_every_detail_packet(self):
        a, b = self.rows[3]["checkpoints"]
        joined = a | {
            "end": 1200,
            "checkpoint": b["checkpoint"],
            "packets": a["packets"] + b["packets"],
            "windows": a["windows"] + b["windows"],
        }
        location.verify_continuation(joined, (a, b))
        joined["packets"].reverse()
        with self.assertRaises(ValueError):
            location.verify_continuation(joined, (a, b))

    def test_cyclic_shifts_preserve_rgb_histograms(self):
        images = location.stimuli()
        self.assertEqual(len(set(images.values())), 9)
        self.assertEqual(images["vga"], study.stimulus())
        for suffix in ("", "_half"):
            counts = Counter(images["vga" + suffix][15:])
            for k in ("x", "y", "xy"):
                self.assertEqual(Counter(images[k + suffix][15:]), counts)
        self.assertEqual(
            images["vga"][15:18], images["xy"][15 + 200 * 1920 + 960 : 15 + 200 * 1920 + 963]
        )

    @skipUnless(importlib.util.find_spec("compression"), "repacking needs Python 3.14")
    def test_one_second_packets_are_lossless_and_order_sensitive(self):
        lines = [str(i).encode() for i in range(study.PACKET)]
        self.assertNotEqual(study.packed(lines)["sha256"], study.packed(lines[::-1])["sha256"])
        with self.assertRaises(ValueError):
            study.packed(lines[1:])
        with self.assertRaises(ValueError):
            study.packed(lines[1:] + [b"embedded\nnewline"])

    def test_distinct_channel_marginals_need_not_mean_more_active_windows(self):
        left = [{"keys": ["a"]}] * study.LOOK
        right = [{"keys": ["b"]}] * study.LOOK
        values = location.temporal_control(left, right)
        self.assertEqual(values["within_key_distance"], 0)
        self.assertEqual(values["across_key_distance"], 2)
        self.assertEqual(values["across_mismatch"], study.LOOK)
        # Within each half both channels occur equally often, in opposite orders.
        mixed = [left[0], right[0]] * (study.LOOK // 2)
        values = location.temporal_control(mixed, mixed[::-1])
        self.assertEqual(values["across_key_distance"], 0)
        self.assertEqual(values["across_mismatch"], study.LOOK)

    def test_position_links_require_full_history_and_same_reference(self):
        base = self.rows[3::4]
        rows = read(location.RESULT)
        report = location.compare(base, rows)
        self.assertEqual(report["summary"]["xy"]["other_keys"], 863)
        self.assertEqual(report["summary"]["xy"]["temporal"]["within_mismatch"], 846)
        rows[0]["panel"]["responses"]["intact"][0][0]["motor"][0] += 1
        with self.assertRaisesRegex(ValueError, "unshifted"):
            location.compare(base, rows)
        rows[0]["history"] = rows[1]["history"]
        with self.assertRaisesRegex(ValueError, "history"):
            location.compare(base, rows)
