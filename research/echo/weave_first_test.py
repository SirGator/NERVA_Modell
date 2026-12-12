"""E12. A single unassisted exposure is compared with both V64 and one free window."""
import unittest

from . import weave_first as first
from .weave_compare_test import scored


def case():
    items = [dict(cue=cue,sent="a",tests=scored({"c c":"a"})) for cue in first.STARTS]
    return dict(observations=items,baseline=scored({}))


class WeaveFirst(unittest.TestCase):
    def test_strictly_unassisted(self):
        row = dict(cue="g ",sent="d",example=None,net={})
        first.match(row,"g ",{"g ":row})
        for altered in (dict(row,cue=" g"),dict(row,example="a"),dict(row,feedback="p"),dict(row,sent="a")):
            with self.assertRaises(ValueError):
                first.match(altered,"g ",{"g ":row})
        with self.assertRaises(ValueError):
            first.match(row,None,{})

    def test_free_and_initial_are_different_controls(self):
        sample = case()
        sample["observations"][1].update(sent="d",tests=scored({"c f":"a"}))
        report = first.summary([sample,case()])
        self.assertEqual((report[1]["a"],report[1]["d"]),(1,1))
        self.assertEqual(report[1]["tests"]["new"],54)
        self.assertEqual(report[0]["different"]["free"]["new"],0)
        self.assertEqual(report[1]["different"]["free"]["new"],2)
        self.assertEqual(report[1]["different"]["baseline"]["new"],2)
        self.assertEqual(report[1]["different"]["free"]["fresh"],0)
        self.assertEqual(report[2]["different"]["baseline"]["new"],2)
        self.assertEqual(report[2]["different"]["free"]["new"],0)

    def test_exact_task_grid_including_whitespace(self):
        sample = case()
        self.assertEqual((first.STARTS[0],first.STARTS[1],first.STARTS[-1]),(None,"g ","ll"))
        self.assertEqual(len(set(first.STARTS)),9)
        sample["observations"][1]["cue"] = " g"
        with self.assertRaises(ValueError):
            first.summary([sample])
        with self.assertRaises(ValueError):
            first.summary([])
