"""H174. Build a private test reader with the original counters and signed deviations."""
import argparse
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from observatory import journal
from .audit import require
from . import lag_study, long_build, terminal_audit as k
from .hundred import sizes
from .hundred_controls import change


def generate(directory):
    files = lag_study.generate(directory/"H159")
    require(long_build.hashes(files) == k.read(directory/"H159/study.json")["sources"],
            "different previous-image reader")
    # Keep the contact structure, input, stimulation, counters and update unchanged.
    path = "hundred/dendrite.rs"
    src = change(files[path],"* (n * v - sx);","* (n * v - sx).signum();")
    files[path] = change(src,"-2 * X * X * GRID as i64","-2 * X * GRID as i64")
    return files


def build(root):
    require(not (root/"build.json").exists() and not (root/"signed").exists(), "preserve binary")
    files = generate(root.parent)
    with TemporaryDirectory(dir=root.parent) as work:
        tmp = Path(work)
        long_build.compile_models(tmp,files)
        require(sizes(tmp/"hold") == sizes(root.parent/"H171/hold"), "dimensions")
        shutil.copy2(tmp/"hold",root/"signed")
    journal.store(root/"build.json",dict(source=journal.fingerprint(Path(__file__)),
                  files=long_build.hashes(files),signed=journal.fingerprint(root/"signed")))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    build(cli.parse_args().archive.resolve())
