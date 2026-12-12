"""Small synthetic response checks independent of a guest."""
import unittest
from . import threshold_view as view


class ReadoutTests(unittest.TestCase):
    def setUp(self):
        self.items = {s: "a" if len(s.strip()) == 1 else "d" for s in view.CUES}

    def test_padding_and_silence(self):
        self.assertEqual(len(self.items), 28)
        self.items[" k"] = None
        self.items["kb"] = "a"
        code = view.encode(dict(replies=self.items, new=26))
        self.assertEqual(code[view.CUES.index(" k")], "-")
        self.assertEqual(code[view.CUES.index("k ")], "a")
        self.assertEqual(code[view.CUES.index("kb")], "a")
        self.assertEqual(code[view.CUES.index("kk")], "d")

    def test_missing_and_inconsistent_rows(self):
        with self.assertRaisesRegex(ValueError, "aggregate"):
            view.encode(dict(replies=self.items, new=27))
        self.items["ee"] = ""
        with self.assertRaisesRegex(ValueError, "physical"):
            view.encode(dict(replies=self.items, new=27))
        del self.items["ee"]
        with self.assertRaises(KeyError):
            view.encode(dict(replies=self.items, new=27))

    def test_size_and_all_followups_required(self):
        data = dict(hidden=256, wiring=93, branches={})
        for arm in ("x5", "x12", "y5", "y12"):
            data["branches"][arm] = dict(tests={str(n): dict(replies=self.items, new=28)
                                                for n in (0, 32, 128, 512)})
        self.assertEqual(view.readout(data, 256, 93)["x5"]["512"], "a"*12+"d"*16)
        with self.assertRaisesRegex(ValueError, "network"):
            view.readout(data, 256, 92)
        del data["branches"]["y12"]["tests"]["128"]
        with self.assertRaises(KeyError):
            view.readout(data, 256, 93)
