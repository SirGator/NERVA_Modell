from unittest import TestCase

from .inputs import BASE
from .regional_learning import allow
from .relay import REVISION, SEEDS, cases
from .trials import read, verify


class RelayTrial(TestCase):
    def test_graph_paths(self):
        graphs = read(BASE / "results" / "relay-graphs.json.gz")
        self.assertEqual(set(graphs), {str(s) for s in SEEDS})
        for variants in graphs.values():
            a, b, c = (variants[k] for k in ("relay", "core", "cut"))
            self.assertEqual(a["output_paths"], 4)
            self.assertEqual(c["output_paths"], 0)
            for k in ("graph", "sensory", "signs", "delays"):
                self.assertEqual(a[k], b[k])
            for k in ("local", "sensory", "motor", "signs", "delays"):
                self.assertEqual(a[k], c[k])
            self.assertNotEqual(a["motor"], b["motor"])
            self.assertNotEqual(a["bridges"], c["bridges"])
            self.assertEqual(a["links"][0], [720, 0, 360, 360])

    def test_trials_have_no_hidden_return_from_output(self):
        data = read(BASE / "results" / "relay.json.gz")
        selection = {"low390-ab", "core-ab", "cut-ab", "frozen-ab"}
        specs = {k: v for k, v in cases().items() if k in selection}
        rows = [r for r in data if r["description"]["name"] in selection]
        verify(rows, SEEDS, specs, revision=REVISION)
        for offset in range(0, len(rows), 4):
            relay, core, cut, locked = rows[offset : offset + 4]
            for w in range(4):

                def results(row, w=w):
                    return row["records"][w]["response"]["series"]

                for x, y, z in zip(results(relay), results(core), results(cut), strict=True):
                    self.assertEqual(x["change"][:2], y["change"][:2])
                    for r, q, g in zip(x["responses"], y["responses"], z["responses"], strict=True):
                        self.assertEqual(r["spikes"], q["spikes"])
                        self.assertEqual(g["spikes"][2:], [0, 0])
                        self.assertFalse(any(g["motor"]))
                self.assertEqual(results(relay)[0], results(locked)[0])

    def test_learning_matrix_indexes_source_first(self):
        forward = allow("outward")
        self.assertEqual(forward, [[False, False, True, True]] * 2 + [[False] * 4] * 2)
        self.assertEqual(allow("inward"), list(map(list, zip(*forward, strict=True))))
