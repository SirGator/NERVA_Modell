"""Embedded in the disposable GTK guest only. No shell, text entry or host keymap."""

import hashlib
from pathlib import Path
import subprocess


class Layout:
    """Save both complete key rows on first use; the switch has only two states."""

    def __init__(self):
        if (Path(__file__).resolve() != Path("/opt/ndm/guest.py") or
                not Path("/dev/virtio-ports/org.nerva.ndm").is_char_device()):
            raise RuntimeError("guest environment required")
        self.base, self.original = self.query()
        if [self.base[k][0] for k in (38, 56)] != ["a", "b"]:
            raise RuntimeError("unrecognized base keyboard")

    @staticmethod
    def query():
        raw = subprocess.check_output(["/usr/bin/xmodmap", "-pke"], timeout=1.5)
        rows = {}
        for line in raw.decode("ascii").splitlines():
            left, separator, right = line.partition("=")
            if separator and left.split() in (["keycode", "38"], ["keycode", "56"]):
                rows[int(left.split()[1])] = right.split()
        if set(rows) != {38, 56}:
            raise RuntimeError("missing keycodes")
        return rows, hashlib.sha256(raw).hexdigest()

    def select(self, swap):
        a, b = (56, 38) if swap else (38, 56)
        wanted = {38: self.base[a], 56: self.base[b]}
        current, _ = self.query()
        if current != wanted:
            subprocess.run(["/usr/bin/xmodmap",
                            "-e", "keycode 38 = " + " ".join(wanted[38]),
                            "-e", "keycode 56 = " + " ".join(wanted[56])],
                           check=True, timeout=1.5)
        actual, digest = self.query()
        return {"layout": [actual[k][0] for k in (38, 56)],
                "matching_rows": actual == wanted,
                "digest": digest, "original": self.original}
