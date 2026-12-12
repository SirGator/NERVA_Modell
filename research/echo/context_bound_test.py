"""Small graph and timing examples for the E6 coincidence check."""
from unittest import TestCase
from unittest.mock import patch

from . import context_bound as bound
from .context_scale import schedule
from .run import KEYS


class GrowthTests(TestCase):
    # Cell 1205 fires in both contexts and must reach both physical outputs.
    targets = {0: {1204, 1205}, 1: {1205, 1206}, 2: {1204, 1205, 1206}}
    triples = {(0, 2, 3), (1, 2, 4)}
    edges = {(1204, 3): 0.5, (1205, 3): 0.75, (1205, 4): 0.8, (1206, 4): 0.6}

    def test_both_outputs_of_shared_cell(self):
        result = bound.growth(self.targets, self.triples, self.edges)
        self.assertEqual((result["matched"], result["expected"]), (4, 4))
        self.assertEqual((result["min_weight"], result["max_weight"]), (0.5, 0.8))

    def test_swapping_targets_preserves_degrees_but_fails_equality(self):
        changed = dict(self.edges)
        changed[1204, 4] = changed.pop((1204, 3))
        changed[1206, 3] = changed.pop((1206, 4))
        with self.assertRaisesRegex(ValueError, "2 missing, 2 unexpected"):
            bound.growth(self.targets, self.triples, changed)

    def test_missing_one_shared_output(self):
        changed = dict(self.edges)
        del changed[1205, 4]
        with self.assertRaisesRegex(ValueError, "1 missing, 0 unexpected"):
            bound.growth(self.targets, self.triples, changed)

    def test_duplicate_edge_is_not_hidden_by_set_conversion(self):
        edges = [[bound.COPY+p, p, 0.1, False, 10] for p in bound.PORTS]
        edges += [[bound.COPY+p, len(KEYS), 0.92, False, 10] for p in next(bound.sampled(1))]
        edges.append([1204, 3, 0.5, True, 10])
        with patch.object(bound, "WIDTHS", (0, 1)):
            graph = dict(next=bound.BOUNDARY, edges=edges)
            self.assertEqual(bound.projection(graph)[1], {(1204, 3): 0.5})
            edges.append(edges[-1])
            with self.assertRaisesRegex(ValueError, "duplicate context output"):
                bound.projection(graph)

    def test_silence_and_refractory_copy_do_not_trigger_coincidence(self):
        for pair in ((None, 2), (0, None), (2, 2)):
            self.assertFalse(bound.volley(self.targets, *pair))

    def test_reverse_practice_and_copy_timing(self):
        table = KEYS[::-1]
        rows = []
        start = 1 + 208*bound.WINDOW
        for phase, trial, slot, letter, span, _ in schedule(7619):
            if phase != "practice":
                break
            p = table.index(letter)
            net = dict(start=start, spikes=[[start, bound.COPY+p]])
            rows.append(dict(phase=phase, trial=trial, slot=slot, copy=p, port=p, sent=letter, net=net))
            start += span
        forks = bound.groups(7619)
        expected = {tuple(map(table.index, s)) for a, b, x, c, d, _ in forks for s in (a+x+c, b+x+d)}
        self.assertEqual(bound.training(rows, table, forks), expected)
        rows[1]["net"]["spikes"][0][0] += 1
        with self.assertRaisesRegex(ValueError, "timing"):
            bound.training(rows, table, forks)
