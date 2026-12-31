"""Checks on archived paired decisions. No native observer or guest required."""

from unittest import TestCase

import numpy as np

from . import intrinsic_retention as r


class RetentionTests(TestCase):
    def test_equal_totals_can_hide_orientation_turnover(self):
        x = [[1, 0], [1, 1], [0, 1]]
        y = [[0, 1], [0, 0], [1, 0]]
        row = r.changes(x, y)
        self.assertEqual((row["kept"], row["lost"], row["added"], row["neither"]), (0, 3, 3, 0))
        self.assertEqual(row["change"], {"delta": 0, "better": 1, "worse": 1, "swap_tail": 1.0})
        with self.assertRaisesRegex(ValueError, "unmatched"):
            r.changes(x, y[:-1])
        with self.assertRaisesRegex(ValueError, "nonbinary"):
            r.changes([[2, 1]], [[0, 0]])

    def test_two_orientations_give_only_one_unit(self):
        row = r.changes([[1, 0]] * 3, [[0, 1]] * 3)
        self.assertEqual(row["lost"], 6)
        self.assertEqual(row["change"]["swap_tail"], 0.25)

    def test_relearned_decoder_does_not_change_frozen_readout(self):
        x = np.asarray([[[1, 0], [0, 1]]] * 4)
        y = x[:, ::-1]
        votes = r.decode((x, x), (y, y))
        control = r.decode((x, x), (x, x))
        row = r.compare(votes, control)
        self.assertEqual(row["early"]["correct"], 8)
        self.assertEqual(row["fixed"]["vs_C"]["delta"], -8)
        self.assertEqual(row["late"]["vs_C"]["delta"], 0)
        self.assertEqual(row["recovered"], 8)
        self.assertEqual(r.compare(votes, votes)["fixed"]["vs_C"]["delta"], 0)

    def test_refitting_may_add_an_initially_wrong_case(self):
        v = {"early": [[1, 1]], "fixed": [[0, 1]], "late": [[1, 0]]}
        row = r.compare(v, v)
        self.assertEqual(row["refit"]["added"], 2)
        self.assertEqual(row["recovered"], 1)

    def test_pooled_swaps_do_not_treat_copies_as_independent(self):
        x = {"early": [[1, 0]] * 3, "fixed": [[0, 1]] * 3, "late": [[1, 0]] * 3}
        result = r.pooled({"A": x, "C": x}, ("A", "C"))
        self.assertEqual(result["fixed"]["delta"], -12)
        self.assertEqual(result["fixed"]["swap_tail"], 0.25)
        self.assertEqual(result["late"]["swap_tail"], 1)

    def test_hour_agrees_with_early_reference_and_published_hourly_scores(self):
        early = r.read(r.RESULTS)
        hour = r.read(r.RESULTS.with_name("intrinsic-retention-60.json.gz"))
        r.summarize(hour, r.HOUR)
        for arm, row in early["votes"].items():
            self.assertEqual(row["early"], hour["votes"][arm]["early"])
        with self.assertRaisesRegex(ValueError, "unmatched observations"):
            r.summarize(hour, r.LATE)

    def test_archive(self):
        data = r.read(r.RESULTS)
        rows = r.summarize(data)
        for row in rows.values():
            for kind in ("fixed", "late"):
                x = row[kind]
                self.assertEqual(x["kept"] + x["lost"], row["early"]["correct"])
                self.assertEqual(x["kept"] + x["added"], x["correct"])
                self.assertEqual(x["lost"] + x["neither"] + x["correct"], 48)
        self.assertEqual(rows["C"]["fixed"]["lost"], 9)
        self.assertEqual(rows["G"]["fixed"]["scores"]["counts"], [2, 1, 21, 0])
        self.assertEqual(rows["intact"]["refit"]["change"]["swap_tail"], 0.00390625)
        self.assertEqual(r.pooled(data["votes"])["late"]["delta"], -20)
        data["votes"]["C"]["early"][0][0] ^= 1
        with self.assertRaisesRegex(ValueError, "original readout"):
            r.summarize(data)
        with self.assertRaisesRegex(ValueError, "missing age|unmatched observations"):
            r.summarize(data, r.HOUR)
