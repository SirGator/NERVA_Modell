"""Sensor-level intervention must preserve the assignment and all non-panel pixels."""
import unittest
from . import panel_cross as probe


class PanelTests(unittest.TestCase):
    def setUp(self):
        self.a = bytes(1280*800*3)
        b = bytearray(self.a)
        b[probe.PANEL-1] = 9
        b[probe.k.BAND.start] = 1
        b[probe.k.BAND.start+1] = 2
        b[probe.k.BAND.stop-1] = 5
        self.b = bytes(b)

    def test_only_the_top_panel_changes(self):
        result = probe.crossed(self.a,self.b)
        self.assertEqual(result[:probe.PANEL],self.b[:probe.PANEL])
        self.assertEqual(result[probe.PANEL:],self.a[probe.PANEL:])
        self.assertEqual(probe.crossed(result,self.a),self.a)
        self.assertEqual(probe.first_look(self.a,self.b),dict(panel=1,text=2))

    def test_third_difference_or_missing_contrast_rejected(self):
        for i in [probe.PANEL,probe.k.BAND.start-1,probe.k.BAND.stop,-1]:
            b = bytearray(self.b)
            b[i] = 8
            with self.assertRaises(ValueError):
                probe.first_look(self.a,bytes(b))
        with self.assertRaises(ValueError):
            probe.first_look(self.a,probe.crossed(self.a,self.b))
        with self.assertRaises(ValueError):
            probe.crossed(self.a,self.b[3:])
