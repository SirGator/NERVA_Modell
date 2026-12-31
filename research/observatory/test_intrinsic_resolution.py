"""Audit timing controls and prevent an unmatched camera replay from being published."""

from unittest import TestCase
from unittest.mock import patch

from . import intrinsic_resolution as experiment


class ResolutionTests(TestCase):
    def test_published_camera_and_weight_history(self):
        data = experiment.read(experiment.RESULT)
        experiment.verify(data)
        first = data["stages"]["33025"]
        self.assertEqual(first["summary"]["hashes"]["C"], first["summary"]["hashes"]["Cfine"])
        responses = first["camera"]["Efine"]["responses"]
        with (
            patch.dict(responses["clamped"], all_different=[0, 0, 1]),
            self.assertRaisesRegex(ValueError, "unmatched camera input"),
        ):
            experiment.verify(data)
        votes = first["camera"]["Efine"]["votes"]
        with (
            patch.dict(votes["clamped"], repetition=[[0, 0]] * 24),
            self.assertRaisesRegex(ValueError, "incorrect paired count"),
        ):
            experiment.verify(data)
