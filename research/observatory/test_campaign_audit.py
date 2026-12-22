"""Check that desktop audit reports only certify verified continuations."""

import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from . import campaign_audit, continuous, journal


class CampaignAuditTests(unittest.TestCase):
    def test_reports_sealed_blocks_and_rejects_twin_divergence(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            source, campaign, output = (root / name for name in ("source", "campaign", "audit"))
            source.mkdir()
            campaign.mkdir()
            config = {"verify": True}
            state = {"config": config, "native": {"offset": 100, "sha256": "source"}}
            journal.store(source / "meta.json", state)
            journal.store(campaign / "campaign.json", {
                "source": str(source), "source_hash": journal.fingerprint(source / "meta.json"),
                "blocks": 2, "windows": 20,
            })
            first, second = (campaign / name for name in ("block-01", "block-02"))

            def seal(folder, parent, offset):
                folder.mkdir()
                journal.store(folder / "meta.json", {
                    "config": config, "completed": True, "observations": 20,
                    "parent": str(parent), "parent_hash": journal.fingerprint(parent / "meta.json"),
                    "native": {"offset": offset, "sha256": folder.name},
                    "journal_sha256": folder.name, "snapshot": folder.name,
                })

            seal(first, source, 120)

            def read_checkpoint(folder):
                return json.loads((folder / "meta.json").read_text())

            with (patch.object(continuous, "checkpoint", side_effect=read_checkpoint),
                  patch.object(campaign_audit.audit_task, "audit") as audit_devices,
                  patch.object(campaign_audit.exploration, "report", return_value={"intervals": []}),
                  contextlib.redirect_stdout(io.StringIO())):
                audit_devices.return_value = {"windows": 20, "twin_matches": 20}
                campaign_audit.audit(campaign, output)
                report = json.loads((output / "block-01.json").read_text())
                self.assertEqual(report["model_seconds"], 6)
                self.assertEqual(report["model"], first.name)
                self.assertFalse((output / "block-02.json").exists())

                seal(second, first, 140)
                audit_devices.side_effect = [
                    {"windows": 20, "twin_matches": 20}, {"windows": 20, "twin_matches": 19},
                ]
                with self.assertRaisesRegex(ValueError, "observer twin diverged in block 2"):
                    campaign_audit.audit(campaign, output)
                self.assertFalse((output / "block-02.json").exists())


if __name__ == "__main__":
    unittest.main()
