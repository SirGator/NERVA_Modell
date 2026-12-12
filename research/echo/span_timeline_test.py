"""E14 timeline. Synchronize by exposure and reject any already-decided frame."""
import unittest

from . import span_timeline


class TimelineTests(unittest.TestCase):
    def setUp(self):
        self.row = dict(i=5,seen=101,decided=250)
        self.times = [100,200,300]
        self.frames = [dict(captured=t,seen=s,decided=d)
                       for t,s,d in ((100,4,4),(200,5,4),(300,5,5))]

    def test_select_first_available_sensor_frame(self):
        self.assertEqual(span_timeline.frame_index(self.frames,self.times,self.row),1)
        self.assertEqual(span_timeline.frame_index(self.frames,self.times,dict(self.row,seen=200)),1)

    def test_reject_stale_or_late_camera(self):
        for row in (dict(self.row,i=4),dict(self.row,seen=301),dict(self.row,decided=200)):
            with self.assertRaises(ValueError):
                span_timeline.frame_index(self.frames,self.times,row)
        self.frames[1]["decided"] = 5
        with self.assertRaises(ValueError):
            span_timeline.frame_index(self.frames,self.times,self.row)
