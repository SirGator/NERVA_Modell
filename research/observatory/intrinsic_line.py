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
SYMMETRIC = ("intact", "C", "E", "Esym")
FINE = ("Efine", "Erate", "Elag")
RESOLUTION = ("intact", "A", "C", "E", "Cfine", *FINE)
CENTERED = ("D", "E", "F", "G", "Epos", "Esym", "Ecount", "EsymCount", "Fflat", *FINE)
LOCAL = ("updates_e", "updates_i", "movement", "gate", "concentration", "abs_e")
STEPS = 12_000
HOUR = START + 6 * STEPS


def final_path(last_segment, offset, output):
    """Only the last 12,000 windows of a one-hour replay may be replaced."""
    if last_segment is None:
        return None
    folder = last_segment.resolve()
    if offset != HOUR or output.is_relative_to(folder.parent):
        raise ValueError("need a separate final segment and a one-hour replay")
    return folder


def sealed_input(root, number, parent, previous, last_segment=None, *, wait=False):
    """open_line publishes the sibling summary atomically, after the checkpoint."""
    folder = root / "guarded" / f"segment-{number:04d}"
    if last_segment is not None and number == 7:
        if previous["native"]["offset"] != HOUR - STEPS:
            raise ValueError("wrong starting clock for final segment")
        folder = last_segment
    seal = folder.with_name(f"{folder.name}-summary.json")
    if wait and last_segment is not None and number == 7 and not seal.is_file():
        print(f"Waiting up to one hour for {seal}", flush=True)
        deadline = time.monotonic() + 3600
        while not seal.is_file():
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError(f"unpublished final segment: {seal}")
            time.sleep(min(5, remaining))
    if not seal.is_file():
        raise ValueError("unsealed archive segment")
    summary = read(seal)
    meta = continuation(folder, parent, previous, root / "bin/observe", False)
    if (
        meta["observations"] != STEPS
        or meta["steps"] != 2000
        or meta["guest_returns"]
        or summary["offset"] != meta["native"]["offset"]
        or summary["snapshot"] != meta["snapshot"]
        or [phase["windows"] for phase in summary["phases"]] != [2000] * 6
    ):
        raise ValueError("unmatched seal or different archive schedule")
    return folder, meta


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
                arm in ("C", "Cplain", "Cfine")
                and result["structure"]["weights"] != initial[arm]["weights"]
            )
            or (arm not in CENTERED and result["movement"])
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
                for arm in CENTERED:
                    if arm not in totals:
                        continue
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


def hashes(folder, name, arms=ARMS):
    return {a: journal.fingerprint(folder / a / name) for a in arms}


def execute(
    source, child, previous, meta, dest, binary, seed, windows, resume, arms, *, audit_zero=False
):
    start = 0 if seed is not None else previous["native"]["offset"]
    target = start + windows
    t = time.monotonic()
    binary_hash = journal.fingerprint(binary)
    expect = seed is None and windows == STEPS
    procs = {}
    initial = {}
    with ExitStack() as stack:
        try:
            for arm in arms:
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
                        **({"audit_zero": True} if audit_zero else {}),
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
    sealed = hashes(dest, "model.nvm", arms)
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
            "branches": hashes(dest, "branch.bin", arms),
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


def run(root, output, binary=BINARY, seed=None, segments=1, symmetric=False, last_segment=None):
    if symmetric and seed is None:
        raise ValueError("the symmetric follow-up requires a fresh seed")
    arms = SYMMETRIC if symmetric else ARMS
    root, output, binary = root.resolve(), output.resolve(), binary.resolve()
    if output.is_relative_to(root) or (seed is not None and segments != 1) or segments < 1:
        raise ValueError("invalid output or duration")
    last_segment = final_path(last_segment, START + segments * STEPS, output)
    output.mkdir(mode=0o700, parents=True, exist_ok=True)
    observer = root / "bin/observe"
    parent = root / "guarded/segment-0001"
    previous = journal.validated(parent)
    source = journal.native_input(parent, previous, observer=observer)
    if previous["native"]["offset"] != START:
        raise ValueError("unexpected archive start")
    windows = STEPS if seed is None else BLOCK
    for i in range(2, 2 + segments):
        child, meta = sealed_input(root, i, parent, previous, last_segment, wait=True)
        target = meta["native"]["offset"] if seed is None else windows
        dest = output / str(target)
        if dest.exists():
            saved = read(dest / "summary.json")
            if (
                saved["binary"] != journal.fingerprint(binary)
                or saved["seed"] != seed
                or saved["journal"] != meta["journal_sha256"]
                or saved["offset"] != target
                or (seed is None and saved["hashes"]["intact"] != meta["native"]["sha256"])
                or saved["source"] != (previous["native"]["sha256"] if seed is None else None)
                or saved["parent_summary"]
                != (journal.fingerprint(source / "summary.json") if i > 2 else None)
                or saved["hashes"] != hashes(dest, "model.nvm", arms)
                or saved["branches"] != hashes(dest, "branch.bin", arms)
            ):
                raise ValueError("cannot resume altered state")
        else:
            with TemporaryDirectory(dir=output, prefix=f".{target}-") as tmp:
                stage = Path(tmp)
                execute(source, child, previous, meta, stage, binary, seed, windows, i > 2, arms)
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
    parser.add_argument("--symmetric", action="store_true")
    parser.add_argument("--segments", type=int, default=1)
    parser.add_argument("--last-segment", type=Path, help="published continuation of segment 6")
    run(**vars(parser.parse_args()))
