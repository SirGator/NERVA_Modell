"""Audit the freeze, readout anchors and matched camera comparison."""

from unittest import TestCase
from unittest.mock import patch

from . import intrinsic_recovery_readout as experiment


class RecoveryReadoutTests(TestCase):
    def test_completed_probes_and_acute_block(self):
        data = experiment.read(experiment.RESULT)
        experiment.verify(data)
        records = data["records"]
        original = records["75053/G/interrupted"]
        preserved = records["75053/G/unpruned"]
        for key, observed in (("fixed", -4), ("refit", 13)):
            pair = experiment.info.paired_gain(preserved[key], original[key])
            self.assertEqual(pair["delta"], observed)
        block = records["75053/G/block_dark"]
        self.assertEqual(block["checkpoint"], preserved["checkpoint"])
        self.assertEqual(block["blocked_recurrent"], 1641)
        with (
            patch.dict(block, input=block["input"] ^ 1),
            self.assertRaisesRegex(ValueError, "unmatched test"),
        ):
            experiment.verify(data)
