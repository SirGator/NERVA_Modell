"""H176. A matching sentence alone must not validate the desktop."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from . import panel_audit as audit


class ScreenHistory(unittest.TestCase):
    def check(self,change=None):
        pitch = 1280*3
        top = 27*pitch
        band = audit.k.BAND
        panels = {p:bytes([i])*top for i,p in enumerate("ABC",1)}
        bands = [None]*62
        raw,study,rows = {},dict(images={}),[]
        for n in audit.lab.desk.INDICES:
            bands[n] = bytes([n%4+(4 if n >= 50 else 0)])*(band.stop-band.start)
        for t in (50,54,58):
            prefix = panels[audit.lab.desk.layout(t)]
            rgb = prefix+bytes(band.start-top)+bands[t]+bytes(800*pitch-band.stop)
            key = str(t)
            raw[key] = rgb
            raw[key+"s"] = rgb.translate(audit.k.ATTENUATE)
            raw[key+"a"] = rgb[:-1]+b"x"
            study["images"][key] = key
            rows.append(dict(image=key,sensor=key+"s",after=key+"a",slot=0,
                             task=t,cue=["p"],external=["p"],sent=[]))
        if change == "menu":
            raw["54a"] = raw["50a"]
        if change == "task":
            raw["54a"] = raw["54a"][:band.start]+bands[55]+raw["54a"][band.stop:]
        if change == "outside":
            raw["58a"] = raw["58a"][:-1]+b"y"
        if change == "sensor":
            raw["50s"] = raw["50"]
        if change == "start":
            study["images"]["50"] = "54"
        with TemporaryDirectory() as td:
            folder = Path(td)
            (folder/"frames").mkdir()
            for key in raw:
                (folder/"frames"/(key+".png")).touch()
            if change == "extra":
                (folder/"frames"/"ignored.png").touch()
            with patch.object(audit.lab,"PANELS",{p:sha256(x).hexdigest() for p,x in panels.items()}), \
                 patch.object(audit.k,"pixels",side_effect=lambda folder,key:raw[key]):
                return audit.screens(folder,rows,bands,study)

    def test_equal_text_and_different_menus(self):
        frames,background = self.check()
        self.assertEqual(frames["matching_task_band"],3)
        self.assertEqual(frames["changed_after"],3)
        self.assertEqual(background["groups"],2)

    def test_last_screen_matters(self):
        for fault in ("menu","task","outside","sensor","start","extra"):
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                self.check(fault)

    def test_quartet_orders(self):
        for base in (50,54,58):
            records = [dict(arm="AA",cue="p",task=base+i,once=i%2==0,silent=i%2==1,trial=i)
                       for i in (0,1,3,2)]
            self.assertEqual(audit.quartet(base,records)["hits"],4)
            records[0]["task"] += 4
            with self.assertRaises(ValueError):
                audit.quartet(base,records)


if __name__ == "__main__":
    unittest.main()
