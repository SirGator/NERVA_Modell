"""Single-owner offline QEMU lifecycle and bounded physical actions."""

import os
import socket
import subprocess
import time
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image

from observatory import rig

HERE = Path(__file__).resolve().parent
WIDTH, HEIGHT = 1280, 800
ISO = "99e40aa5a1602454f28042a1199852e90c283182f29ba3736cb4f3f0fe174dae"
DIRECTIONS = {"left": (-32, 0), "right": (32, 0), "up": (0, -32), "down": (0, 32)}
ACTIONS = (*DIRECTIONS, "a", "b", "click", "wait")


def perimeter(image):
    if image.size != (WIDTH, HEIGHT) or image.mode != "RGB":
        return False
    strips = [
        (0, 3, WIDTH, 5),
        (0, HEIGHT - 5, WIDTH, HEIGHT - 3),
        (3, 0, 5, HEIGHT),
        (WIDTH - 5, 0, WIDTH - 3, HEIGHT),
    ]
    guard = ((66, 66), (192, 192), (173, 173))
    return all(image.crop(box).getextrema() == guard for box in strips)


class Desktop:
    def __init__(self, path, stream, link):
        self.ppm = path / "screen.ppm"
        self.device = rig.Device(stream, lambda _: None)
        self.link = link
        self.xy = WIDTH // 2, HEIGHT // 2

    def snapshot(self):
        rig.request(self.device.stream, "screendump", filename=str(self.ppm))
        with Image.open(self.ppm) as image:
            if perimeter(image):
                return image.tobytes()
        return None

    def read(self):
        rgb = self.snapshot()
        if rgb is None:
            raise RuntimeError("test surface lost, inputs disabled")
        return rgb

    def act(self, action, origin):
        if action not in ACTIONS:
            raise ValueError("unapproved movement or key")
        if action == "wait":
            return
        self.read()  # Refresh guard immediately before sending physical input.
        if action in DIRECTIONS:
            dx, dy = DIRECTIONS[action]
            x = max(80, min(WIDTH - 81, self.xy[0] + dx))
            y = max(120, min(HEIGHT - 121, self.xy[1] + dy))
            self.device.move(
                round(x * 32767 / (WIDTH - 1)), round(y * 32767 / (HEIGHT - 1)), origin, absolute=True
            )
            self.xy = x, y
        elif action == "click":
            self.device.click("left", origin)
        else:
            self.device.tap([action], origin, seconds=0.025)

    def send_text(self, text):
        if not (text.isascii() and text.isprintable() and 1 <= len(text) <= 48):
            raise ValueError("use 1 to 48 printable ASCII characters")
        self.read()
        self.link.sendall(text.encode("ascii") + b"\n")

    def receive(self):
        try:
            data = self.link.recv(256)
        except BlockingIOError:
            return ""
        if not data or data.strip(b"ab"):
            raise RuntimeError("invalid guest byte or lost text device")
        return data.decode("ascii")


def wait_for_boot(proc, path, deadline):
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            raise RuntimeError("private QEMU failed, see qemu.log")
        if (path / "qmp.sock").is_socket() and (path / "local.sock").is_socket():
            return
        time.sleep(0.1)
    raise TimeoutError("no local control sockets")


@contextmanager
def guest(folder):
    with TemporaryDirectory(prefix="ndm-", dir="/tmp") as tmp, (folder / "qemu.log").open("xb") as log:
        path = Path(tmp)
        proc = subprocess.Popen(
            ["bash", HERE / "boot.sh"],
            cwd=path,
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=log,
            env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"},
            start_new_session=True,
        )
        try:
            deadline = time.monotonic() + 120
            wait_for_boot(proc, path, deadline)
            with (
                rig.session(path / "qmp.sock", timeout=10) as stream,
                socket.socket(socket.AF_UNIX) as link,
            ):
                disks = rig.request(stream, "query-block")
                if len(disks) != 1 or not disks[0]["inserted"]["ro"]:
                    raise RuntimeError("read-only ISO required")
                link.connect(str(path / "local.sock"))
                link.setblocking(False)
                desktop = Desktop(path, stream, link)
                ready = 0
                while time.monotonic() < deadline:
                    time.sleep(0.3)
                    ready = ready + 1 if desktop.snapshot() is not None else 0
                    if ready >= 6:
                        break
                else:
                    raise TimeoutError("no active full-screen test surface")
                (active,) = [d for d in rig.request(stream, "query-mice") if d["current"]]
                if not active["absolute"]:
                    raise RuntimeError("need a tablet to bound movement")
                try:
                    yield desktop
                finally:
                    desktop.device.release()
        finally:
            if proc.poll() is None:
                # The process is our own independent launcher or QEMU, never another VM.
                try:
                    os.killpg(proc.pid, 15)
                except ProcessLookupError:
                    pass
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
