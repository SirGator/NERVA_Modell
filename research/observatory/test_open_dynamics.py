"""Small synthetic archives exercise native offsets, missing spikes and action timing."""

import gzip
import json
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from sensory_model.audit_visual_graph import members

from . import open_dynamics as d


def store(path, content):
    with gzip.open(path, "wt") as stream:
        json.dump(content, stream)


def graph():
    return {"routes": [[0, 0, 0.0] for _ in range(121)]}


def archive(root, parent=None, *, omit=False, pending=None, rest=False):
    """Two phases, three observations per phase with one isolated and two adjacent actions."""
    root.mkdir()
    (root / "windows").mkdir()
    offset = 6 if parent else 0
    recipe = {"sizes": [4, 4], "bridges": 1, "tissue": {"Clusters": 2}}
    config = {
        "seed": 3,
        "verify": True,
        "cells": 8,
        "resolution": 1,
        "coding": "poisson",
        "rgb": False,
        "hemispheres": recipe,
    }
    parts = members(3, [4, 4], 1)
    header = {
        "window_us": d.WIDTH,
        "bin_us": 5000,
        "keys": ["private-channel"],
        "groups": [1] * 11,
        "hemispheres": {"parts": parts, "recipe": recipe},
        "cells": [[i, i] for i in d.CORE],
        "offset": offset,
        "structure_at": offset,
        "initial": graph(),
    }
    store(root / "header.json.gz", header)
    apps = ["private-app", "continue"]
    if pending is None:
        pending = header["keys"] if parent else []
    journal = root / "journal.jsonl"
    with journal.open("w") as stream:
        for i in range(6):
            start = (offset + i) * d.WIDTH + 1
            keys = header["keys"] if i in (1, 4, 5) else []
            sent = [] if rest and i >= 3 else keys
            regions = [[0, 0, None, 0, [0] * 10] for _ in range(11)]
            events = []
            for group in [1, 9] if keys else [1]:
                time = start + i + group
                regions[group] = [1, 1, time, 0, [1] + [0] * 9]
                events.append([time, group])
            row = {
                "i": i,
                "phase": i // 3,
                "app": apps[i // 3],
                "start": start,
                "end": start + d.WIDTH - 1,
                "image": "private-frame" + str(i),
                "sent": sent,
                "keys": keys,
                "executed": pending,
                "identical": True,
                "motor": [len(keys)],
                "feedback": 0,
                "copies": 0,
                "regions": regions,
                "spikes": len(events),
                "movement": 0.25,
                "increase": 1,
                "decrease": 0,
                "formed": 0,
                "removed": 0,
                "structure": False,
            }
            pending = sent
            print(json.dumps(row), file=stream)
            count = int(omit and i == 1)
            store(
                root / "windows" / f"{i}.json.gz",
                {
                    "events": events[count:],
                    "omitted": count,
                    "growth": [],
                    "pruned": [],
                    "structure": None,
                    "traffic": [[13, 2, 0.5, -0.25], [23, 1, 0.5, 0.0]],
                },
            )
    meta = {
        "completed": True,
        "mode": "desktop",
        "config": config,
        "apps": apps,
        "observations": 6,
        "steps": 3,
        "rest_phases": [1] if rest else [],
        "native": {"offset": offset + 6, "last_sent": pending},
        "journal_sha256": sha256(journal.read_bytes()).hexdigest(),
        "parent_hash": sha256((parent / "meta.json").read_bytes()).hexdigest() if parent else None,
    }
    (root / "meta.json").write_text(json.dumps(meta))
    return root


class OpenDynamicsTests(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.a = archive(self.root / "private-path", omit=True)

    def test_clock_and_copy_span_blocks_but_triples_stay_inside_phases(self):
        b = archive(self.root / "next", self.a)
        out = d.report([self.a, b])
        self.assertNotIn("private", json.dumps(out, allow_nan=False))
        self.assertEqual((out["windows"], out["blocks"], len(out["phases"])), (12, 2, 4))
        self.assertEqual(out["plasticity"]["latest_snapshot"]["at_window"], 6)
        self.assertEqual(out["complete_part_windows"], 11)
        self.assertEqual(sorted(out["hemisphere_hz_complete_windows"]), [0.0, 5.0])
        self.assertEqual(out["hz_by_group"][1], 20.0)
        groups = out["timing"]["groups"]
        self.assertEqual((groups["sent"]["n"], groups["isolated"]["n"]), (4, 2))
        self.assertEqual(groups["sent"]["means"]["core_first_us"], [2.5, 3.5, 4.5])
        self.assertEqual(groups["sent"]["means"]["sent_first_us"], [None, 12.5, 15.0])
        self.assertEqual(groups["sent"]["first_us_n"]["sent_first_us"], [0, 4, 2])
        self.assertEqual(groups["isolated"]["means"]["motor_hz"], [0.0, 20.0, 0.0])
        routes = out["transmission"]
        self.assertEqual(routes["octant_arrivals"][0][1], 24)
        self.assertEqual(routes["octant_arrivals"][1][0], 12)
        self.assertEqual(routes["octant_absolute_amplitude"][0][1], 9.0)
        self.assertEqual(routes["by_type"]["cross"]["negative"], -3.0)

    def test_external_motor_rest_is_distinct_from_silence(self):
        out = d.report([archive(self.root / "rest", rest=True)])
        self.assertEqual(out["candidate_windows"], 3)
        self.assertEqual(out["sent_windows"], 1)
        self.assertEqual(out["motor_rest_windows"], 3)
        groups = out["timing"]["groups"]
        self.assertNotIn("idle", groups)
        self.assertEqual(groups["motor_rest"]["means"]["motor_hz"], [0.0, 20.0, 20.0])
        self.assertEqual(groups["motor_rest"]["first_us_n"]["sent_first_us"], [0, 0, 0])

    def test_unsealed_damaged_or_unrelated_archives(self):
        b = archive(self.root / "bad", self.a, pending=[])
        with self.assertRaisesRegex(ValueError, "action copy"):
            d.report([self.a, b])
        with self.assertRaisesRegex(ValueError, "parent"):
            d.report([self.a, self.a])
        journal = self.a / "journal.jsonl"
        journal.write_text(" " + journal.read_text())
        with self.assertRaisesRegex(ValueError, "altered"):
            d.report([self.a])
        (self.a / "meta.json").write_text("{}")
        with self.assertRaisesRegex(ValueError, "sealed"):
            d.report([self.a])

    def test_growth_and_pruning_use_only_observed_endpoints(self):
        with gzip.open(self.a / "header.json.gz") as stream:
            header = json.load(stream)
        dev = d.Development(header)
        (a, b, c, _), (other, *_) = header["hemispheres"]["parts"]
        for growth, pruned in (([[1, a, b], [2, a, c], [3, other, c]], []), ([], [3, 99])):
            dev.add(
                {
                    "formed": len(growth),
                    "removed": len(pruned),
                    "movement": 1,
                    "increase": 1,
                    "decrease": 0,
                    "structure": False,
                },
                {"growth": growth, "pruned": pruned, "structure": None},
            )
        out = dev.result()
        self.assertEqual(out["hemisphere_growth"], [[2, 0], [1, 0]])
        self.assertEqual(
            out["observed_growth_by_group"]["tissue_blocks"],
            {"formed_across": 2, "formed_within": 1, "removed_across": 1},
        )
        self.assertEqual(out["removed_without_observed_birth"], 1)
        self.assertEqual(out["surviving_observed_growth"], 2)

    def test_motor_spike_on_boundary_arrives_in_next_window(self):
        pulses = d.MotorPulses({"keys": ["kp_4"], "groups": [1] * 11})
        row = {"start": 1, "end": d.WIDTH, "motor": [0], "sent": [], "regions": [[1]] * 11}
        self.assertIsNone(pulses.add(row, {"events": [[d.WIDTH, 9]]}))
        row.update(start=d.WIDTH + 1, end=d.WIDTH * 2, motor=[1], sent=["kp_4"], regions=[[0]] * 11)
        self.assertEqual(pulses.add(row, {"events": []}), 0)
        with self.assertRaisesRegex(ValueError, "motor pulses"):
            pulses.add(row, {"events": []})

    def test_readout_types_and_signed_arrivals(self):
        idle = {"sent": []}
        click = {"sent": ["kp_4", "kp_5"], "blocked_motion": True}
        self.assertEqual(set(d.categories(idle, idle, idle)), {"idle", "quiet_three"})
        self.assertEqual(
            set(d.categories(click, click, idle)), {"sent", "repeat", "blocked", "click"}
        )
        for traffic in ([[13, 1, 1, 1]], [[13, 1, 1, 0]] * 2, [[111, 1, 1, 0]]):
            with self.assertRaises(ValueError):
                d.Routes().add({"feedback": 0, "copies": 0}, {"traffic": traffic})
