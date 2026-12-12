"""H144–146. Local timing, instruction isolation and behavioral scoring."""
import unittest

from . import tail_build as build, tail_delay, tail_motor as motor, tail_study
from .terminal_audit import PORTS
from .trace_audit import score_trial


class Tail(unittest.TestCase):
    def test_integer_decay_matches_the_exact_lean_bounds(self):
        for profile, totals in (("fast", (72, 524059, 1041, 11)),
                                ("slow", (477, 4179289, 40209, 24279)),
                                ("charge", (477, 4179289, 40209, 24279)),
                                ("open", (477, 4179289, 40209, 24279))):
            used, value = motor.advance(0, False, True, profile)
            self.assertEqual((used, value), (0, 65536))
            delivered = []
            while value:
                old = value
                used, value = motor.advance(value, False, False, profile)
                self.assertEqual(old, used)
                self.assertLess(value, old)
                delivered.append(used)
            self.assertEqual((len(delivered), sum(delivered), delivered[31], delivered[63]), totals)
            self.assertEqual(motor.advance(0, False, False, profile), (0, 0))

    def test_copy_inhibits_old_charge_but_new_pulse_still_arrives_later(self):
        self.assertEqual(motor.advance(1024, True, True, "slow"), (0, 65536))
        self.assertEqual(motor.advance(1024, True, False, "slow"), (0, 0))
        self.assertEqual(motor.advance(1024, True, False, "open"), (1024, 1008))
        self.assertEqual(motor.advance(65536, False, True, "open"), (65536, 65536))

    def test_opposite_instructions_use_identical_models_and_exposure(self):
        cases = list(tail_study.schedule())
        self.assertEqual(len(cases), 108)
        self.assertEqual(len(set(build.MAGIC.values())), 3)
        for i, key in enumerate([*PORTS[:26], None]):
            a, b = cases[i], cases[i+27]
            self.assertEqual((a[3], b[3]), (14, 15))
            self.assertEqual(build.program(a[0]), build.program(b[0]))
            for arm, ep, trial, task, cue in cases[i::27]:
                self.assertEqual((ep, trial % 27, cue), (i, i, [key] if key else []))
                self.assertEqual([tail_study.demonstration(cue, j) for j in range(6)],
                                 [cue, ["backspace"] if key else [], [], [], [], []])

    def test_visible_end_is_not_sufficient(self):
        rows = [{}, dict(cue=["h"], net=dict(keys=["h"]), trial=7, arm="slow", task=14, image="shown")]
        for action in (["backspace"], ["h"], [], []):
            rows.append(dict(sent=action, image="empty", after="shown", net=dict(motor=[int(bool(action))])))
        self.assertTrue(score_trial(rows)["visible"])
        self.assertFalse(score_trial(rows)["once"])
        rows[2]["sent"] = []
        self.assertTrue(score_trial(rows)["once"])
        self.assertFalse(score_trial(rows)["first"])

    def test_offline_cut_does_not_change_other_events_or_source(self):
        rows = [dict(net=dict(local=dict(fired=[j]), bins=[j]), executed=[]) for j in range(6)]
        for slot in (1, 2):
            new = tail_delay.interrupt(rows, slot)
            self.assertEqual(new[slot]["net"]["local"]["fired"], [])
            self.assertEqual(rows[slot]["net"]["local"]["fired"], [slot])
            self.assertEqual(new[slot]["net"]["bins"], [slot])
            self.assertEqual([i for i in range(6) if new[i] != rows[i]], [slot])
