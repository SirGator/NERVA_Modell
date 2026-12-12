"""Synthetic E5 replays and exact boundaries from CheckMotorChain.lean."""
from fractions import Fraction as Q
from unittest import TestCase

from .chain_bound import (BOUNDARY, COPY, PORTS, WINDOW, margin, measure, practiced,
                          projection, summarize)
from .margin import exact
from .run import KEYS
from .sequence_audit import protocol, trials


def fixture(table=KEYS, miscue=False):
    chains, pairs, tests = protocol(7511)
    edges = [[p, p, 0.5, True, 10] for p in PORTS]
    edges += [[COPY+p, p, 0.1, False, 10] for p in PORTS]
    counts = [1]*26
    for chain in chains:
        for a, b in zip(chain, chain[1:]):
            p, q = table.index(a), table.index(b)
            edges.append([COPY+p, q, 0.5, True, 10])
            counts[q] += 1
    practice, probes = [], []
    for phase, trial, slot, letter, _ in trials(pairs, tests):
        if phase == "practice":
            port = table.index(letter)
            practice.append(dict(phase=phase, trial=trial, slot=slot, copy=port, port=port, sent=letter))
            continue
        if slot == 0:
            previous = None
            # One wrong first response, followed by its own continuation.
            path = tests[phase][1 if miscue and phase == "shift" and trial == 0 else trial]
        sent = path[slot] if slot < len(path) else None
        port = table.index(sent) if sent is not None else None
        start = BOUNDARY + len(probes)*WINDOW
        drive, spikes, active = [0]*26, [], []
        if port is not None:
            drive[port] = 0.5
        if slot == 0:
            active = [port]
            spikes = [[start, port]]
        elif previous is not None:
            drive[previous] = 0.1
            active = [previous]
            spikes = [[start, COPY+previous], [start+8000, previous]]
        net = dict(start=start, end=start+WINDOW-1, drive=drive, choice=port, active=active,
                   spikes=spikes, edges=counts, synapses=len(edges), routes=17,
                   movement=0, formed=0, removed=0, increase=0, decrease=0)
        probes.append(dict(phase=phase, trial=trial, slot=slot, expected=letter,
                           copy=previous, port=port, sent=sent, net=net))
        previous = port
    return practice, dict(next=BOUNDARY, edges=edges), probes


def analyze(practice, graph, probes, table=KEYS):
    successor = practiced(practice, table)
    visual, feedback, counts = projection(graph, successor)
    evidence = measure(probes, table, successor, visual, feedback, counts)
    return summarize(*evidence, feedback, successor)


class ChainBoundTests(TestCase):
    def test_strict_winner_and_inclusive_idle(self):
        self.assertFalse(margin([Q(3, 8), 0], 0, Q(1, 8)))
        self.assertFalse(margin([Q(1, 2), Q(1, 4)], 0, Q(1, 8)))
        self.assertTrue(margin([Q(1, 2), Q(1, 4)], 0, Q(1, 9)))
        self.assertTrue(margin([Q(1, 8), 0], None, Q(1, 8)))
        self.assertFalse(margin([exact(0.1), 0], None, Q(3, 20)))

    def test_reverse_mapping_and_full_coverage(self):
        report = analyze(*fixture(KEYS[::-1]), table=KEYS[::-1])
        self.assertEqual(report["max_error"], 0)
        for group, n in zip(("transition", "stop", "idle"), (17, 9, 1)):
            self.assertEqual(report["coverage"][group]["observed_robust"], n)
        for scores in report["scores"].values():
            self.assertEqual((scores["exact"], scores["robust"], scores["long_robust"]), (26, 26, 8))

    def test_actual_feedback_after_error(self):
        practice, graph, probes = fixture(miscue=True)
        report = analyze(practice, graph, probes)
        self.assertEqual(report["max_error"], 0)
        scores = report["scores"]["shift"]
        self.assertEqual((scores["suffix_robust"], scores["robust"], scores["exact"]), (26, 25, 25))
        probes[1]["copy"] = KEYS.index(probes[0]["expected"])
        with self.assertRaisesRegex(ValueError, "actual feedback"):
            analyze(practice, graph, probes)

    def test_observed_success_can_be_uncertified(self):
        practice, graph, probes = fixture()
        probes[-1]["net"]["drive"][0] = 0.1875
        report = analyze(practice, graph, probes)
        self.assertEqual(report["max_error"], 0.1875)
        self.assertEqual(report["coverage"]["stop"]["robust"], 0)
        self.assertEqual(report["scores"]["shift"]["exact"], 26)
        self.assertEqual(report["scores"]["shift"]["robust"], 0)

    def test_wrong_copy_edge_even_with_correct_count(self):
        practice, graph, probes = fixture()
        graph["edges"][-1][1] = graph["edges"][-1][0] - COPY
        with self.assertRaisesRegex(ValueError, "practiced pairs"):
            analyze(practice, graph, probes)

    def test_premature_visual_spike_invalidates_copy_only_reference(self):
        practice, graph, probes = fixture()
        net = probes[1]["net"]
        net["spikes"][-1][0] = net["start"]
        with self.assertRaisesRegex(ValueError, "unexpected test spikes"):
            analyze(practice, graph, probes)

    def test_missing_last_silence_is_not_a_complete_replay(self):
        practice, graph, probes = fixture()
        with self.assertRaisesRegex(ValueError, "incomplete probes"):
            analyze(practice, graph, probes[:-1])
