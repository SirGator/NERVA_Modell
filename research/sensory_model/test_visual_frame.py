"""Cross-check the guest anchor, paired decisions and corruption checks."""

from copy import deepcopy
from itertools import product
from lzma import compress
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from . import audit_visual_frame as audit
from . import visual_frame as study
from . import visual_guest as guest


class NativeFrame(TestCase):
    def test_schedule_includes_all_new_models_and_two_old_controls(self):
        old = list(product((42,), ("clusters",), ("auto", "carry")))
        new = list(product(audit.SEEDS, audit.LAYOUTS, ("auto", "carry")))
        self.assertEqual(list(study.tasks()), old + new)
        self.assertEqual(len(new), 192)
        self.assertEqual(len(study.stimulus()), 640 * 400 * 3 + 15)

    def test_require_the_original_image_even_for_offline_analysis(self):
        with TemporaryDirectory() as work:
            path = Path(work) / "alternate.xz"
            original = study.stimulus()
            path.write_bytes(compress(original[:-1] + bytes([original[-1] ^ 1])))
            with patch.object(study, "IMAGE", path), self.assertRaisesRegex(ValueError, "screen"):
                next(study.read(study.ARCHIVE))

    def test_decision_needs_equal_requested_changes_and_visible_end_weight(self):
        frame = {"input": 5, "core": [], "motor": [], "keys": []}
        x = {
            "config": {},
            "frame": frame,
            "learning": {"delayed": [{"id": 2, "requests": 3, "requested": [1e-8, 0.0]}]},
        }
        a = {
            "counts": {"requests": 3, "changes": 0},
            "gross": {"clipped": 0.0},
            "max_balance_error": 0.0,
            "contacts_net_changed": 0,
        }
        b = a | {"contacts_net_changed": 1, "counts": {"changes": 1, "requests": 3}}
        self.assertEqual(audit.contrast(x, x, a, b)["complete_loss"], 1)
        for kwargs in (
            {"gross": {"clipped": 1e-8}},
            {"max_balance_error": 1e-9},
            {"counts": {"requests": 0, "changes": 0}},
            {"counts": {"requests": 3, "changes": 1}},
        ):
            self.assertEqual(audit.contrast(x, x, a | kwargs, b)["complete_loss"], 0)
        self.assertEqual(audit.contrast(x, x, a, a)["complete_loss"], 0)
        y = deepcopy(x)
        y["learning"]["delayed"][0]["id"] = 3
        self.assertEqual(audit.contrast(x, y, a, b)["complete_loss"], 0)
        y["frame"]["input"] = 3
        with self.assertRaises(ValueError):
            audit.contrast(x, y, a, b)

    def test_check_guest_and_every_recorded_spike(self):
        sample = next(study.read(study.ARCHIVE))["model"]
        source = guest.read(guest.ARCHIVE)["auto"]
        audit.check_anchor(sample, source)
        for case in (
            "graph",
            "time",
            "cell",
            "duplicate",
            "key",
            "learning",
            "sign",
            "clock",
            "mode",
        ):
            bad = deepcopy(sample)
            f = bad["frame"]
            if case == "graph":
                bad["connections"]["outgoing"][0] += 1
            elif case == "time":
                f["motor"][0][1] = 50001
            elif case == "cell":
                f["core"][0][0] = 200
            elif case == "duplicate":
                f["core"].append(f["core"][0])
            elif case == "key":
                f["keys"] = ["a"]
            elif case == "learning":
                bad["learning"]["end_us"] += 1
            elif case == "sign":
                bad["learning"]["delayed"][0]["requested"][0] = -0.1
            elif case == "clock":
                f["start_us"] = 5
            else:
                bad["weight_update_mode"] = "Accumulated"
            with self.subTest(case=case), self.assertRaises(ValueError):
                audit.validate(bad, 42, "clusters", "auto", source["keyboard"])
        sample["frame"]["core"].pop()
        with self.assertRaisesRegex(ValueError, "QEMU"):
            audit.check_anchor(sample, source)

    def test_full_archive_is_paired_by_initialization(self):
        result = audit.evaluate(study.read(study.ARCHIVE))
        self.assertEqual(len(result["starts"]), 24)
        self.assertEqual(result["guest"]["requests_direct"], 408656)
        self.assertEqual(result["guest"]["changes_accumulated"], 108)
        self.assertEqual(result["guest"]["complete_loss"], 1)
        self.assertEqual(result["decisions"], {"spatial": True, "clusters": True})
        for k, values in result["totals"].items():
            self.assertEqual(values["complete_loss"], 22 if k == "clusters" else 23)
            self.assertEqual(values["same_requests"], 24)
            self.assertEqual(values["no_request"], 1)
            self.assertEqual(result["starts"]["31804"][k]["no_request"], 1)
            for name in ("direct_changed", "core_diff", "motor_diff", "keys_diff"):
                self.assertEqual(values[name], 0)
            self.assertEqual(
                values["complete_loss"],
                sum(v[k]["complete_loss"] for v in result["starts"].values()),
            )
            self.assertLessEqual(values["complete_loss"], values["carry_changed"])
            self.assertLessEqual(
                values["no_request"] + values["complete_loss"] + values["direct_changed"], 24
            )
        exception = result["starts"]["31814"]["clusters"]
        self.assertEqual(exception["requests_direct"], 307111)
        self.assertEqual(exception["changes_accumulated"], 0)
        self.assertEqual(exception["complete_loss"], 0)
