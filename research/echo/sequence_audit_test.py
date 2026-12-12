"""Small protocol fixtures. No guest, images, archived records or subprocesses."""
from collections import Counter
from unittest import TestCase

from .sequence_audit import (BLOCKS, COPY, FROZEN, KEYS, SLOTS, WINDOW, check_spikes,
                             compare, probe, protocol, score, select, trials)


class SequenceTests(TestCase):
    def setUp(self):
        self.chains, self.pairs, self.tests = protocol(7511)
        self.commands = [key for phase, _, _, key, _ in trials(self.pairs, self.tests) if phase != "practice"]

    def test_only_neighbors_are_practiced(self):
        self.assertEqual(self.chains, ["zm","eh","li","sdr","nxp","jkb","cfg","qvuw","aoty"])
        self.assertEqual(self.pairs[:3], ["kb", "ty", "dr"])
        self.assertEqual(self.tests["shift"][:5], ["h", "y", "b", "aoty", "oty"])
        edges = {a+b for chain in self.chains for a,b in zip(chain, chain[1:])}
        self.assertEqual(Counter(self.pairs), {k:8 for k in edges})
        for i in range(0, 136, 17):
            self.assertEqual(set(self.pairs[i:i+17]), edges)
        for phase in BLOCKS:
            self.assertEqual(sorted(s[0] for s in self.tests[phase]), list(KEYS))

    def test_complete_denominators(self):
        scores = score(self.tests, self.commands)
        for block in scores.values():
            self.assertEqual((block["exact"], block["long_exact"], block["transitions"]), (26,8,27))
            self.assertEqual([block["by_length"][i]["trials"] for i in range(1,5)], [9,9,6,2])
        with self.assertRaises(ValueError):
            score(self.tests, self.commands[:-1])

    def test_extra_action_after_a_pause_fails_the_whole_trial(self):
        self.commands[SLOTS-1] = "h"
        block = score(self.tests, self.commands)["shift"]
        self.assertEqual((block["first"], block["exact"], block["stopped"]), (26,25,25))
        self.assertFalse(block["by_start"]["h"]["exact"])

    def test_premature_stop_is_not_a_correct_stop(self):
        self.commands[3*SLOTS+3] = None  # aot instead of aoty
        block = score(self.tests, self.commands)["shift"]
        self.assertEqual((block["quiet_tail"], block["stopped"], block["long_exact"]), (26,25,7))
        self.assertEqual(block["by_start"]["a"]["transitions"], 2)

    def test_paired_gains_and_losses_with_identical_total_score(self):
        old, new = self.commands.copy(), self.commands.copy()
        old[0] = None
        new[SLOTS] = None
        scores = dict.fromkeys(("prior", "late", "visual", "motor", "random"), score(self.tests, old))
        scores["plastic"] = score(self.tests, new)
        diff = compare(scores)["shift"]
        self.assertEqual((diff["gained_starts"], diff["lost_starts"]), ("h","y"))

    def test_readout_threshold_and_ties(self):
        self.assertIsNone(select([0.25]+[0]*25))
        self.assertIsNone(select([0.5,0.5]+[0]*24))
        self.assertEqual(select([0.1]+[0]*25, 0), 0)
        self.assertEqual(select([0.25001]+[0]*25), 0)

    def test_delayed_visual_spikes_belong_to_the_second_window(self):
        first = dict(start=1, active=[4,5], spikes=[[1,COPY]])
        second = dict(start=601, active=[5,6], spikes=[[601,COPY+1],[8001,4],[8001,5],[8601,6]])
        check_spikes(first, 0, None, True, "first")
        check_spikes(second, 1, first, False, "second")
        # Overlap at cell 5 may be suppressed by refractoriness. Losing
        # cell 6 cannot be explained by that overlap.
        second["spikes"].pop()
        with self.assertRaisesRegex(ValueError, "timing"):
            check_spikes(second, 1, first, False, "second")

    def test_control_uses_its_own_feedback_and_resets_at_trial_boundary(self):
        seen = []

        def query(a, b, copy, span):
            seen.append((a,b,copy,span))
            drive = [0]*26
            drive[3] = 0.1
            return dict(drive=drive, choice=None, **dict.fromkeys(FROZEN, 0))

        images = {"before":"x", "after":"y"}
        rows = [dict(slot=k, copy=7, before="before", after="after") for k in (0,1,2,0)]
        self.assertEqual(probe(query, rows, images, KEYS, "zero"), ["d"]*4)
        self.assertEqual([x[2] for x in seen], [None,3,3,None])
        seen.clear()
        self.assertEqual(probe(query, rows, images, KEYS, "prior"), [None]*4)
        self.assertEqual(seen, [("x", b, None, WINDOW) for b in "yxxy"])
