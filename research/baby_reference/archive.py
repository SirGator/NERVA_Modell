"""Pin descriptors of one committed Baby-0 generation and copy only its verified prefix."""

import argparse
import hashlib
import json
import os
import stat
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory

from baby0.audit import audit

FILES = ("vm.bin", "model.ndm", "screen.rgb.gz")


def check(ok, issue):
    if not ok:
        raise ValueError(issue)


def read_file(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    src = os.fdopen(fd, "rb")
    if not stat.S_ISREG(os.fstat(fd).st_mode):
        src.close()
        raise ValueError("regular files only")
    return src


def packet(path):
    with read_file(path) as src:
        data = src.read(65537)
        check(len(data) <= 65536, "oversized metadata")
        return json.loads(data)


def private(folder):
    mode = folder.lstat()
    check(stat.S_ISDIR(mode.st_mode) and mode.st_uid == os.getuid() and not mode.st_mode & 0o077,
          "private directory required")


def flush(folder):
    fd = os.open(folder, os.O_DIRECTORY | os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def store(path, data):
    with path.open("xb") as file:
        file.write(json.dumps(data, sort_keys=True).encode() + b"\n")
        file.flush()
        os.fsync(file.fileno())


def copy_file(source, dest, length=None):
    """The growing source journal is never read past its committed offset."""
    checksum = hashlib.sha256()
    remaining = os.fstat(source.fileno()).st_size if length is None else length
    check(0 < remaining <= 8 * 1024**3, "unexpected size")
    with dest.open("xb") as dst:
        while remaining:
            chunk = source.read(min(remaining, 1024 * 1024))
            check(chunk, "incomplete source")
            remaining -= len(chunk)
            checksum.update(chunk)
            dst.write(chunk)
        dst.flush()
        os.fsync(dst.fileno())
    return checksum.hexdigest()


def layout(source, root):
    private(source)
    source = source.resolve(strict=True)
    check(not root.is_symlink(), "independent archive directory required")
    root = root.resolve()
    check(root != source and source not in root.parents, "output must be outside live data")
    root.mkdir(mode=0o700, exist_ok=True)
    private(root)
    return source, root


def capture(source, root, step):
    source, root = layout(source, root)
    final = root / str(step)
    check(not final.exists() and not final.is_symlink(), "reference already exists")
    with ExitStack() as stack:
        # Keep the opened inodes even if the live process later rotates a slot.
        pointer = stack.enter_context(read_file(source / "current.json"))
        state = json.load(pointer)
        pointer.seek(0)
        check(state["step"] == step, "different committed step")
        slot = state["slot"]
        check(slot in ("a", "b"), "invalid slot")
        private(source / slot)
        paths = ["manifest.json", "journal.jsonl", f"{slot}/pair.json",
                 *(f"{slot}/{name}" for name in FILES)]
        pinned = {name: stack.enter_context(read_file(source / name)) for name in paths}
        binary = stack.enter_context(read_file(source.parent / "ndm1"))
        check(packet(source / slot / "pair.json") == state, "slot rotated during acquisition")
        with TemporaryDirectory(prefix=".staging-", dir=root) as temp:
            path = Path(temp)
            (path / slot).mkdir(mode=0o700)
            copy_file(pointer, path / "current.json")
            for name in paths:
                value = copy_file(pinned[name], path / name,
                                  length=state["offset"] if name == "journal.jsonl" else None)
                if name == "journal.jsonl":
                    check(value == state["journal"], "prefix checksum")
            cfg = packet(path / "manifest.json")
            check(copy_file(binary, path / "ndm1") == cfg["environment"]["binary"], "host mismatch")
            (path / "ndm1").chmod(0o700)
            result = audit(path)
            check(result["steps"] == step and not result["uncommitted_bytes"], "incomplete audit")
            store(path / "audit.json", result)
            flush(path / slot)
            flush(path)
            path.rename(final)
            flush(root)
    return result


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("root", type=Path)
    parser.add_argument("step", type=int)
    args = parser.parse_args()
    print(json.dumps(capture(args.source, args.root, args.step), sort_keys=True))
