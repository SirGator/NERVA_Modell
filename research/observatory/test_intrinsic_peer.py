"""Audit compact measurements and reject invalid peer requests before stimulus I/O."""

import subprocess
from unittest import TestCase, skipUnless

from . import intrinsic_peer as peer
from . import intrinsic_profiles as profiles

MODELS = peer.RESEARCH / "target/intrinsic-pilot"


class PeerTests(TestCase):
    def test_equal_age_and_transfer_partition(self):
        data = peer.read(peer.RESULT)
        peer.verify(data)
        a, b = (data["recipients"][arm] for arm in "AB")
        self.assertEqual((peer.interaction(a), peer.interaction(b)), (32616, 28990))
        self.assertEqual(a["core"]["spikes"]["core"], 0)
        self.assertGreater(a["visual"]["spikes"]["core"], 0)
        a["between"]["contacts"][2] -= 1
        with self.assertRaisesRegex(ValueError, "overlapping"):
            peer.verify(data)

    def test_visual_profiles_repeat_the_original_intervention(self):
        data = peer.read(profiles.RESULT)
        profiles.verify(data)
        rows = data["rows"]["A"]
        self.assertEqual(rows["global"]["nonzero"], 0)
        self.assertGreater(rows["per_target"]["nonzero"], 0)
        rows["rotated"]["counts"][0][0] += 1
        with self.assertRaisesRegex(ValueError, "changed reference"):
            profiles.verify(data)

    def test_activity_does_not_determine_scores(self):
        data = peer.read(peer.RESULT)
        b = data["recipients"]["B"]
        self.assertLess(b["core"]["spikes"]["core"], b["active"]["spikes"]["core"])
        self.assertGreater(b["core"]["gain"]["delta"], 0)
        b["core"]["readouts"]["core_pattern"]["correct"] += 1
        with self.assertRaisesRegex(ValueError, "scores"):
            peer.verify(data)

    @skipUnless(
        peer.BINARY.is_file() and (MODELS / "38853/B/model.nvm").is_file(),
        "native peer checks require the separate build and local pilot",
    )
    def test_peer_mode_refuses_unmatched_models_before_images(self):
        request = {
            "checkpoint": str(MODELS / "38853/A/model.nvm"),
            "donor": str(MODELS / "38853/B/model.nvm"),
            "offset": peer.OFFSET,
            "matched_peer": True,
            "freeze_background": True,
            "feedback": [],
            "background": ["missing"] * 2,
            "images": ["missing"],
        }
        for change, error in (
            ({"matched_peer": False}, "wrong sensory model"),
            ({"matched_peer": False, "visual_controls": True}, "visual controls require"),
            ({"donor": request["checkpoint"]}, "mismatched source"),
            ({"donor": str(MODELS / "26853/B/model.nvm")}, "mismatched source"),
            ({"offset": 14853}, "mismatched source"),
            ({"donor": None}, "matched peer requires"),
            ({"freeze_background": False}, "matched peer requires"),
        ):
            with self.subTest(change=change):
                run = subprocess.run(
                    [peer.BINARY],
                    input=peer.journal.compact(request | change),
                    text=True,
                    capture_output=True,
                    check=False,
                )
                self.assertNotEqual(run.returncode, 0)
                self.assertIn(error, run.stderr)
