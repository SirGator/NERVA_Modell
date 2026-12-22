import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest


HERE = Path(__file__).resolve().parent


class DisplayAwakeTests(unittest.TestCase):
    def test_guest_hook_configures_three_idle_sources_in_the_target_root(self):
        with TemporaryDirectory() as work:
            target = Path(work)
            subprocess.run(
                ["sh", HERE / "display-awake.sh"],
                env=dict(os.environ, rootmnt=str(target)),
                check=True,
            )
            server = (target / "etc/X11/xorg.conf.d/90-nerva-idle.conf").read_text()
            for name in ("BlankTime", "StandbyTime", "SuspendTime", "OffTime"):
                self.assertIn(f'Option "{name}" "0"', server)
            autostart = target / "etc/xdg/autostart"
            for service in ("light-locker", "xfce4-power-manager"):
                self.assertIn("Hidden=true", (autostart / f"{service}.desktop").read_text())

    def test_guest_refuses_conflicting_initramfs_profiles_before_boot(self):
        result = subprocess.run(
            ["bash", HERE / "guest.sh", "missing.iso", "unused", "--social",
             "--keep-display-awake"],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("ordinary Debian initramfs hooks", result.stderr)
