"""The published control and transfer checks need no guest or native binary."""

from unittest import TestCase
from unittest.mock import patch

import numpy as np

from . import intrinsic_release as r


class ReleaseTests(TestCase):
    def test_guest_and_original_share_the_same_calibration_slots(self):
        slots = [[[0, 1]]] * r.SIZE + [[[2, 3], [4, 5]]] * r.SIZE
        panel = {"images": [[i, 1 if i % 2 == 0 else -1] for i in range(2 * r.SIZE)]}
        original = r.paired(slots, panel, False)
        guest = r.paired(slots, panel, True)
        self.assertEqual(original[: r.SIZE], guest[: r.SIZE])
        self.assertEqual(original[-2:], [[2, 3], [3, 2]])
        self.assertEqual(guest[-2:], [[4, 5], [5, 4]])
        with self.assertRaisesRegex(ValueError, "split"):
            r.paired(slots[:-1], panel, True)

    def test_decoders_only_use_the_calibration_half(self):
        x = np.array([[[1, 0], [0, 1]]] * (2 * r.SIZE))
        y = x[:, ::-1]
        z = np.concatenate((x[: r.SIZE], y[: r.SIZE]))
        votes = r.decode(y, x, z)
        self.assertEqual(votes["fixed"], [[0, 1]] * r.SIZE)
        self.assertEqual(votes["refit"], [[1, 0]] * r.SIZE)
        self.assertEqual(votes["shared"], [[0, 0]] * r.SIZE)

    def test_intercept_only_rescue_does_not_need_new_labels(self):
        x = np.asarray([[[3], [1]]] * (2 * r.SIZE))
        y = x + 10
        y[: r.SIZE] = y[: r.SIZE, ::-1].copy()
        votes = r.decode(y, x, x[: r.SIZE])
        self.assertEqual(votes["fixed"], [[1, 1]] * r.SIZE)
        self.assertEqual(votes["refit"], [[0, 1]] * r.SIZE)
        self.assertEqual(votes["recentered"], [[1, 0]] * r.SIZE)

    def test_factorial_effects_share_one_sign_per_image(self):
        def row(on, off):
            return {
                k: {"votes": {"refit": [on if k.endswith("on") else off] * 3}} for k in r.CONDITIONS
            }

        rows = {h: row([1, 0], [0, 1]) for h in r.HISTORIES}
        effect = r.contrasts(rows)["factorial"]
        self.assertEqual(effect["off_sum"]["delta"], -12)
        self.assertEqual(effect["off_sum"]["swap_tail"], 0.25)
        self.assertEqual(effect["history_sum"]["delta"], 0)
        self.assertEqual(effect["interaction"]["delta"], 0)
        rows["Cplain"] = row([0, 1], [1, 0])
        effect = r.contrasts(rows)["warm_factorial"]
        self.assertEqual(effect["interaction"]["delta"], 12)
        self.assertEqual(effect["off_sum"]["delta"], 0)

    def test_all_archived_native_votes_and_neutral_switches(self):
        data = r.read(r.RESULT)
        r.verify(data)
        original = data["ages"][1]["original"]
        control = original["arms"]["C"]
        self.assertEqual(r.info.stats(control["native"]["votes"]["refit"])["correct"], 31)
        self.assertEqual(r.contrasts(original["arms"])["native"]["delta"], 6)
        with (
            patch.dict(control["on"], gain=1.0),
            self.assertRaisesRegex(ValueError, "initialization"),
        ):
            r.verify(data)
        with patch.dict(control["warm_on"], drive=1.0), self.assertRaisesRegex(ValueError, "drive"):
            r.verify(data)

    def test_no_hidden_calibration_or_history_changes(self):
        data = r.read(r.RESULT)
        row = data["ages"][0]["guest"]["arms"]["C"]["on"]
        with (
            patch.dict(row, calibration="f" * 64),
            self.assertRaisesRegex(ValueError, "calibration"),
        ):
            r.verify(data)
        with patch.dict(data["source"], models=[]), self.assertRaisesRegex(ValueError, "identity"):
            r.verify(data)

    def test_one_hour_offset_control_and_in_flight_events(self):
        age = r.read(r.RESULT)["ages"][1]
        for panel, fixed in (("original", 26), ("guest", 28)):
            data = age[panel]
            self.assertEqual(data["pending"], 1544)
            self.assertEqual(data["pending_changed"], data["pending"])
            self.assertEqual(data["reset_changes"], 0)
            self.assertEqual(data["changed"], data["arrivals"])
            row = data["arms"]["Cplain"]["warm_on"]
            self.assertEqual(row["fixed_rank"], {"correct": 21, "ties": 0})
            self.assertEqual(
                [
                    r.info.stats(row["votes"][k])["correct"]
                    for k in ("fixed", "recentered", "refit")
                ],
                [fixed, 34, 37],
            )
