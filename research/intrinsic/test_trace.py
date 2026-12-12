"""Small H141 controls for trial ownership, visible recall, ambiguity and distance."""
from copy import deepcopy
from itertools import permutations
import unittest

from . import trace_audit, trace_erase, trace_readout as readout, trace_replay, trace_study as lab


def response(sequence, key="w", end="letter"):
    rows = [{}, dict(trial=22, arm="damped", task=14, cue=[key] if key else [],
                     image="letter", net=dict(keys=["w"]))]
    rows.extend(dict(sent=[value] if value else [], image="empty", after="empty",
                     net=dict(motor=[int(bool(value))])) for value in sequence)
    rows[-1]["after"] = end
    return trace_audit.score_trial(rows)


class Trace(unittest.TestCase):
    def test_sent_key_and_reproduced_screen_are_both_required(self):
        later = response([None, None, "w", None])
        self.assertTrue(later["once"])
        self.assertFalse(later["first"])
        self.assertFalse(response(["w", None, None, None], end="wrong")["once"])
        self.assertFalse(response(["w", "backspace", "w", None])["once"])
        self.assertFalse(response(["w", None, None, None], key=None)["once"])
        deletion = response(["backspace", None, None, None], end="empty")
        self.assertTrue(deletion["unchanged"])
        self.assertFalse(deletion["silent"])
        self.assertEqual(deletion["erased"], 1)

    def test_lab_copy_never_leaks_into_free_history(self):
        case = next(lab.schedule())
        run = dict(first=0, arm="damped", part=0, count=6, binary="damped/hold", old="start.nvm",
                   before="initial", tick=24624, save="tests/states/damped-0.nvm", previous=["k"], pending=[])
        study = dict(parent=dict(sha256="initial", last_action=["k"]))
        rows = [dict(i=i, arm="damped", trial=0, episode=0, task=14, slot=i, cue=["a"],
                     role="own" if i >= 2 else "observe", external=lab.demonstration(["a"], i), sent=[],
                     executed=["k"] if i == 0 else [], net=dict(keys=["a"] if i == 1 else [])) for i in range(6)]
        self.assertEqual([r["external"] for r in rows], [["a"], ["backspace"], [], [], [], []])
        self.assertFalse(any(lab.demonstration([], i) for i in range(6)))
        trace_replay.validate(study, run, rows, case)
        for i, field, value in [(1, "executed", ["a"]), (2, "executed", ["backspace"]),
                                (1, "sent", ["a"]), (2, "external", ["backspace"])]:
            bad = deepcopy(rows)
            bad[i][field] = value
            with self.assertRaisesRegex(ValueError, "feedback"):
                trace_replay.validate(study, run, bad, case)

    def test_l1_counts_disjoint_events_and_multiplicity(self):
        a, b = {(1, 0): 2, (2, 1): 3}, {(1, 0): 1, (0, 3): 5}
        self.assertEqual(readout.l1(a, b), 9)
        self.assertEqual(readout.l1(a, b), readout.l1(b, a))
        self.assertEqual(readout.l1({}, a), 5)
        self.assertEqual(readout.l1(b, b), 0)

    def test_tied_minima_abstain_and_permutation_mean(self):
        matrix = [[0, 3, 5], [1, 1, 4], [3, 2, 0]]
        ids = range(3)
        score = readout.assign(matrix, ids)
        self.assertEqual((score["correct"], score["wrong"], score["tie"]), (2, 0, 1))
        counts = [readout.assign([[row[j] for j in p] for row in matrix], ids)["correct"]
                  for p in permutations(ids)]
        self.assertEqual(sum(counts)/len(counts), score["mean"])
        self.assertEqual(readout.assign(matrix, [0, 2])["correct"], 2)

    def test_perfect_cross_context_mapping_and_flat_control(self):
        source = [{j: 1} for j in range(26)]
        pairs = readout.paired(source, source, list(range(25)))
        self.assertEqual(pairs["all"]["reverse"]["correct"], 26)
        self.assertEqual(pairs["same_history"]["distinct"], [25, 25])
        flat = readout.paired([{}]*26, [{}]*26, [])
        self.assertEqual(flat["all"]["forward"]["tie"], 26)
        self.assertEqual(flat["all"]["forward"]["mean"], 0)

    def test_second_pattern_controls_conduction_but_shared_contacts_strengthen(self):
        for first in ([], [20], [20, 33]):
            for last in ([], [20], [33, 47]):
                weights = trace_erase.learn([first, last])
                self.assertEqual(list(weights.nonzero()[0]), last)
                self.assertEqual(list((weights == 2).nonzero()[0]), sorted(set(first) & set(last)))
                self.assertEqual(trace_erase.probe(weights, last), dict(mismatch=0, drive=len(last)))
                self.assertEqual(trace_erase.probe(weights, first)["drive"],
                                 len(first)-16*len(set(first) ^ set(last)))

    def test_late_difference_can_follow_an_equal_tick(self):
        def trial(key):
            row = dict(net=dict(bins=[dict(core=[2, 1]) for _ in range(32)]))
            return [dict(cue=[key]), {}, {}]+[deepcopy(row) for _ in range(3)]
        a, b = trial("a"), trial("b")
        self.assertEqual(trace_erase.ticks([a, b], "core"), [])
        for slot, pos in ((3, 0), (4, 14), (5, 31)):
            b[slot]["net"]["bins"][pos]["core"][1] = 2
        differences = trace_erase.ticks([a, b], "core")
        self.assertEqual([r["ms"] for r in differences], [330, 790, 1280])
        self.assertTrue(all(r["index"] == 1 and r["values"] == {"a": 1, "b": 2} for r in differences))
