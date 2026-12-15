"""Observer and archived LR-0076 regression checks, independent of the guest."""
import csv
import gzip
import json
from pathlib import Path
import tempfile
import unittest

from .analyze import aggregate, compare, contrasts, observations, table
from .run import HERE, SOURCES, name, plans

RESULTS = HERE / "results"


class SpatialTest(unittest.TestCase):
    def test_strict_separation(self):
        a, b = {(1, 0), (5, 1)}, {(1, 1), (5, 0)}
        self.assertEqual(compare(a, a, b), (1, 0, 4, 0))
        self.assertEqual(compare({1, 5}, {1, 5}, {1, 5}), (0, 0, 0, 1))
        self.assertEqual(compare(a, a, set())[0], 0)
        self.assertEqual(compare(set(), {(1, 0)}, b)[0], 0)
        self.assertEqual(compare({(1, 1), (1, 0)}, a, b)[0], 0)

    def test_observer_uses_only_distal_spikes(self):
        p = dict(n=8)
        trials = []
        for source in SOURCES:
            for gap in (600, 750):
                for rev in (False, True):
                    inputs = [(0, 4 if rev else 0), (gap, 0 if rev else 4)]
                    spikes = inputs + [(1200, 5 if rev else 1), (2200, 1 if rev else 5)]
                    trials.append(dict(source=source, gap_us=gap, reverse=rev,
                                       inputs=inputs, spikes=spikes,
                                       distal_arrivals=2, first_arrival_us=1050))
        probes = [r for r in observations(p, trials) if r["gap_us"] == 750]
        self.assertEqual(sum(r["time_hit"] for r in probes), 6)
        self.assertEqual(sum(r["cell_hit"] for r in probes), 0)
        trials[0]["spikes"] = [(12000, 1)]
        with self.assertRaisesRegex(ValueError, "invalid observation"):
            list(observations(p, trials))

    def test_published_tables(self):
        manifest = json.loads((RESULTS / "manifest.json").read_text())
        self.assertEqual(manifest["plans"], list(plans()))
        with (RESULTS / "graphs.csv").open() as f:
            archived = list(csv.DictReader(f))
        with (RESULTS / "costs.csv").open() as f:
            costs = list(csv.DictReader(f))
        self.assertEqual(len(archived), 264)
        self.assertEqual([r["name"] for r in costs], [name(p) for p in plans()])
        self.assertTrue(all(int(r["status"]) == 0 for r in costs))
        graphs = []
        for p, r in zip(plans(), archived, strict=True):
            for k, v in p.items():
                self.assertEqual(str(v), r[k])
            self.assertEqual(p["n"] * p["degree"], int(r["synapses"]))
            self.assertAlmostEqual(float(r["left"]) + float(r["right"]), p["n"], places=5)
            self.assertAlmostEqual(sum(float(r[k]) for k in ("s_ll", "s_lr", "s_rl", "s_rr")),
                                   int(r["synapses"]), places=5)
            graphs.append({**p, **{k: float(r[k]) for k in
                                 ("left", "right", "s_lr", "direct", "mean_length", "mean_delay_us")}})
        with gzip.open(RESULTS / "trials.csv.gz", "rt") as f:
            trials = [{k: (None if not v else int(v) if v.isdigit() else v == "True"
                           if v in ("True", "False") else v) for k, v in row.items()}
                      for row in csv.DictReader(f)]
        self.assertEqual(len(trials), 3168)
        self.assertEqual(len({(name(t), t["source"], t["gap_us"], t["reverse"]) for t in trials}), 3168)
        summary, effects = aggregate(graphs, trials)
        with tempfile.TemporaryDirectory() as folder:
            for file, values in (("summary.csv", summary), ("contrasts.csv", list(contrasts(effects)))):
                path = Path(folder) / file
                table(path, values)
                self.assertEqual(path.read_bytes(), (RESULTS / file).read_bytes())
