"""Small synthetic TYPE scores. No desktop or neural worker."""
import unittest
from unittest.mock import patch
from pathlib import Path

from . import type_study as study


def group():
    tests = {w: dict(first_image=w, first_correct=w == "d9", exact_visible=False, sent="da",
                     extra=1, input_matches=24, no_pulses=22, frames=535, repeated=0,
                     spikes=23, movement=1.5, formed=0, removed=0) for w in study.WORDS}
    return dict(motor=dict(first_press_difference=None, first_action=None),
                tests=tests, pair_success=False, all_glyph_only=True)


class StudyTests(unittest.TestCase):
    def test_timing_and_uncertain_lines_do_not_pass(self):
        pairs = {k: group() for k in study.ARMS}
        pairs["F"]["motor"]["first_action"] = 3
        pairs["F"]["pair_success"] = None
        pairs["Z"]["motor"].update(first_action=17, first_press_difference=15)
        result = study.summarize(pairs)
        self.assertEqual(result["changed_sequence"], ["Z"])
        self.assertEqual(result["timing_only"], ["F"])
        self.assertEqual(result["inconclusive"], ["F"])
        self.assertEqual(result["successful"], [])
        self.assertEqual((result["sent"], result["extra"], result["first_correct"]), (12, 6, 3))
        self.assertEqual((result["no_pulses"], result["movement"]), (132, 9.0))

    def test_contaminated_prefix_and_mismatched_start_stay_visible(self):
        pairs = {k: group() for k in study.ARMS}
        pairs["K"]["tests"]["d9"]["first_image"] = "clock changed"
        pairs["Z"]["all_glyph_only"] = False
        result = study.summarize(pairs)
        self.assertEqual(result["same_start"], {"a9": True, "d9": False})
        self.assertFalse(result["glyph_only"])
        self.assertEqual(result["input_matches"], 144)
        del pairs["Z"]
        with self.assertRaises(ValueError):
            study.summarize(pairs)

    def test_native_report_must_cover_the_expected_run(self):
        meta = dict(journal_sha256="input", binary="live", native=dict(sha256="end", last_sent=[]))
        report = dict(source="input", binary="live", original_binary="live", split=7,
                      offset=96, count=24, live_state_checked=True, last_sent=[], final="end")
        study.check_restart(report, meta)
        for k, v in dict(source="other", binary="other", split=1, offset=0, count=23,
                         live_state_checked=False, last_sent=["a"], final="different").items():
            with self.subTest(field=k), self.assertRaises(ValueError):
                study.check_restart(dict(report, **{k: v}), meta)

    def test_reject_different_parent_checkpoint_at_larger_size(self):
        def fake_pair(root, size, arm, selection, restarts):
            return dict(group(), checkpoint=arm+str(size if arm == "Z" else ""))
        with patch.object(study.rest_test, "calibration", return_value={"selected": .5}), \
                patch.object(study, "pair", side_effect=fake_pair):
            with self.assertRaisesRegex(ValueError, "saved states"):
                study.audit(Path("."), Path("report"))
