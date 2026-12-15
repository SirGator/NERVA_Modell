"""One request for one fresh physical frame."""

import json
import os
import select
import subprocess
import time
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from .vm import ACTIONS, HEIGHT, HERE, WIDTH

BIN = HERE.parent / "target/release/examples/ndm0"


def digest(data):
    return sha256(data).hexdigest()


def command(net, sensor, frozen=False):
    return ["--stream", str(net), str(sensor)] + (["frozen"] if frozen else [])


def exchange(proc, payload):
    if proc.poll() is not None:
        raise RuntimeError("model stopped")
    proc.stdin.write(json.dumps(payload).encode() + b"\n")
    proc.stdin.flush()
    until = time.monotonic() + 60
    record = bytearray()
    while len(record) < 1048576:
        if not select.select([proc.stdout], [], [], max(0, until - time.monotonic()))[0]:
            raise TimeoutError("model timeout")
        part = os.read(proc.stdout.fileno(), 65536)
        if not part:
            raise RuntimeError("model disconnected, see model.log")
        record.extend(part)
        if b"\n" in part:
            if record.count(10) != 1 or not record.endswith(b"\n"):
                raise ValueError("expected one response")
            result = json.loads(record)
            if not isinstance(result, dict):
                raise ValueError("expected JSON object")
            return result
    raise ValueError("oversized response")


class Model:
    def __init__(self, proc, frame):
        self.proc = proc
        self.frame = frame

    def step(self, raw):
        if len(raw) != WIDTH * HEIGHT * 3:
            raise ValueError("expected one contiguous RGB8 frame")
        self.frame.write_bytes(raw)
        answer = exchange(self.proc, {"width": WIDTH, "height": HEIGHT, "path": str(self.frame)})
        if answer.get("action") not in ACTIONS:
            raise ValueError("unapproved model response")
        return answer

    def save(self, path):
        if path.exists() or path.is_symlink():
            raise FileExistsError(path)
        reply = exchange(self.proc, {"save": str(path)})
        if reply.get("saved") is not True or not path.is_file():
            raise RuntimeError("no durable checkpoint")
        return digest(path.read_bytes())


@contextmanager
def connected(folder, args):
    with (
        TemporaryDirectory(prefix="ndm-model-", dir="/tmp") as tmp,
        (folder / "model.log").open("ab") as log,
    ):
        proc = subprocess.Popen(
            [BIN, *args],
            cwd=tmp,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=log,
            env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"},
        )
        try:
            yield Model(proc, Path(tmp) / "screen.rgb")
        finally:
            proc.stdin.close()
            try:
                status = proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
                raise
            finally:
                proc.stdout.close()
        if status:
            raise RuntimeError(f"model exited with {status}")
