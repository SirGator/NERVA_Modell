import unittest
from .panel_history import common, scrollbar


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

    def test_scrollbar_rejects_equal_count_outside(self):
        for sensor,top,bottom,left,right,n in ((True,266,717,1036,1043,3601),
                                              (False,263,720,1033,1046,6412)):
            blank = bytes(800*1280*3)
            frame = bytearray(blank)
            indices = [3*(1280*y+x) for y in range(top,bottom+1)
                       for x in range(left,right+1)]
            for i in indices[:n-1]+indices[-1:]:
                frame[i] = 1
            self.assertEqual(scrollbar(blank,frame,sensor),n)
            frame[indices[1]],frame[0] = 0,1
            with self.assertRaisesRegex(ValueError,"unexpected scrollbar"):
                scrollbar(blank,frame,sensor)
