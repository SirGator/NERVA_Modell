"""Physical reader appearance variants. Only the GTK drawing function differs."""

import argparse
import importlib.util
import json
import shutil
import traceback
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from hashlib import sha256
from itertools import product
from multiprocessing import get_context
from pathlib import Path
from tempfile import TemporaryDirectory

from baby0.state import fingerprint
from baby0.vm import QEMU, require
from neural_scaling import runner

from ..affordance_lab import capture as fixture
from ..affordance_lab import lab

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
OUT = HERE / "results"
ARCHIVE = OUT / "observations.json.gz"
VARIANTS = ("palette", "shift")
STATE_TABLE = fixture.RESULTS / "states.csv"
DX, DY = 32, 20
PALETTE = (
    ('"DejaVu Sans"', '"DejaVu Serif"'),
    ("ink(green)", "ink((66, 192, 173))"),  # launcher focus marker is invariant
    ("(17, 34, 41), (66, 192, 173)", "(44, 36, 64), (240, 192, 94)"),
    ("(247, 241, 220), (172, 194, 198)", "(249, 239, 221), (210, 201, 223)"),
    ("(33, 56, 65)", "(62, 55, 83)"),
    ("(36, 119, 111)", "(145, 78, 40)"),
)


def guest_source(variant):
    require(variant in VARIANTS, "unsupported drawing variant")
    base = (fixture.HERE / "guest.py").read_text()
    prefix, marker, drawing = base.partition("        def draw(self, _, ctx):")
    require(marker and drawing, "missing GTK renderer")
    edits = PALETTE if variant == "palette" else (
        ("            selected = s.entries[s.cursor]",
         f"            ctx.translate({DX}, {DY})\n            selected = s.entries[s.cursor]"),
    )
    for old, new in edits:
        require(drawing.count(old) == 1, "unexpected drawing implementation")
        drawing = drawing.replace(old, new)
    result = prefix + marker + drawing
    compile(result, "guest.py", "exec")
    return result


@contextmanager
def guest(folder, variant):
    """Use one unmodified read-only ISO launcher per appearance."""
    with TemporaryDirectory(prefix="reader-appearance-", dir="/tmp") as work:
        root = Path(work)
        stage = root / "model/research/baby0"
        stage.mkdir(parents=True)
        (root / "VM").mkdir()
        (root / "VM/debian13").symlink_to(LAB.parents[1] / "VM/debian13", target_is_directory=True)
        for file in ("boot.sh", "vm.py"):
            shutil.copyfile(LAB / "baby0" / file, stage / file)
        (stage / "guest.py").write_text(guest_source(variant))
        spec = importlib.util.spec_from_file_location("reader_guest", stage / "vm.py")
        private = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(private)
        require(private.QEMU.resolve(strict=True) == QEMU.resolve(strict=True), "wrong launcher")
        with private.guest(folder, None, lab.desktop.ORIGIN) as vm:
            yield vm


def collect(root, variant):
    folder = root / variant
    frames = folder / "frames"
    frames.mkdir(mode=0o700, parents=True)
    records, error = [], None
    with (folder / "journal.jsonl").open("x", encoding="utf-8") as file:
        try:
            with guest(folder, variant) as vm:
                before = lab.room.capture.Image.save(frames, lab.room.capture.stable(vm))
                for phase, index, action in fixture.schedule("reference"):
                    before, row = lab.measure(vm, frames, before, action)
                    record = {"phase": phase, "index": index, **row}
                    records.append(record)
                    print(json.dumps(record, sort_keys=True), file=file, flush=True)
                    if phase == "test" and index % 20 == 0:
                        print(variant, "test", index, flush=True)
        except Exception as exc:
            (folder / "failure.log").write_text(traceback.format_exc())
            error = type(exc).__name__
            print(variant, "failure", error, flush=True)
    return {"arm": "reference", "variant": variant, "failure": error, "records": records,
            **fixture.sensors(frames, records)}


def sources():
    files = (HERE / "PLAN.md", Path(__file__), fixture.ARCHIVE, STATE_TABLE,
             fixture.HERE / "analysis.py")
    return fixture.sources() | {str(p.relative_to(LAB)): fingerprint(p) for p in files}


def metadata():
    meta = fixture.metadata()
    reference = runner.load(fixture.ARCHIVE)
    require(all(meta[k] == reference[k] for k in ("iso", "qemu", "sensor", "phasic", "threshold")),
            "different hardware or sensor chain")
    return {**{k: v for k, v in meta.items() if k != "seed"}, "sources": sources(),
            "renderer": {v: sha256(guest_source(v).encode()).hexdigest() for v in VARIANTS}}


def load_fixture(variant):
    """Provide measured inputs without exposing observer IDs or paths."""
    require(variant in VARIANTS, "unknown presentation")
    data = runner.load(ARCHIVE)
    session, = [s for s in data["sessions"] if s["variant"] == variant]
    require(not session["failure"], "guest incomplete")
    effects = {tuple(p["pair"]): p["pulse"] for p in session["effects"]}
    tones = session["tonic"]
    transitions = {
        (r["before"], r["action"]): (r["after"], effects[r["before"], r["after"]])
        for r in session["records"] if r["phase"] == "test"
    }
    require(len(tones) == 21 and set(transitions) == set(product(tones, fixture.KEYS)),
            "incomplete measured room")
    return session["records"][0]["before"], tones, transitions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", required=True, type=Path)
    root = parser.parse_args().private.resolve()
    require(not ARCHIVE.exists() and not root.is_relative_to(LAB.parent),
            "preserve old observations and keep raw frames outside repository")
    info = metadata()
    root.mkdir(mode=0o700)
    runner.save(root / "sources.json", info)
    with ProcessPoolExecutor(max_workers=2, mp_context=get_context("spawn")) as workers:
        jobs = [workers.submit(collect, root, variant) for variant in VARIANTS]
        sessions = [job.result() for job in jobs]
    OUT.mkdir()
    runner.save(ARCHIVE, {**info, "sessions": sessions})
    require(info == metadata(), "dependencies changed during measurement")


if __name__ == "__main__":
    main()
