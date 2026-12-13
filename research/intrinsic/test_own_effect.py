import unittest
from unittest.mock import patch

import numpy as np

from . import own_effect as e


class OwnEffectTest(unittest.TestCase):
    def test_selective_subtraction_and_threshold(self):
        contacts = np.array([[True]*8+[False]*8, [False]*8+[True]*8])
        first, other = list(range(8)), list(range(8, 16))
        external = e.local(contacts, first, None)
        suppressed = e.local(contacts, first, 0)
        self.assertEqual(external["drive"][0], 8)
        self.assertEqual(external["fired"], [0])
        self.assertEqual(suppressed["drive"][0], -120)
        self.assertEqual(suppressed["drive"][1], external["drive"][1])
        self.assertEqual(suppressed["fired"], [])
        self.assertEqual(e.local(contacts, first, 0, remove=True), external)
        self.assertEqual(e.local(contacts, other, 0)["fired"], [1])
        self.assertEqual(e.local(contacts, [], 0)["fired"], [])
        with self.assertRaises(ValueError):
            e.local(contacts, first, None, remove=True)

    def test_copy_is_not_an_unconditional_veto(self):
        contacts = np.ones((1, 136), dtype=bool)
        result = e.local(contacts, list(range(136)), 0)
        self.assertEqual(result, dict(drive=[8], fired=[0]))

    @staticmethod
    def rows():
        return [dict(image="a", sensor="x", after="b", external=["p"], sent=[]),
                dict(image="b", sensor="y", after="a", external=["backspace"], sent=[], executed=[]),
                dict(image="a", sensor="x", after="b", external=[], sent=["p"]),
                dict(image="b", sensor="y", after="b", external=[], executed=["p"])]

    def test_both_images_and_both_sensor_frames_must_match(self):
        self.assertTrue(e.paired(self.rows()))
        for i in (2, 3):
            for key in ("image", "sensor"):
                rows = self.rows()
                rows[i][key] = "changed"
                if key == "image":
                    rows[i-1]["after"] = "changed"
                with self.assertRaises(ValueError):
                    e.paired(rows)
        rows = self.rows()
        rows[2].update(sent=[], after="a")
        rows[3].update(image="a", sensor="x", executed=[])
        self.assertFalse(e.paired(rows))

    def test_motor_copy_reset_and_arrivals_are_preserved(self):
        row = dict(executed=["a"], net=dict(local=dict(fired=[]), dendritic=dict(current=[10, 11]),
                   bins=[dict(copy=[True, False], motor_arrivals=[1, 2],
                              current=[0, 0], relay=[0, 1], motor=[0, 0])]))
        tick = dict(current=[3, 0], relay=[0, 1], motor=[1, 0])
        with patch.object(e.motor, "step", return_value=(None, [tick], dict(key="a"))) as step:
            result = e.motor_probe(None, None, row, 0, [0])
            self.assertEqual(result["key"], "a")
            data, currents = step.call_args.args[2:4]
            self.assertEqual(currents, [10, 11])
            self.assertEqual(data["executed"], ["a"])
            self.assertEqual(data["net"]["local"]["fired"], [0])
            self.assertEqual(row["net"]["local"]["fired"], [])
            self.assertEqual(data["net"]["bins"], [dict(copy=[True, False], motor_arrivals=[1, 2])])
            tick["relay"][0] = 9
            with self.assertRaisesRegex(ValueError, "reset"):
                e.motor_probe(None, None, row, 0, [0])
            tick["motor"][1] = 1
            with self.assertRaisesRegex(ValueError, "unrelated"):
                e.motor_probe(None, None, row, 0, [0])


if __name__ == "__main__":
    unittest.main()
