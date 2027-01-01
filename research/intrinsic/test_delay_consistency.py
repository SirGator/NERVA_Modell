"""E-30: compare the six streaming bits with the inequalities on whole blocks."""
from fractions import Fraction as F
from itertools import permutations, product
import unittest

from . import decaying_trace as e28
from . import delay_consistency as model
from . import delay_tolerance as e29


def oracle(blocks):
    observed = [[(bits, y) for bits, y in block if y is not None] for block in blocks]
    if {y for block in observed for _, y in block} != {0, 1}:
        return None
    for k in range(3):
        losses = [sum(bits[k] != y for bits, y in block) for block in observed]
        for j in range(3):
            if j == k:
                continue
            margins = [sum(bits[k] != bits[j] for bits, _ in block) - 2 * loss
                       for block, loss in zip(observed, losses, strict=True)]
            if min(margins) < 0 or max(margins) <= 0:
                break
        else:
            return k + 1
    return None


class DelayConsistency(unittest.TestCase):
    def test_compressed_rule_against_explicit_directed_comparisons(self):
        samples = list(product(product((0, 1), repeat=3), (0, 1, None)))
        clock = model.ConsistentClock((F(0), F(0)))
        for a, b, c in product(samples, repeat=3):
            blocks = ((a, b), (c,))
            for block in blocks:
                for bits, target in block:
                    for spike in reversed(bits):
                        clock.tick(spike, None)
                    clock.tick(0, target)
                clock.end_block()
            report = clock.finish(3)
            self.assertEqual(report["proposal"], oracle(blocks), blocks)
            self.assertEqual((clock.possible, clock.separated, clock.classes), (7, 0, 0))

    def test_empty_and_uncertain_blocks_preserve_evidence_and_shift_history(self):
        predictor, trace = e28.calibrated(0, False)
        ticks = e29.panel(predictor, 0, False, 2, 1, (F(0),)).ticks
        clock = model.ConsistentClock(trace.bounds)
        for sample in ticks:
            clock.tick(*sample)
        clock.end_block()
        before = (clock.possible, clock.separated, clock.valid, clock.classes)
        for spike in (1, 0, 1):
            clock.tick(spike, None)
        clock.tick(0, sum(trace.bounds) / 2 + F(1, 2))
        clock.end_block()
        self.assertEqual(clock.bits, 0b010)
        self.assertEqual((clock.possible, clock.separated, clock.valid, clock.classes), before)
        self.assertEqual(clock.finish(68)["proposal"], 2)
        self.assertIsNone(clock.finish(0)["proposal"])
        self.assertEqual(clock.confirmations, 0)

    def test_one_block_matches_e29_and_more_blocks_can_veto(self):
        predictor, trace = e28.calibrated(0, False)
        source = e29.panel(predictor, 0, False, 3, 1, (F(0),))
        blocks = [source.damaged(f, 0) for f in (17, 0)]
        fine = model.measure(*model.clocks(trace.bounds), blocks, 128)
        coarse = model.measure(*model.clocks(trace.bounds), [blocks[0] + blocks[1]], 128)
        self.assertEqual(fine["pooled"], coarse["pooled"])
        self.assertEqual(coarse["proposal"], 3)
        self.assertIsNone(fine["proposal"])

    def test_same_aggregate_with_and_without_a_conflict(self):
        data = model.redistribution()
        self.assertTrue(data["identical_ticks"])
        self.assertEqual(data["switch"], data["burst"])
        for burst, spread in zip(data["burst"], data["spread"], strict=True):
            self.assertEqual(burst["pooled"], spread["pooled"])
            self.assertEqual(burst["pooled"]["losses"], [128, 160, 32])
            self.assertEqual([b["losses"][2] for b in spread["blocks"]], [7, 7, 6, 6, 6])
            self.assertIsNone(burst["proposal"])
        self.assertEqual(data["burst"][-1]["pooled"]["stored_delay"], 3)
        self.assertIsNone(data["burst"][-1]["stored_delay"])
        self.assertEqual(data["spread"][-1]["stored_delay"], 3)

    def test_all_targeted_two_block_allocations(self):
        rows = model.allocations()
        self.assertEqual({(r["delay"], r["rival"]) for r in rows}, set(permutations((1, 2, 3), 2)))
        for row in rows:
            self.assertEqual(row["pooled_by_local"], [[288, 240, 0], [0, 33, 0], [0, 240, 288]])

    def test_recovery_requires_three_fresh_confirmations(self):
        rows = model.recovery()
        self.assertEqual([r["proposal"] for r in rows], [1, 1, 1, 3, 3, None, 3, 3, 3])
        self.assertEqual([r["stored_delay"] for r in rows], [None, None, 1, 1, 1, 1, 1, 1, 3])
        self.assertEqual(rows[5]["pooled"]["stored_delay"], 3)

    def test_replay_preserves_e29_comparison_and_exposes_failed_switch(self):
        for swapped in (False, True):
            phases = model.transition(swapped)
            self.assertEqual([p["test"]["masks"] for p in phases], [768, 192, 768])
            for phase, control in zip(phases, e29.transition(swapped), strict=True):
                self.assertEqual(phase["pooled_test"], control["test"])
                for i, series in enumerate(phase["series"]):
                    for row, original in zip(series, control["series"][i], strict=True):
                        self.assertEqual(row["pooled"], {k: v for k, v in original.items()
                                                         if k != "strict"})
                    self.assertEqual(series[-1]["stored_delay"], (2, 3)[i])
            for series in phases[1]["series"]:
                self.assertTrue(all(r["proposal"] is None for r in series))

    def test_every_split_of_failed_switch_budget(self):
        rows = model.split_budget()
        self.assertEqual(len(rows), 6)
        for row in rows:
            self.assertEqual(row["tested"], 344)
            self.assertEqual(row["pooled_correct"], 344)
            self.assertEqual(len(row["accepted_first_block"]), 16)
            for f, m in row["accepted_first_block"]:
                self.assertEqual(sorted([2 * f + m, 2 * (24 - f) + 15 - m]), [31, 32])

    def test_partition_changes_only_boundaries(self):
        ticks = list(range(5 * 64 + 4))
        for phase in (0, 32):
            blocks = model.partition(ticks, phase)
            self.assertEqual([x for block in blocks for x in block], ticks)
            lengths = [len(block) for block in blocks]
            lengths[0] -= 4
            self.assertEqual(lengths, [32] + [64] * 4 + [32] if phase else [64] * 5)

    def test_shifted_switch_can_escape_a_single_partition(self):
        rows = model.shifts()
        self.assertEqual(len(rows), 6)
        self.assertEqual(sum(len(row["missed"]) for row in rows), 6)
        self.assertEqual(sum(len(row["missed_shifted"]) for row in rows), 10)
        self.assertTrue(all(not row["missed_both"] for row in rows))

    def test_two_ambiguous_blocks_certify_a_delay_that_never_occurred(self):
        predictor, trace = e28.calibrated(0, False)
        a, b = model.alias_blocks(predictor, F(0), (3, 2))
        for block in (a, b):
            row = model.measure(*model.clocks(trace.bounds), [block], 64)
            self.assertIsNone(row["proposal"])
            self.assertIsNone(row["pooled"]["proposal"])
        data = model.alias()
        self.assertTrue(data["identical_ticks"])
        self.assertEqual(data["fixed"], data["changed"])
        row = data["changed"][-1]
        self.assertEqual([b["losses"] for b in row["blocks"]], [[0, 64, 0], [0, 0, 32]])
        self.assertEqual((row["valid"], row["missing"], row["stored_delay"]), (96, 32, 1))
        self.assertIsNone(data["one_error"][-1]["stored_delay"])
        self.assertEqual(data["one_error"][-1]["pooled"]["stored_delay"], 1)


if __name__ == "__main__":
    unittest.main()
