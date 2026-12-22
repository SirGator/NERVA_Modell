"""A durable two-slot cut of the stopped VM, network and committed journal prefix."""

import fcntl
import gzip
import hashlib
import json
import os
import shutil
import stat
import subprocess
import time
from contextlib import contextmanager, suppress
from pathlib import Path
from tempfile import TemporaryDirectory

from ndm_desktop.model import Model, digest, exchange
from ndm_desktop.vm import ISO

from .vm import HERE, LAB, QEMU, painted_cursor_guest_source, parent_guard, rendered_cursor_matches, require

MAX_BYTES = 2 * 1024**3
MAX_RECORD_BYTES = 2048


def binary():
    return Path(os.environ.get("BABY0_BINARY", LAB / "target/release/examples/ndm1")).resolve(strict=True)


def fingerprint(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def environment(*, painted_cursor_only=False, guest_source=None):
    if guest_source is None and painted_cursor_only:
        guest_source = painted_cursor_guest_source()
    guest_hash = (fingerprint(HERE / "guest.py") if guest_source is None
                  else hashlib.sha256(guest_source).hexdigest())
    return {
        "binary": fingerprint(binary()), "qemu": fingerprint(QEMU), "iso": ISO,
        "guest": guest_hash, "boot": fingerprint(HERE / "boot.sh"),
    }


def sync(directory):
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def atomic(path, content, durable=False):
    if not isinstance(content, bytes):
        content = json.dumps(content, sort_keys=True).encode() + b"\n"
    pending = path.with_suffix(path.suffix + ".next")
    if pending.exists():
        require(pending.is_file() and not pending.is_symlink(), "invalid staging file")
        pending.unlink()
    with pending.open("xb") as f:
        f.write(content)
        if durable:
            f.flush()
            os.fsync(f.fileno())
    pending.replace(path)
    if durable:
        sync(path.parent)


def load(path):
    require(not path.is_symlink() and path.is_file(), "invalid state file")
    return json.loads(path.read_bytes())


def safe_folder(folder):
    mode = folder.lstat()
    require(stat.S_ISDIR(mode.st_mode) and mode.st_uid == os.getuid() and not mode.st_mode & 0o077,
            "state requires an owned, private directory")


@contextmanager
def locked(folder, resume):
    if not resume:
        folder.mkdir(parents=True, mode=0o700)
    safe_folder(folder)
    fd = os.open(folder / "run.lock", os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "rb+") as f:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


@contextmanager
def organism(folder, cfg, resume):
    args = (["--resume", resume] if resume else
            ["--stream", str(cfg["seed"]), str(cfg["sensor"]), cfg["arm"]])
    with TemporaryDirectory(prefix="baby0-model-") as tmp, (folder / "model.log").open("wb") as err:
        proc = subprocess.Popen([binary(), *args], cwd=tmp, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                preexec_fn=parent_guard, stderr=err, start_new_session=True,
                                env={"LANG": "C.UTF-8", "PATH": "/usr/bin:/bin"})
        try:
            model = Model(proc, Path(tmp) / "screen.rgb")
            if resume:
                require(model.save(Path(tmp) / "roundtrip.ndm") == fingerprint(resume),
                        "model restore not byte exact")
            yield model
        finally:
            with suppress(BrokenPipeError):
                proc.stdin.close()
            try:
                status = proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
                raise
            finally:
                proc.stdout.close()
        require(status == 0, "model process failed")


def detach(model):
    require(exchange(model.proc, {"detach": True}) == {"detached": True}, "pending copy not cleared")


def verify(folder):
    header = load(folder / "current.json")
    require(header["slot"] in ("a", "b"), "slot")
    directory = folder / header["slot"]
    safe_folder(directory)
    state = load(directory / "pair.json")
    require(state == header, "incomplete checkpoint")
    for name in ("model.ndm", "vm.bin", "screen.rgb.gz"):
        path = directory / name
        require(not path.is_symlink() and fingerprint(path) == state["files"][name], "state digest " + name)
    require(fingerprint(folder / "manifest.json") == state["manifest"], "manifest mismatch")
    return directory, state


class Journal:
    def __init__(self, path, stream, saved, *, max_bytes=MAX_BYTES):
        self.path = path
        self.max_bytes = max_bytes
        self.stream = stream
        self.hash = hashlib.sha256()
        self.start = time.monotonic_ns() // 1000 - saved.get("us", 0)
        if saved:
            remaining = saved["offset"]
            require(0 <= remaining <= self.max_bytes, "journal bounds")
            while remaining:
                chunk = stream.read(min(remaining, 1024 * 1024))
                require(chunk, "journal shortened")
                self.hash.update(chunk)
                remaining -= len(chunk)
            require(self.hash.hexdigest() == saved["journal"], "damaged committed journal")
            if os.fstat(stream.fileno()).st_size > stream.tell():
                # Keep the latest uncommitted suffix separately. Never score it twice.
                with (path / "interrupted.jsonl").open("wb") as archive:
                    shutil.copyfileobj(stream, archive)
                stream.seek(saved["offset"])
                stream.truncate()

    def us(self):
        return time.monotonic_ns() // 1000 - self.start

    def append(self, kind, **fields):
        record = {"kind": kind, "us": self.us(), **fields}
        data = json.dumps(record, separators=(",", ":"), allow_nan=False).encode() + b"\n"
        require(len(data) <= MAX_RECORD_BYTES and self.stream.tell() + len(data) <= self.max_bytes, "journal limit")
        self.stream.write(data)
        self.stream.flush()
        self.hash.update(data)
        return record


def checkpoint(folder, log, vm, model, state, screen, cfg, *, guest_source=None):
    require(environment(painted_cursor_only=cfg.get("painted_cursor_only", False), guest_source=guest_source)
            == cfg["environment"], "binary or guest changed")
    slot = "a" if state.get("slot") != "a" else "b"
    directory = folder / slot
    directory.mkdir(mode=0o700, exist_ok=True)
    safe_folder(directory)
    for name in ("model.ndm", "vm.bin", "screen.rgb.gz", "pair.json"):
        path = directory / name
        if path.exists():
            require(not path.is_symlink() and path.is_file(), "unexpected checkpoint file")
            path.unlink()
    require(shutil.disk_usage(directory).free > 5 * 1024**3, "insufficient checkpoint space")
    # Commit the image actually present while stopped. An asynchronous desktop may
    # continue rendering between the paired trial readout and this boundary.
    time.sleep(0.10)
    vm.request("stop")
    try:
        frozen = vm.read()
        if cfg.get("verify_rendered_cursor"):
            require(rendered_cursor_matches(frozen, state["xy"]), "stopped image has a different cursor")
        if frozen != screen:
            log.append("settled", step=state["step"], rgb=digest(screen), after=digest(frozen))
        screen = frozen
        model_key = model.save(directory / "model.ndm")
        atomic(directory / "screen.rgb.gz", gzip.compress(screen, compresslevel=2, mtime=0), durable=True)
        vm.migrate(directory / "vm.bin", save=True)
        with (directory / "vm.bin").open("rb") as src:
            os.fsync(src.fileno())
            guest_key = hashlib.file_digest(src, "sha256").hexdigest()
        row = log.append("checkpoint", step=state["step"], slot=slot, model=model_key,
                         guest=guest_key, after=digest(screen))
        os.fsync(log.stream.fileno())
        snapshot = dict(state, slot=slot, us=row["us"], offset=log.stream.tell(), after=row["after"],
                        journal=log.hash.hexdigest(), manifest=fingerprint(folder / "manifest.json"),
                        files={"model.ndm": model_key, "vm.bin": guest_key,
                               "screen.rgb.gz": fingerprint(directory / "screen.rgb.gz")})
        atomic(directory / "pair.json", snapshot, durable=True)
        atomic(folder / "current.json", snapshot, durable=True)
        state["slot"] = slot
        return screen
    finally:
        vm.request("cont")
