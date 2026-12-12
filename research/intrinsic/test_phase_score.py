"""Synthetic H131 scoring checks. No recordings or replay services are required."""
from unittest import TestCase

from .phase_score import compare, trials


def trial(task, *keys):
    taps = [key for key in keys if key is not None]
    target = ["l", "s", "ret"] if task % 2 == 0 else ["p", "w", "d", "ret"]
    first = taps[:1] == target[:1]
    return dict(task=task, trial=task+20, episode=(8, 9, 12, 13).index(task), target=target,
                slots=list(keys)+[None]*(16-len(keys)), taps=taps, first=first, prefix=int(first),
                primary=False, submissions=[], candidate_lines=[])


def group():
    rows = [trial(8), trial(9), trial(12, None, "l"), trial(13, "p")]
    pairs = [dict(tasks=[8, 9], first_choice=None, sensor_inside_word=[30]*17, sensor_outside_word=[0]*17),
             dict(tasks=[12, 13], first_choice=0, sensor_inside_word=[21, 20], sensor_outside_word=[0, 0])]
    return dict(trials=rows, pairs=pairs)


class PhaseScoreTest(TestCase):
    def test_silence_and_first_free_window(self):
        result = compare(group())
        self.assertIsNone(result["Show"]["first"])
        self.assertEqual(result["Show"]["first_ports"], [None, None])
        self.assertEqual(result["Report"]["first"], 0)
        self.assertEqual(result["Report"]["first_ports"], ["l", "p"])
        self.assertEqual(result["Report"]["in_pixels"], [20, 21])
        self.assertTrue(result["Report"]["only_word"])
        self.assertEqual(result["first_ports"], [[None, "l"], [None, "p"], ["l", "l"], ["p", "p"]])

    def test_drift_at_last_shared_image(self):
        data = group()
        data["trials"][1] = trial(9, *([None]*15), "backspace")
        data["pairs"][0]["first_choice"] = 15
        data["pairs"][0]["sensor_outside_word"][-1] = 1
        data["pairs"][1]["sensor_inside_word"][0] = 0
        result = compare(data)
        self.assertEqual(result["Show"]["first"], 15)
        self.assertEqual(result["Show"]["out_pixels"], [0, 1])
        self.assertFalse(result["Show"]["only_word"])
        self.assertFalse(result["Report"]["only_word"])

    def test_invalid_pair_metadata(self):
        for field, value in (("tasks", [13, 12]), ("first_choice", 1),
                             ("sensor_inside_word", [20]), ("sensor_outside_word", [0]*3)):
            with self.subTest(field=field), self.assertRaises(ValueError):
                data = group()
                data["pairs"][1][field] = value
                compare(data)

    def test_missing_pair(self):
        data = group()
        data["pairs"].pop()
        with self.assertRaisesRegex(ValueError, "missing pair"):
            compare(data)

    def test_reordered_keys_and_corrected_candidate(self):
        wrong = trial(8, "s", "l", "ret")
        wrong["submissions"] = [dict(i=10, typed_line="sl")]
        corrected = trial(12, "x", "backspace", "l", "s", "ret")
        corrected["submissions"] = [dict(i=40, typed_line="ls")]
        corrected["candidate_lines"] = [40]
        result = trials([wrong, corrected])
        self.assertEqual(result["target_present"], [28, 32])
        self.assertEqual(result["candidate"], [40])
        self.assertEqual(result["strict"], 0)
