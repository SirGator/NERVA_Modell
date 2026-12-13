"""Constrain the H233 source substitution to the contact itself."""
import unittest
from . import contact_library as lib


class ContactAdapterTest(unittest.TestCase):
    def test_library_replaces_pair_counter_only(self):
        field = lib.lib.FIELD
        before = {field:"unrelated\n"+lib.build.TEMPORAL, "successor.rs":"motor"}
        after = lib.substitute(before)
        self.assertIn("weights: [[u8;",before[field])
        self.assertIn("nerva::learning::SuccessorContact",after[field])
        self.assertIn("n.update(self.previous[i], event)",after[field])
        self.assertNotIn("*n += 1",after[field])
        self.assertEqual(after["successor.rs"],before["successor.rs"])
        self.assertTrue(after[field].startswith("unrelated\n"))
        for part in ("let held =","let quiet =","self.sustained =","if learn { self.previous"):
            self.assertEqual([r for r in before[field].splitlines() if part in r],
                             [r for r in after[field].splitlines() if part in r])

    def test_ambiguous_or_mismatched_unit_is_rejected(self):
        for content in ("", lib.build.TEMPORAL*2, lib.build.TEMPORAL.replace("*n < 2", "*n < 3")):
            with self.assertRaises(ValueError):
                lib.substitute({lib.lib.FIELD:content})
