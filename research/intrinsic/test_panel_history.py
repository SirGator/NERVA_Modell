import unittest
from .panel_history import common


class PanelHistory(unittest.TestCase):
    def test_end_at_first_different_action(self):
        def row(i):
            return dict(task=30,cue=["w"],preview=1,visible=1,slot=i,external=[],
                        role="own" if i>=2 else "observe",sent=[],executed=[])
        a,b = [row(i) for i in range(6)],[row(i) for i in range(6)]
        self.assertEqual(common(a,b),6)
        b[4]["sent"] = ["w"]
        b[5]["executed"] = ["w"]
        self.assertEqual(common(a,b),5)
        b[4]["sent"] = []
        with self.assertRaisesRegex(ValueError,"mismatched history"):
            common(a,b)
        b[0]["task"] = 31
        with self.assertRaisesRegex(ValueError,"presentation mismatch"):
            common(a,b)
