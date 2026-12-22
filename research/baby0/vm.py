"""Private offline QEMU instance. No connections to existing guests."""

import ctypes
import json
import os
import signal
import socket
import subprocess
import time
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import rig
from ndm_desktop.vm import ACTIONS, DIRECTIONS, HEIGHT, WIDTH, wait_for_boot

HERE = Path(__file__).resolve().parent
LAB = HERE.parent
QEMU = LAB.parents[1] / "VM/debian13/tools/usr/bin/qemu-system-x86_64"
FUNCTIONS = ("color", "count", "shape", "pattern", "light", "draw", "book", "erase",
             "write", "read", "post", "page")
HEADER = b"P6\n1280 800\n255\n"
ROOM_CURSOR = bytes((245, 248, 250))


def rendered_cursor_matches(screen, xy):
    """Check the painted cursor edges above and left of the tablet pointer."""
    x, y = xy
    if not (15 <= x < WIDTH and 15 <= y < HEIGHT):
        return False

    def marked(x, y):
        start = 3 * (y * WIDTH + x)
        return screen[start:start + 3] == ROOM_CURSOR

    return (marked(x - 14, y) and not marked(x - 15, y)
            and marked(x, y - 14) and not marked(x, y - 15))


def painted_cursor_guest_source(source=None):
    """Keep the rendered cursor while hiding the asynchronous system pointer."""
    if source is None:
        source = (HERE / "guest.py").read_text(encoding="utf-8")
    draw = '            self.area.connect("draw", self.draw)\n'
    poll = "        def poll(self):\n"
    require(source.count(draw) == source.count(poll) == 1, "unexpected guest cursor hooks")
    source = source.replace(draw, draw + '            self.area.connect("realize", self.hide_system_cursor)\n')
    return source.replace(poll, """        def hide_system_cursor(self, widget):
            window = widget.get_window()
            cursor = Gdk.Cursor.new_for_display(window.get_display(), Gdk.CursorType.BLANK_CURSOR)
            window.set_cursor(cursor)

""" + poll).encode("utf-8")


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def parent_guard():
    """Linux-only single-threaded supervisor. Do not orphan the private guest."""
    if ctypes.CDLL(None).prctl(1, signal.SIGTERM, 0, 0, 0) or os.getppid() == 1:
        os._exit(1)


def motion(xy, action):
    dx, dy = DIRECTIONS.get(action, (0, 0))
    x, y = xy[0] + dx, xy[1] + dy
    target = max(80, min(WIDTH - 81, x)), max(120, min(HEIGHT - 121, y))
    clipped = target != (x, y)
    return target, clipped, clipped and target == tuple(xy)


class Surface:
    def __init__(self, path, stream, link, xy):
        self.ppm = path / "screen.ppm"
        self.stream = stream
        self.link = link
        self.pending = b""
        self.device = rig.Device(stream, lambda _: None)
        self.xy = tuple(xy)
        self.verify_rendered_cursor = False

    def request(self, cmd, **args):
        return rig.request(self.stream, cmd, **args)

    def migrate(self, file, save):
        require(file.is_absolute() and (not file.exists() if save else file.is_file()), "snapshot path")
        if save:
            self.request("migrate-set-parameters", **{"max-bandwidth": 1073741824})
        self.request("migrate" if save else "migrate-incoming", uri="file:" + str(file))
        deadline = time.monotonic() + 180
        while time.monotonic() < deadline:
            status = self.request("query-migrate")
            if status.get("status") == "completed":
                return
            if status.get("status") in ("failed", "cancelled"):
                raise RuntimeError(status)
            time.sleep(0.1)
        raise TimeoutError("guest state transfer")

    def snapshot(self):
        self.request("screendump", filename=str(self.ppm))
        data = self.ppm.read_bytes()
        if len(data) != len(HEADER) + 3 * WIDTH * HEIGHT or not data.startswith(HEADER):
            return None
        rgb = data[len(HEADER):]
        stride = 3 * WIDTH
        edge = bytes((66, 192, 173))
        for y in (4, HEIGHT - 5):
            if rgb[y * stride:(y + 1) * stride] != edge * WIDTH:
                return None
        for x in (4, WIDTH - 5):
            if any(rgb[3 * x + c::stride] != bytes([value]) * HEIGHT for c, value in enumerate(edge)):
                return None
        return rgb

    def read(self):
        raw = self.snapshot()
        require(raw is not None, "lost active GTK surface")
        return raw

    def settled_frame(self):
        screen = self.read()
        for reads in range(2, 26 if self.verify_rendered_cursor else 10):
            time.sleep(0.020)
            sample = self.read()
            if sample == screen and (not self.verify_rendered_cursor
                                     or rendered_cursor_matches(sample, self.xy)):
                return screen, reads
            screen = sample
        raise RuntimeError("no stable response frame")

    def event(self):
        while b"\n" not in self.pending:
            data = self.link.recv(512)
            require(data and len(self.pending) < 512, "bad local channel")
            self.pending += data
        line, self.pending = self.pending.split(b"\n", 1)
        event = json.loads(line)
        require(isinstance(event, dict), "bad guest reply")
        return event

    def send_text(self, text):
        require(text.isascii() and text.isprintable() and 1 <= len(text) <= 48, "bad local text")
        self.read()
        self.link.sendall(b"+" + text.encode("ascii") + b"\n")
        require(self.event() == {"received": len(text)}, "guest text not confirmed")

    def act(self, action, actor):
        require(action in ACTIONS, "unsupported actuator")
        self.read()  # Fresh optical interlock after any delay in the model process.
        self.xy, clipped, blocked = motion(self.xy, action)
        event = {}
        if action in DIRECTIONS:
            x, y = self.xy
            self.device.move(round(x * 32767 / (WIDTH - 1)), round(y * 32767 / (HEIGHT - 1)),
                             actor, absolute=True)
        elif action == "click":
            self.device.click("left", actor)
            event = self.event()
            require(event.get("click") in FUNCTIONS and type(event.get("used")) is bool,
                    "button not delivered to room")
        elif action != "wait":
            self.device.tap([action], actor, seconds=0.012)
            event = self.event()
            require(event == {"key": action}, "key not delivered to room")
        return dict(xy=self.xy, clipped=clipped, blocked=blocked, event=event)

    def ready(self):
        self.link.sendall(b"?\n")
        require(self.event() == {"ready": 1}, "no room acknowledgment")


def guest_boot(path, guest_source):
    if guest_source is None:
        return HERE / "boot.sh"
    overlay = path / "guest-version"
    app = overlay / "NERVA_Modell/research/baby0"
    app.mkdir(parents=True)
    (overlay / "VM").symlink_to(LAB.parents[1] / "VM", target_is_directory=True)
    (app / "guest.py").write_bytes(guest_source)
    boot = app / "boot.sh"
    boot.symlink_to(HERE / "boot.sh")
    return boot


@contextmanager
def guest_directory():
    """Use the host temporary volume while retaining the private boot path."""
    with TemporaryDirectory(prefix="baby0-") as tmp:
        location = Path(tmp).resolve()
        boot_path = Path("/tmp") / location.name
        if boot_path == location:
            yield location
        else:
            boot_path.symlink_to(location, target_is_directory=True)
            try:
                yield boot_path
            finally:
                boot_path.unlink()


@contextmanager
def guest(folder, restore, xy, *, guest_source=None):
    with guest_directory() as path, (folder / "qemu.log").open("wb") as log:
        proc = subprocess.Popen(
            ["bash", guest_boot(path, guest_source), *(["--restore"] if restore else [])],
            cwd=path, stdin=subprocess.DEVNULL, stdout=log, stderr=log,
            env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", "PWD": str(path)}, start_new_session=True,
            preexec_fn=parent_guard,
        )
        try:
            wait_for_boot(proc, path, time.monotonic() + 120)
            with rig.session(path / "qmp.sock", timeout=120) as stream, socket.socket(socket.AF_UNIX) as link:
                link.settimeout(4)
                link.connect(str(path / "local.sock"))
                vm = Surface(path, stream, link, xy)
                disks = vm.request("query-block")
                require(len(disks) == 1 and disks[0]["inserted"]["ro"], "read-only ISO required")
                if restore:
                    vm.migrate(restore, save=False)
                vm.request("cont")
                stable = 0
                for _ in range(600):
                    time.sleep(0.2)
                    stable = stable + 1 if vm.snapshot() is not None else 0
                    if stable >= 10:
                        break
                else:
                    raise TimeoutError("no focused test surface")
                active, = [d for d in vm.request("query-mice") if d["current"]]
                require(active["absolute"], "tablet required")
                vm.ready()
                try:
                    yield vm
                finally:
                    vm.device.release()
        finally:
            if proc.poll() is None:
                try:
                    os.killpg(proc.pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
