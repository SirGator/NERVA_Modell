"""E9e. Exercise frozen group probes and the boundary to the continuous teaching record."""
from pathlib import Path
from unittest import TestCase
from unittest.mock import Mock, patch

from . import repeat_trajectory as trajectory
from .repeat_audit_test import fixture


class RepeatTrajectoryTests(TestCase):
    def test_instruction_and_retry_are_grouped_without_next_first_step(self):
        _,rows = fixture(7811)
        for arm,count in (("R",24),("N",15),("P",15),("Q",15)):
            history = [r for r in rows if r["arm"]==arm and r["phase"]=="lesson"]
            groups = trajectory.groups(arm,history)
            self.assertEqual(len(groups),count)
            self.assertEqual([r["j"] for group in groups for r in group],list(range(48)))
            for group in groups:
                self.assertEqual(group[0]["role"],"first")
                self.assertEqual(group[-1]["role"],"retry" if len(group)>1 else "first")
                self.assertTrue(all(step["role"]=="example" for step in group[1:-1]))
            history[1]["example"] = None
            with self.assertRaisesRegex(ValueError,"tutor history"):
                trajectory.groups(arm,history)

    @patch("echo.repeat_trajectory.journal.fingerprint",return_value="hash")
    @patch("echo.repeat_trajectory.mixed_score.probe")
    def test_probe_numerics_restart_after_actual_plastic_group(self,frozen,sha):
        check = Mock()
        state = Mock(end=2400000)
        replies = {"x ":"a"," x":"a","xx":"d"}
        blind = [dict(cue=cue) for cue in replies]
        frozen.return_value = (dict(replies=replies),blind)
        measured,raw = trajectory.probe(None,check,Path("x.nvm"),[],state)
        self.assertTrue(measured["corrected"])
        self.assertEqual(raw,blind)
        self.assertEqual([c.args[2:4] for c in check.packet.call_args_list],
                         [("blind",2400001),("blind",2450001),("blind",2500001)])
        self.assertTrue(all(c.args[1] is state for c in check.packet.call_args_list))
        replies[" x"] = "d"
        measured,_ = trajectory.probe(None,check,Path("x.nvm"),[],state)
        self.assertFalse(measured["corrected"])
        sha.side_effect = ("old","different")
        with self.assertRaisesRegex(ValueError,"altered"):
            trajectory.probe(None,check,Path("x.nvm"),[],state)
