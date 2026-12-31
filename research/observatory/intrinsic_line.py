"""Reproduce the A–H comparison on detached CPU copies of sealed free01 input."""

import argparse
import os
import subprocess
import time
from contextlib import ExitStack
from itertools import islice
from pathlib import Path
from tempfile import TemporaryDirectory

from sensory_model.build import INTRINSIC_REVISION as FRAMEWORK

from . import journal
from .line_history import continuation, read
from .live import physical_channels
from .rate_comparison import (
    BLOCK,
    START,
    WIDTH,
    Totals,
    block_done,
    inspect,
    receive,
    send,
)

BINARY = Path("target/intrinsic-line/release/examples/intrinsic_line")
ARMS = ("intact", *"ABCDEFGH", "Cplain", "Epos")
LOCAL = ("updates_e", "updates_i", "movement", "gate", "concentration", "abs_e")
STEPS = 12_000


def verify_start(info, arm, start):
    if (
        info["next"] != start * WIDTH + 1
        or info["framework"] != FRAMEWORK
        or info["pair"] != (arm in ("intact", "A", "B"))
        or info["development"] != (arm in ("intact", "G", "H"))
        or info["rate"] != (2_000_000 if arm == "B" else None)
        or info["structure"]["release"] != (0 if arm in ("intact", "Cplain") else 1024)
    ):
        raise ValueError(f"{arm}: wrong clock, revision, or learning policy")


def verify_block(arms, initial):
    for arm, result in arms.items():
        fixed = arm not in ("intact", "G", "H")
        if (
            (fixed and (result["formed"] or result["removed"]))
            or (arm not in ("intact", "A", "B") and result["changes"])
            or (
                arm in ("C", "Cplain") and result["structure"]["weights"] != initial[arm]["weights"]
            )
            or (arm not in ("D", "E", "F", "G", "Epos") and result["movement"])
            or (arm == "Epos" and result["updates_i"])
            or not (0 <= result["gate"] <= BLOCK and 0 <= result["abs_e"] <= BLOCK)
        ):
            raise ValueError(f"{arm}: unexpected learning or structural intervention")


def fresh_commands(observed, layout, i):
    sample = observed["intact"]
    for row in observed.values():
        if (row["events"], row["pulses"], row["copies"]) != (
            sample["events"],
            sample["pulses"],
            sample["copies"],
        ) or (row["start"], row["end"]) != (i * WIDTH + 1, (i + 1) * WIDTH):
            raise ValueError("unmatched fresh stimuli or clock")
    return {a: physical_channels("desktop-peak", layout, r) for a, r in observed.items()}


def play(procs, child, previous, meta, before, start, windows, fresh):
    header = read(child / "header.json.gz")
    pending = journal.native_feedback(previous, header)
    blocked = previous["native"].get("last_blocked_motion")
    initial = before.copy()
    blocks = []
    last = None
    slot = 0
    with TemporaryDirectory() as work:
        for i, row in enumerate(islice(journal.entries(child), windows)):
            if (
                i != row["i"]
                or row["executed"] != pending
                or row.get("blocked_feedback") != blocked
                or row["phase"] != i // meta["steps"]
            ):
                raise ValueError("broken recorded feedback or clock")
            if i % BLOCK == 0:
                totals = {a: Totals() for a in procs}
                blocked_count = 0
            if row["image"] != last:
                last = row["image"]
                # The native reader caches by path. Alternate only on a new image.
                slot = 1 - slot
                frame = Path(work) / f"image-{slot}.ppm"
                journal.restore_frame(child, last, frame)
            request = journal.observation(frame, pending, blocked)
            for p in procs.values():
                send(p, request)
            observed = {a: receive(p) for a, p in procs.items()}
            commands = (
                fresh_commands(observed, header["keys"], i)
                if fresh
                else inspect(row, observed, header["keys"])
            )
            for arm, r in observed.items():
                totals[arm].add(r, commands[arm])
                totals[arm].counts.update({k: r[k] for k in LOCAL})
                # The first long run predates the diagnostic decomposition.
                if "visual_signed" in r:
                    totals[arm].counts.update(
                        visual_signed=r["visual_signed"], visual_bounds=r["visual_bounds"]
                    )
            pending, blocked = row["sent"], row.get("blocked_motion")
            blocked_count += blocked is not None
            if (i + 1) % BLOCK == 0:
                for arm in ("D", "E", "F", "G", "Epos"):
                    total = totals[arm].counts
                    if "visual_signed" in total:
                        delta = observed[arm]["structure"]["weights"][0] - before[arm]["weights"][0]
                        residual = delta - total["visual_signed"] - total["visual_bounds"]
                        if not abs(residual) < 0.001:
                            raise ValueError(f"{arm}: visual weight decomposition failed")
                        total["visual_roundoff"] = residual
                block = block_done(
                    totals, observed, before, start + i + 1, row["phase"], blocked_count
                )
                verify_block(block["arms"], initial)
                blocks.append(block)
                print(
                    start + i + 1,
                    {a: round(b["structure"]["weights"][0], 2) for a, b in block["arms"].items()},
                    flush=True,
                )
    if len(blocks) * BLOCK != windows:
        raise ValueError("incomplete replay")
    return blocks


def hashes(folder, name):
    return {a: journal.fingerprint(folder / a / name) for a in ARMS}


def execute(source, child, previous, meta, dest, binary, seed, windows, resume):
    start = 0 if seed is not None else previous["native"]["offset"]
    target = start + windows
    t = time.monotonic()
    binary_hash = journal.fingerprint(binary)
    expect = seed is None and windows == STEPS
    procs = {}
    initial = {}
    with ExitStack() as stack:
        try:
            for arm in ARMS:
                p = stack.enter_context(
                    subprocess.Popen(
                        [binary], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True
                    )
                )
                procs[arm] = p
                send(
                    p,
                    {
                        "arm": arm,
                        "settings": meta["config"],
                        "source": str(source / arm / "model.nvm" if resume else source),
                        "destination": str(dest / arm),
                        "resume": resume,
                        "seed": seed,
                        "windows": windows,
                        "expected": str(child / "model.nvm")
                        if expect and arm == "intact"
                        else None,
                    },
                )
                info = receive(p)
                verify_start(info, arm, start)
                initial[arm] = info["structure"]
                if not resume and any(
                    initial[arm][k] != initial["intact"][k]
                    for k in ("contacts", "weights", "stored_utility")
                ):
                    raise ValueError("unequal initial inventories")
            blocks = play(
                procs, child, previous, meta, initial.copy(), start, windows, seed is not None
            )
            for p in procs.values():
                p.stdin.close()
            for a, p in procs.items():
                if (
                    receive(p) != {"end": target * WIDTH, "identical": a == "intact" and expect}
                    or p.wait()
                ):
                    raise RuntimeError(f"{a}: checkpoint verification failed")
        finally:
            for p in procs.values():
                if p.poll() is None:
                    p.terminate()
    sealed = hashes(dest, "model.nvm")
    if (
        (expect and sealed["intact"] != meta["native"]["sha256"])
        or journal.fingerprint(binary) != binary_hash
        or journal.fingerprint(child / "journal.jsonl") != meta["journal_sha256"]
    ):
        raise ValueError("binary, journal or reference checkpoint changed")
    journal.store(
        dest / "summary.json",
        {
            "seed": seed,
            "offset": target,
            "from": start,
            "hashes": sealed,
            "branches": hashes(dest, "branch.bin"),
            "source": previous["native"]["sha256"] if seed is None else None,
            "parent_summary": journal.fingerprint(source / "summary.json") if resume else None,
            "framework": FRAMEWORK,
            "recorded_framework": meta["framework_revision"],
            "journal": meta["journal_sha256"],
            "expected": meta["native"]["sha256"] if expect else None,
            "binary": binary_hash,
            "initial": initial,
            "blocks": blocks,
            "wall_seconds": time.monotonic() - t,
        },
    )


def run(root, output, binary=BINARY, seed=None, segments=1):
    root, output, binary = root.resolve(), output.resolve(), binary.resolve()
    if output.is_relative_to(root) or (seed is not None and segments != 1) or segments < 1:
        raise ValueError("invalid output or duration")
    output.mkdir(mode=0o700, parents=True, exist_ok=True)
    observer = root / "bin/observe"
    parent = root / "guarded/segment-0001"
    previous = journal.validated(parent)
    source = journal.native_input(parent, previous, observer=observer)
    if previous["native"]["offset"] != START:
        raise ValueError("unexpected archive start")
    windows = STEPS if seed is None else BLOCK
    for i in range(2, 2 + segments):
        child = root / "guarded" / f"segment-{i:04d}"
        meta = continuation(child, parent, previous, observer, False)
        if (
            not (child.parent / f"{child.name}-summary.json").is_file()
            or meta["observations"] != STEPS
            or meta["steps"] != 2000
            or meta["guest_returns"]
        ):
            raise ValueError("unsealed or different archive schedule")
        target = meta["native"]["offset"] if seed is None else windows
        dest = output / str(target)
        if dest.exists():
            saved = read(dest / "summary.json")
            if (
                saved["binary"] != journal.fingerprint(binary)
                or saved["seed"] != seed
                or saved["journal"] != meta["journal_sha256"]
                or saved["offset"] != target
                or saved["source"] != (previous["native"]["sha256"] if seed is None else None)
                or saved["parent_summary"]
                != (journal.fingerprint(source / "summary.json") if i > 2 else None)
                or saved["hashes"] != hashes(dest, "model.nvm")
                or saved["branches"] != hashes(dest, "branch.bin")
            ):
                raise ValueError("cannot resume altered state")
        else:
            with TemporaryDirectory(dir=output, prefix=f".{target}-") as tmp:
                stage = Path(tmp)
                execute(source, child, previous, meta, stage, binary, seed, windows, i > 2)
                if i == 2 and journal.fingerprint(source) != previous["native"]["sha256"]:
                    raise ValueError("source changed")
                stage.rename(dest)
        parent, previous, source = child, meta, dest


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--binary", type=Path, default=BINARY)
    parser.add_argument("--seed", type=int)
    parser.add_argument("--segments", type=int, default=1)
    run(**vars(parser.parse_args()))
