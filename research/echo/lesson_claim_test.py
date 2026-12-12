import unittest
from .lesson_claim import compare, displays


class ContrastTests(unittest.TestCase):
    def test_following_both_claims_requires_two_active_replies_in_the_right_order(self):
        a = dict(sent="a",d_minus_a=-1)
        d = dict(sent="d",d_minus_a=2)
        self.assertEqual(compare(a,d),dict(follows=True,opposite=False,changed=True,shift=3))
        self.assertTrue(compare(d,a)["opposite"])
        self.assertFalse(compare(dict(a,sent=None),d)["follows"])
        self.assertFalse(compare(d,d)["changed"])

    def test_require_the_four_original_frames(self):
        rows = [dict(feedback=dict(text=f"yes {count} {key}"),after=count+key)
                for count in ("one mark matches","two marks match") for key in "ad"]
        self.assertEqual(displays(rows)["x"]["a"],rows[0]["after"])
        with self.assertRaises(ValueError):
            displays(rows[:-1])
        with self.assertRaises(ValueError):
            displays([*rows,dict(rows[0],after="different")])
        with self.assertRaises(ValueError):
            displays([dict(r,after="ambiguous") for r in rows])
