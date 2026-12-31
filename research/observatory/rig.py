"""Keyboard, pointer and continuous capture for a disposable local QEMU guest."""
from contextlib import contextmanager
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "gui-pilot"))
from pilot_qmp import request, session


DESKTOP_QMP_TIMEOUT = 1800
ABS_HANDLER_MISSING = "Input handler not found for event type abs"

def snapshot(stream, save=False, name="desktop"):
    if not name.isidentifier():
        raise ValueError("invalid snapshot identifier")
    request(stream, "stop")
    command = ("savevm " if save else "loadvm ") + name
    try:
        output = request(stream, "human-monitor-command", **{"command-line": command})
    except TimeoutError:
        # The monitor command may still be writing. The timed-out stream
        # cannot establish whether the guest can be safely resumed.
        raise
    except Exception:
        request(stream, "cont")
        raise
    request(stream, "cont")
    if output.strip():
        raise RuntimeError(output)


def now():
    return time.monotonic_ns() // 1000


class Device:
    def __init__(self, stream, log):
        self.stream = stream
        self.log = log
        self.held = []
        self.buttons = set()
        self.pointer = None

    def configure_pointer(self, saved=None):
        """Integrate direction channels for a tablet without inspecting guest content."""
        devices = request(self.stream, "query-mice")
        current, = [d for d in devices if d["current"]]
        if current["absolute"]:
            self.pointer = list(saved) if saved is not None else [16384, 16384]
        elif saved is not None:
            raise RuntimeError("pointer device changed since checkpoint")

    def direction(self, dx, dy, origin):
        if self.pointer is None:
            self.move(30*dx, 30*dy, origin)
            return False
        # One step is 1/32 of the screen extent on either axis.
        target = [min(32767, max(0, p + 1024*d))
                  for p, d in zip(self.pointer, (dx, dy))]
        self.move(*target, origin, absolute=True)
        blocked = target == self.pointer
        self.pointer = target
        return blocked

    def send(self, events):
        if events:
            request(self.stream, "input-send-event", events=events)

    def set_keys(self, keys, origin):
        keys = list(dict.fromkeys(keys))
        events = []
        for down, previous, desired in ((False, keys, reversed(self.held)), (True, self.held, keys)):
            for code in desired:
                if code not in previous:
                    events.append(dict(type="key", data=dict(down=down, key=dict(type="qcode", data=code))))
        self.send(events)
        self.held = keys
        self.log(dict(t=now(), origin=origin, type="keys", values=keys))

    def tap(self, keys, origin="extern", seconds=0.055):
        self.set_keys(keys, origin)
        try:
            time.sleep(seconds)
        finally:
            self.set_keys([], origin)

    def move(self, x, y, origin, absolute=False):
        if absolute and not (0 <= x <= 32767 and 0 <= y <= 32767):
            raise ValueError("absolute coordinates outside QEMU range")
        mode = "abs" if absolute else "rel"
        events = [dict(type=mode, data=dict(axis=k, value=v)) for k, v in (("x", x), ("y", y))]
        deadline = time.monotonic() + 1.0
        for attempt in range(21):
            try:
                self.send(events)
                break
            except RuntimeError as error:
                # Retry only a rejected tablet position. A timeout or disconnect
                # gives no assurance that QEMU did not already apply the input.
                reply = error.args[0] if error.args else None
                if (not absolute or not isinstance(reply, dict)
                        or reply.get("desc") != ABS_HANDLER_MISSING or attempt == 20):
                    raise
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise
                time.sleep(min(0.05, remaining))
                if time.monotonic() > deadline:
                    raise
        self.log(dict(t=now(), origin=origin, type=mode, values=[x, y]))

    def button(self, code, down, origin):
        if code not in ("left", "right", "middle", "wheel-up", "wheel-down"):
            raise ValueError("unknown button")
        self.send([dict(type="btn", data=dict(button=code, down=down))])
        if down:
            self.buttons.add(code)
        else:
            self.buttons.discard(code)
        self.log(dict(t=now(), origin=origin, type="button", values=[code, down]))

    def click(self, code, origin):
        self.button(code, True, origin)
        self.button(code, False, origin)

    def release(self):
        if self.held:
            self.set_keys([], "extern")
        for code in list(self.buttons):
            self.button(code, False, "extern")

    def launch(self, name):
        """External setup only. Paused model, no action copies for the launcher."""
        if not name.isalnum() or not name.isascii() or not name.islower():
            raise ValueError("expected an application name")
        self.release()
        self.tap(["alt", "f2"])
        time.sleep(0.65)
        self.tap(["ctrl", "a"])
        for c in name:
            self.tap([c], seconds=0.04)
            time.sleep(0.04)
        # Xfce indexes launch results asynchronously after the last key.
        time.sleep(0.65)
        self.tap(["ret"])
        time.sleep(1.2)


class Recorder:
    """Independent QMP connection. Log exact acquisition times and repeated frames."""
    def __init__(self, state, folder, fps=10):
        self.socket = state / "record.sock"
        self.folder = folder
        self.fps = fps
        self.ready = threading.Event()
        self.stop = threading.Event()
        self.error = None
        self.thread = threading.Thread(target=self.worker)

    def worker(self):
        try:
            self.record()
        except BaseException as e:
            self.error = e
            self.ready.set()

    def record(self):
        # A QEMU snapshot can block both QMP sockets while its stopped
        # display stays unchanged. Use the same timeout as the controller.
        with session(self.socket, timeout=DESKTOP_QMP_TIMEOUT) as stream, tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "screen.ppm"
            command = ["ffmpeg", "-nostdin", "-loglevel", "error", "-n", "-f", "image2pipe",
                       "-framerate", str(self.fps), "-vcodec", "ppm", "-i", "pipe:0",
                       "-c:v", "libx264", "-threads", "2", "-preset", "veryfast", "-crf", "16",
                       "-pix_fmt", "yuv420p", "-g", str(2 * self.fps), "-flush_packets", "1",
                       "-movflags", "+empty_moov+frag_keyframe+default_base_moof", self.folder / "guest.mp4"]
            with (self.folder / "clock.jsonl").open("x") as log, subprocess.Popen(
                    command, stdin=subprocess.PIPE) as encoder:
                start = now()
                self.start = start
                previous = None
                index = 0
                try:
                    while not self.stop.is_set():
                        delay = index / self.fps - (now() - start) / 1e6
                        if delay > 0 and self.stop.wait(delay):
                            break
                        request(stream, "screendump", filename=str(path))
                        t = now()
                        target = max(index, (t - start) * self.fps // 1_000_000) if index else 0
                        for _ in range(index, target):
                            encoder.stdin.write(previous)
                        previous = path.read_bytes()
                        encoder.stdin.write(previous)
                        print(json.dumps(dict(frame=target, captured=t, start=start,
                                              repeated=target-index, fps=self.fps)), file=log, flush=True)
                        index = target + 1
                        self.ready.set()
                finally:
                    encoder.stdin.close()
                if encoder.wait() or not index:
                    raise RuntimeError("guest recording failed")

    def check(self):
        if self.error is not None:
            raise self.error

    @contextmanager
    def capture(self):
        self.thread.start()
        try:
            if not self.ready.wait(15):
                raise TimeoutError("camera did not start")
            self.check()
            yield self
        finally:
            self.stop.set()
            self.thread.join()
            self.check()
