"""The interval belongs to one learning process. It cannot reach a test or vary by reply."""
from pathlib import Path
import unittest
from unittest.mock import patch

from . import delay, lesson


class DelayTest(unittest.TestCase):
    def test_allowed_one_clock_per_process(self):
        for lead in delay.LEADS:
            with patch.object(lesson.subprocess,"Popen") as start:
                start.return_value.__enter__.return_value.wait.return_value = 0
                with lesson.process("echo",Path("x0"),"lesson",Path("P"),field=(16384,91),lead=lead):
                    pass
                self.assertEqual(list(map(str,start.call_args.args[0])),
                                 ["echo","--lesson","field-resume","x0","delay",str(lead),"P"])

    def test_no_blind_free_or_unregistered_clock(self):
        for mode,extra in (("blind",{}),("free",{}),("lesson",dict(lag=300)),
                           ("lesson",dict(lead=1201)),("lesson",dict(lead=1200.0)),
                           ("lesson",dict(field=None))):
            save = None if mode=="blind" else Path("end")
            args = dict(field=(16384,91),lead=1200)
            args.update(extra)
            with self.assertRaises(ValueError), lesson.process("echo",Path("x0"),mode,save,**args):
                self.fail("unexpected process")
