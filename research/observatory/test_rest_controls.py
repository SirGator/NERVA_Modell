"""Regression tests for the two different offline action-copy policies."""
from contextlib import contextmanager
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from . import journal, rest_fixed, rest_still, rest_test
from .test_rest_test import sessions


class Controls(unittest.TestCase):
    def test_still_uses_only_first_image_and_copies_its_own_actions(self):
        queries = []
        first = dict(image="first", executed=["d"], keys=["a"], motor=[1, 0], start=1, end=50_000)

        @contextmanager
        def observer(*args, **kwargs):
            def query(req):
                queries.append(req)
                if len(queries) == 1:
                    return first
                return dict(keys=[], motor=[0, 0])
            yield {}, query, None

        meta = dict(config={}, native=dict(last_sent=["d"]))
        with patch.object(journal, "native_input"), patch.object(journal, "process", observer), \
                patch.object(journal, "restore_frame") as restore, \
                patch.object(journal, "entries", side_effect=lambda _: iter([first, {}])):
            result = rest_still.simulate(meta, None, Path("trial"))
            self.assertEqual(result["trace"], "a"+"-"*23)
            self.assertEqual([q["feedback"] for q in queries], [["d"], ["a"]]+[[]]*22)
            self.assertEqual(len(set(q["frame"] for q in queries)), 1)
            restore.assert_called_once()
            meta["native"]["last_sent"] = []
            with self.assertRaisesRegex(ValueError, "first motor copy"):
                rest_still.simulate(meta, None, Path("trial"))

    def test_changed_pixel_outside_target_rejected_before_launch(self):
        with tempfile.TemporaryDirectory() as work, patch.object(journal, "process") as spawn:
            pair = sessions(
                Path(work), "restZ71", "Z")
            with self.assertRaisesRegex(ValueError, "character cell"):
                rest_still.compare(pair)
            spawn.assert_not_called()

    def test_fixed_requires_complete_calibration(self):
        with patch.object(rest_test, "calibration", return_value={"checked_runs": 0}), \
                patch.object(journal, "validated", return_value={}), \
                patch.object(journal, "process") as spawn:
            with self.assertRaisesRegex(ValueError, "calibration archive"):
                rest_fixed.compare(None, None)
            spawn.assert_not_called()
