"""Cross-check the desktop options, native assignments, and restart guard."""

import gzip
import json
from contextlib import redirect_stderr
from copy import deepcopy
from io import StringIO
from itertools import product
from unittest import TestCase

from sensory_model.audit_visual_graph import members
from sensory_model.build import REVISION
from sensory_model.visual_growth import LAYOUTS

from . import live, partition_replay, partitions


def command(*options):
    return live.argument_parser().parse_args(["unused", "output", *options])


class PartitionTests(TestCase):
    def test_default_preserves_spatial_settings_and_vga_options(self):
        default = live.model_settings(command(), None)
        self.assertNotIn("hemispheres", default)
        self.assertNotIn("fixed_topology", default)
        partitions.check_header(default, {})
        for name, options in LAYOUTS.items():
            self.assertEqual(partition_replay.OPTIONS[name], options)
        for n in (1, 2, 3, 4, 6, 8, 16):
            config = live.model_settings(command("--hemispheres", str(n)), None)
            layout = config["hemispheres"]
            self.assertEqual(layout["bridges"], int(n > 1))
            self.assertEqual(layout["tissue"], "Mixed")
            self.assertEqual(layout["sizes"], [256 // n + int(i < 256 % n) for i in range(n)])
            self.assertEqual({k: v for k, v in config.items() if k != "hemispheres"}, default)

    def test_asymmetric_and_fixed_controls_inherit_the_recorded_settings(self):
        opts = [
            "--hemisphere-sizes",
            "48,16,32",
            "--layers",
            "4",
            "--bridges",
            "2",
            "--fixed-topology",
        ]
        config = live.model_settings(command("--cells", "96", *opts), None)
        self.assertTrue(config["fixed_topology"] and config["plastic"])
        self.assertEqual(
            config["hemispheres"], {"sizes": [48, 16, 32], "bridges": 2, "tissue": {"Layers": 4}}
        )
        partitions.check_continuation(command(), config)
        partitions.check_continuation(command(*opts), config)
        with self.assertRaisesRegex(ValueError, "change"):
            partitions.check_continuation(command("--hemispheres", "3"), config)
        with self.assertRaisesRegex(ValueError, "change"):
            partitions.check_continuation(
                command("--fixed-topology"), live.model_settings(command(), None)
            )

    def test_conflicts_and_impossible_partitions(self):
        for choices in ("--hemispheres 3 --hemisphere-sizes 1,2", "--clusters 4 --layers 4"):
            with redirect_stderr(StringIO()), self.assertRaises(SystemExit):
                command(*choices.split())
        for choices in (
            "--hemispheres 0",
            "--hemispheres 257",
            "--hemispheres 1 --bridges 1",
            "--layers 2",
            "--bridges 0",
            "--hemisphere-sizes 8,64",
            "--hemisphere-sizes 256,0",
            "--hemispheres 4 --bridges 5",
            "--hemispheres 4 --clusters 0",
            "--hemispheres 3 --layers 4",
        ):
            with self.subTest(case=choices), self.assertRaises(ValueError):
                live.model_settings(command(*choices.split()), None)

    def test_check_absolute_neuron_ids_and_membership(self):
        for options, first in (([], 256), (["--rgb"], 768), (["--coding", "on_off"], 512)):
            config = live.model_settings(
                command("--hemispheres", "4", "--clusters", "4", *options), None
            )
            header = {
                "hemispheres": {
                    "recipe": deepcopy(config["hemispheres"]),
                    "parts": members(config["seed"], [64] * 4, first),
                }
            }
            partitions.check_header(config, header)
            with self.assertRaises(ValueError):
                partitions.check_header(config, {})
            with self.assertRaises(ValueError):
                partitions.check_header({}, header)
            changed = deepcopy(header)
            changed["hemispheres"]["recipe"]["bridges"] = 0
            with self.assertRaises(ValueError):
                partitions.check_header(config, changed)
            header["hemispheres"]["parts"][1].reverse()
            with self.assertRaises(ValueError):
                partitions.check_header(config, header)


class DesktopReplay(TestCase):
    def test_all_layouts_and_snapshots_have_matching_fingerprints(self):
        trial = partition_replay
        with gzip.open(trial.REFERENCE) as stream:
            data = json.load(stream)
        self.assertEqual(data["screen"], trial.SCREEN_SHA256)
        self.assertEqual(data["restarts_after"], [7, 8, 13])
        self.assertEqual(trial.check(data), {"matched": 52, "same_observer_binary": True})
        rows = data["verified"]
        for size, profile, name in product((16, 64), ("cortical", "hippocampal"), trial.OPTIONS):
            entry = rows[f"{size}_{profile}_{name}"]
            self.assertEqual(entry["configuration"], trial.configuration(profile, name, size))
            self.assertEqual(entry["framework_revision"], REVISION)
            self.assertEqual(entry["windows"], 20)
            if name.startswith("fixed_"):
                self.assertEqual((entry["formed"], entry["pruned"]), (0, 0))
            else:
                self.assertGreater(min(entry["formed"], entry["pruned"]), 0)
            self.assertTrue(set(entry["pending_at_split"]) <= set(data["restarts_after"]))
            self.assertEqual(len(entry["copy_arrivals_after_split"]), 3)
            for kind in ("checkpoint_sha256", "trace_sha256"):
                self.assertRegex(entry[kind], r"^[0-9a-f]{64}$")
        # A recompiled executable may have a different fingerprint. The traces may not.
        data["observer"] = "0" * 64
        self.assertFalse(trial.check(data)["same_observer_binary"])
        rows["64_cortical_h4_layers"]["trace_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "traces"):
            trial.check(data)
