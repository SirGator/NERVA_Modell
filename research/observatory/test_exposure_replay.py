from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from . import exposure_replay, journal


class ExposureReplayTests(unittest.TestCase):
    def test_reads_only_the_requested_verified_continuation(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            state_dir, branch = root / "state", root / "branch"
            state_dir.mkdir()
            branch.mkdir()
            config = dict(seed=54, coding="poisson")
            model = state_dir / "model.nvm"
            model.write_bytes(b"saved state")
            rows = [
                dict(i=0, sent=["f7"]),
                dict(i=1, start=100001, executed=["f7"], sent=[]),
                dict(i=2, start=150001, executed=[], sent=[]),
            ]
            lines = [journal.compact(row) + "\n" for row in rows]
            log = branch / "journal.jsonl"
            log.write_text("".join(lines) + '{"i":3')
            common = dict(config=config, mode="desktop-peak", binary="recorded binary")
            journal.store(branch / "meta.json", common)
            state = dict(common, model=journal.fingerprint(model), branch=str(branch),
                         verified_windows=1, offset=2, last_sent=["f7"], last_blocked_motion=None,
                         prefix_sha256=sha256(lines[0].encode()).hexdigest())
            journal.store(state_dir / "report.json", state)
            _, saved, archive, selected = exposure_replay.load_plan(state_dir, windows=2)
            self.assertEqual((saved, archive, selected), (model, branch, rows[1:]))
            with self.assertRaisesRegex(ValueError, "does not continue"):
                exposure_replay.load_plan(state_dir, windows=3)
            log.write_text(lines[0].replace("f7", "f8") + "".join(lines[1:]))
            with self.assertRaisesRegex(ValueError, "does not continue"):
                exposure_replay.load_plan(state_dir, windows=2)
