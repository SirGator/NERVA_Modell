"""Independent policy, replay and archive consistency checks."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from . import intrinsic_evidence as evidence
from . import intrinsic_followup as followup
from . import intrinsic_line as replay
from . import journal
from .line_history import read


class LearningTests(TestCase):
    def test_interventions_change_only_declared_switches(self):
        for arm in replay.ARMS + ("Esym",):
            info = {
                "next": 1,
                "framework": replay.FRAMEWORK,
                "development": arm in ("G", "H", "intact"),
                "rate": 2_000_000 if arm == "B" else None,
                "pair": arm in ("A", "B", "intact"),
                "structure": {"release": 0 if arm in ("intact", "Cplain") else 1024},
            }
            replay.verify_start(info, arm, 0)
            for flag in ("pair", "development"):
                with self.assertRaises(ValueError):
                    replay.verify_start(info | {flag: not info[flag]}, arm, 0)
            with self.assertRaises(ValueError):
                replay.verify_start(info, arm, 1)

    def test_fresh_branches_must_receive_identical_impulses(self):
        row = {"events": [1, 99], "start": 1, "end": 50000, "copies": 2, "pulses": 1}
        for change in ({"events": [1, 100]}, {"start": 2}, {"copies": 3}, {"pulses": 2}):
            with self.assertRaisesRegex(ValueError, "unmatched"):
                replay.fresh_commands({"intact": row, "E": row | change}, None, 0)

    def test_rejects_writes_within_archive(self):
        with TemporaryDirectory() as work:
            for opts in ({}, {"seed": 1}, {"symmetric": True}):
                with self.assertRaises(ValueError):
                    replay.run(Path(work), Path(work) / "child", **opts)

    def test_followup_requires_exact_executable_and_repeated_panel(self):
        with (
            TemporaryDirectory() as work,
            patch.object(replay, "run") as resume,
            patch.object(followup.intrinsic_information, "run") as probe,
        ):
            output = Path(work) / "out"
            root = Path(work) / "archive"
            folder = output / "14853"
            folder.mkdir(parents=True)
            binary = output / "original"
            binary.write_bytes(b"first")
            journal.store(
                folder / "summary.json",
                {
                    "seed": None,
                    "binary": journal.fingerprint(binary),
                    "hashes": {"intact": "reference"},
                    "expected": "reference",
                },
            )
            followup.follow(root, output, binary)
            self.assertEqual([x.kwargs["segments"] for x in resume.call_args_list], [3, 6])
            self.assertEqual([x.kwargs["offset"] for x in probe.call_args_list], [38853, 74853])
            binary.write_bytes(b"second")
            with self.assertRaises(ValueError):
                followup.follow(root, output, binary)

    def test_reject_lesions_of_another_model_or_changed_first_window(self):
        data = read(evidence.ARCHIVE)
        lesion = data["lesions"]["33024"]
        with (
            patch.dict(lesion["hashes"], E="wrong"),
            self.assertRaisesRegex(ValueError, "provenance"),
        ):
            evidence.verify(data)
        case = lesion["groups"][0]["tail"]["singles"][0]["trial"]
        case["persistent"]["old"]["core"]["first"] += 1
        with self.assertRaisesRegex(ValueError, "first windows"):
            evidence.verify(data)

    def test_frozen_archive_and_drift_checks(self):
        data = read(evidence.ARCHIVE)
        evidence.verify(data)
        for key in ("visual_signed", "visual_bounds", "visual_roundoff"):
            row = data["33025"]["drift"]["summary"]["blocks"][0]["arms"]["E"]
            saved = row[key]
            row[key] = saved + 1
            with self.assertRaisesRegex(ValueError, "unexplained"):
                evidence.verify(data)
            row[key] = saved
        data["33026"]["drift"]["summary"]["branches"]["F"] = "different"
        with self.assertRaisesRegex(ValueError, "non-identical repeat"):
            evidence.verify(data)
