import unittest

from .lesson import process
from .spacing import ARMS, LAGS, demonstrations, practice, units


class SpacingTests(unittest.TestCase):
    def test_constant_pairings_with_both_starts(self):
        self.assertEqual(LAGS,(50,150,300,450,600))
        self.assertEqual(len(set(ARMS)),10)
        schedule = iter(units())
        for arm in ARMS:
            self.assertEqual(next(schedule),(arm,"training","lesson",12,"wrong",arm))
            self.assertEqual(next(schedule),(arm,"immediate","blind",12,arm,None))
            seen = []
            practice(arm,12,lambda j,c,d:seen.append((c,d)))
            pair = [("x","a"),("xx","d")]
            self.assertEqual(seen,(pair if arm.startswith("x") else pair[::-1])*6)
        self.assertEqual(list(schedule),[])
        with self.assertRaises(ValueError):
            demonstrations("x100")

    def test_no_spacing_in_free_or_blind_processes(self):
        for phase,save,lag in (("free","dest",150),("blind",None,300),("lesson","dest",900),
                               ("lesson","dest",50.0),("lesson","dest",True)):
            with self.assertRaises(ValueError), process("missing","source",phase,save,lag=lag):
                self.fail()
