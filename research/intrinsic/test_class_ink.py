"""Synthetic GTK patches and tiny journal fixtures, no guest or model."""
from copy import deepcopy
import unittest

import numpy as np

from . import class_ink as ink


def classroom():
    rgb = np.full((800, 1280, 3), 255, dtype=np.uint8)
    for y, paper, label in ((230, (230, 245, 244), (0, 111, 120)),
                            (320, ink.PAPER, (98, 66, 141)), (450, ink.PAPER, (98, 66, 141))):
        rgb[y:y+70, 43:852] = paper
        rgb[y+8:y+14, 54:80] = label
        rgb[y+8:y+12, 179:204] = (16, 43, 60)
        rgb[y+16, 835] = (204, 211, 240)
        rgb[y+16, 836] = (16, 43, 60)
    return rgb


def fixtures():
    sequence = "dd-ddadadaa--dad"
    rows, masks = [], []
    for i, decision in enumerate(sequence):
        bins = [dict(visual=4, core=[10]*8, signature=["aa"]*8, motor=[0, 0],
                     motor_arrivals=[5, 6], us=80) for _ in range(4)]
        sent = [decision] if decision != "-" else []
        if sent:
            bins[-1]["motor"][int(decision == "d")] = 1
        start = 480000 + i*40000
        rows.append(dict(sent=sent, net=dict(start=start+1, end=start+40000, keys=sent, bins=bins)))
        masks.append(dict(window=i+1, pixels=3 if i >= 5 else 0, sensor_pixels=2 if i >= 5 else 0))
    return rows, deepcopy([r["net"] for r in rows]), masks


class PartnerInk(unittest.TestCase):
    def test_only_confirmed_text(self):
        image = classroom()
        original = image.copy()
        changed, bands = ink.erase(image)
        self.assertEqual(bands, [[320, 390], [450, 520]])
        expected = original.copy()
        expected[320:390, 178:836] = ink.PAPER
        expected[450:520, 178:836] = ink.PAPER
        np.testing.assert_array_equal(changed, expected)
        np.testing.assert_array_equal(image, original)
        self.assertEqual(np.any(image != changed, axis=2).sum(), 202)

    def test_no_reply_and_uncertain(self):
        image = classroom()
        image[300:] = 255
        changed, bands = ink.erase(image)
        self.assertEqual(bands, [])
        np.testing.assert_array_equal(changed, image)
        image = classroom()
        image[320:390, 52:160] = ink.PAPER
        with self.assertRaises(ValueError):
            ink.erase(image)

    def test_first_difference_and_ten_slot_question(self):
        rows, nets, masks = fixtures()
        nets[0]["bins"][1]["us"] += 5
        nets[5]["bins"][2]["core"][1] += 2
        nets[10]["bins"][3]["motor"] = [0, 0]
        nets[10]["keys"] = []
        report = ink.compare(rows, nets, masks)
        self.assertEqual(report["first"]["core"]["tick"], 71)
        self.assertEqual(report["first"]["motor"]["window"], 11)
        self.assertEqual(report["first_choice"], 11)
        self.assertTrue(report["first_ten"]["control_groups"])
        self.assertEqual(report["first_ten"]["control_extra"], "a")
        self.assertTrue(report["first_ten"]["all_choices_preserved"])
        self.assertEqual(report["changed_sensor_pixels"], 22)
        nets[6]["keys"] = ["a"]
        nets[6]["bins"][3]["motor"] = [1, 0]
        report = ink.compare(rows, nets, masks)
        self.assertEqual(report["comparable_through_window"], 7)
        self.assertFalse(report["first_ten"]["control_groups"])

    def test_rejects_divergence_before_changed_input(self):
        rows, nets, masks = fixtures()
        nets[4]["bins"][1]["core"][0] += 1
        with self.assertRaises(ValueError):
            ink.compare(rows, nets, masks)
