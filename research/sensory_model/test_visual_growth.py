"""Audit actual VM sessions, their graph changes and the paired inputs."""

from copy import deepcopy
from itertools import islice
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from . import audit_visual_growth as audit
from . import visual_growth as study
from .cohort import records


class LiveCore(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.first = list(islice(records(study.ARCHIVE), len(audit.NAMES)))

    def test_schedule_and_initial_assignments(self):
        self.assertEqual(study.REVISION, audit.REVISION)
        self.assertEqual(study.SEEDS, audit.SEEDS)
        self.assertEqual(tuple(study.LAYOUTS), audit.NAMES)
        for k, options in study.LAYOUTS.items():
            self.assertEqual(options, audit.setup(k)[0])
        x = audit.trial(32000, self.first)
        for name in audit.MAIN:
            self.assertEqual(x[name]["initial"]["inner"], 768)
            self.assertEqual(len(x[name]["curve"]), 40)
            self.assertEqual(x[name]["curve"][-1], x[name]["final"]["count"])
        self.assertEqual(x["h4_clusters"]["initial"]["same_group"], 512)
        self.assertEqual(x["h4_layers"]["initial"]["adjacent"], 768)
        for name in ("fixed_native", "fixed_h4_clusters"):
            self.assertEqual(x[name]["curve"], [1024] * 40)
            self.assertEqual(x[name]["pruned"], 0)
            self.assertEqual(x[name]["formed"]["count"], 0)
            self.assertGreater(x[name]["retained_with_weight_change"], 0)

    def test_corrupted_observations_and_contact_ids_fail(self):
        reference = self.first[0]["records"]["initial"]
        for change in (
            "duplicate",
            "initial",
            "cell",
            "member",
            "order",
            "formation",
            "removal",
            "screen",
            "time",
            "action",
            "budget",
            "delay",
            "recipe",
            "final",
            "type",
            "metadata",
        ):
            row = deepcopy(self.first[audit.NAMES.index("h4_clusters")])
            d = row["records"]
            former = d["initial"]["contacts"]
            final = d["final"]["contacts"]
            if change == "duplicate":
                final.append(final[0])
            elif change == "initial":
                former[0]["weight"] += 0.1
            elif change == "cell":
                d["final"]["cells"][0]["position"][0] += 0.01
            elif change == "member":
                d["initial"]["parts"][1].reverse()
            elif change == "order":
                d["events"][0]["step"] = "39"
            elif change == "formation":
                d["events"][0]["synapse"] = str(former[0]["id"])
            elif change == "removal":
                next(e for e in d["events"] if e["event"] == "pruned")["synapse"] = "-1"
            elif change == "screen":
                d["screens"][0] = "0" * 64
            elif change == "time":
                d["trace"][4]["simulation_end_us"] = "1"
            elif change == "action":
                d["trace"][2]["key"] = "impossible"
            elif change == "budget":
                d["report"]["formed"] += 1
            elif change == "delay":
                next(e for e in final if e["id"] in audit.INITIAL_IDS)["delay_us"] += 1
            elif change == "recipe":
                d["report"]["hemispheres"]["recipe"]["bridges"] = 2
            elif change == "final":
                final[0]["target"] = final[0]["source"]
            elif change == "type":
                d["events"][0]["event"] = "invalid"
            elif change == "metadata":
                row["description"]["seed"] += 1
            with self.subTest(case=change), self.assertRaises(ValueError):
                audit.single(row, 32000, "h4_clusters", reference)

    def test_image_changes_before_first_divergent_action_matter(self):
        data = self.first[0]["records"]
        later = deepcopy(data)
        later["trace"][2]["key"] = "none" if data["trace"][2]["key"] != "none" else "a"
        self.assertTrue(audit.contrast(data, later)["same_prefix"])
        later["screens"][2] = "x"
        delta = audit.contrast(data, later)
        self.assertFalse(delta["same_prefix"])
        self.assertEqual(delta["first_action"], 3)
        self.assertEqual(delta["first_image"], 3)
        later["initial"]["cells"][0]["id"] += 1
        with self.assertRaisesRegex(ValueError, "reference"):
            audit.contrast(data, later)

    def test_geometric_control_uses_pre_step_free_incoming_sources(self):
        centers = {
            4096: (0, 0, 0),
            4097: (0, 0.2, 0),
            4098: (0, 0.25, 0),
            4099: (0, 0.3, 0),
            4100: (0, 0.1, 0),
        }
        labels = {c: (int(c > 4098), 0) for c in centers}
        old = {16384: {"source": 4097, "target": 4096}}
        end = {20000: {"source": 4098, "target": 4096}}
        formed = {"event": "formed", "step": 1, "synapse": 20000, "source": 4098, "target": 4096}
        pruned = {"event": "pruned", "step": 1, "synapse": 16384, "source": "", "target": ""}
        data = {
            "events": [pruned, formed],
            "report": {"formed": 1, "pruned": 1, "development_enabled": True},
        }
        # 4097 is occupied, 4099 outside, 4098 inside and 4100 across the partition.
        self.assertEqual(audit.replay(data, old, end, centers, labels)[2], [0.5])
        data["events"].reverse()
        self.assertEqual(audit.replay(data, old, end, centers, labels)[2], [0.5])
        for src in (4096, 4097, 4099):
            formed["source"] = src
            with self.subTest(source=src), self.assertRaisesRegex(ValueError, "free neighborhood"):
                audit.replay(data, old, end, centers, labels)
        formed.update(step=0, source=4098)
        with self.assertRaisesRegex(ValueError, "100 ms"):
            audit.replay(data, old, end, centers, labels)

    def test_all_counts_and_predefined_decisions(self):
        x = audit.evaluate(records(study.ARCHIVE))
        self.assertEqual(x["time"]["sessions"], 288)
        for name, group in x["totals"].items():
            old = group["initial"]["count"]
            start_alive = group["retained"]["count"]
            new_alive = group["grown"]["count"]
            self.assertEqual(old, 24 * 1024)
            self.assertEqual(start_alive + new_alive, group["final"]["count"])
            self.assertEqual(group["pruned"], old - start_alive + group["new_lost"])
            self.assertEqual(group["formed"]["near"], group["formed"]["count"])
            if name == "h1":
                self.assertEqual(group["formed"]["median_free_neighbor_fraction"], 1.0)
            if name in audit.MAIN:
                passes = 0
                for item in x["starts"].values():
                    before = item[name]["retained"]["fraction"]
                    after = item[name]["grown"]["fraction"]
                    if before is not None and after is not None:
                        passes += before - after >= 0.2 - 1e-12
                self.assertEqual(x["decisions"][name], {"starts": passes, "passed": passes >= 18})

    def test_refuse_publication_on_incomplete_cohort(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive = root / "example.jsonl.xz"
            row = self.first[0]
            study.write(root / "native-32000.json.gz", row)
            with (
                patch.object(study, "SEEDS", [32000]),
                patch.object(study, "LAYOUTS", {"native": []}),
            ):
                with self.assertRaisesRegex(ValueError, "missing or duplicate guest"):
                    study.publish(root, archive)
                self.assertFalse(archive.exists())
