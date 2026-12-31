"""Evaluate the existing local rate correction from one recorded free01 checkpoint."""

import math
import os
import subprocess
from argparse import ArgumentParser
from collections import Counter
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory

from . import journal
from .line_history import continuation, read
from .live import physical_channels

ARMS = ("intact", "sham", "corrected")
WIDTH = 50000
BLOCK = 1000
START = 2853
FINAL = (14853, 26853)
BINARY = Path("target/desktop-observer/release/examples/observe")
FIELDS = ("pulses", "core", "formed", "inhibitory_births", "removed", "changes", "homeostasis")


def send(proc, request):
    print(journal.compact(request), file=proc.stdin, flush=True)


def receive(proc):
    import json

    line = proc.stdout.readline()
    if not line:
        raise RuntimeError("offline observer stopped")
    return json.loads(line)


class Totals:
    def __init__(self):
        self.counts = Counter()
        self.commands = Counter()

    def add(self, obs, codes):
        self.counts.update({k: obs[k] for k in FIELDS})
        self.counts.update(
            motor=sum(obs["motor"]), motor_silent=not any(obs["motor"]), proposals=bool(codes)
        )
        self.commands[tuple(sorted(codes))] += 1

    def summary(self):
        if sum(self.commands.values()) != BLOCK:
            raise ValueError("incomplete block")
        entropy = -sum(n / BLOCK * math.log2(n / BLOCK) for n in self.commands.values())
        return dict(self.counts) | {"patterns": len(self.commands), "entropy_bits": entropy}


def inspect(row, observed, layout):
    live = observed["intact"]
    reference = live["events"], live["pulses"]
    commands = {}
    for arm, result in observed.items():
        if (
            (result["events"], result["pulses"]) != reference
            or (result["start"], result["end"]) != (row["start"], row["end"])
            or result["copies"] != row["copies"]
        ):
            raise ValueError("different stimulus, feedback copy or clock")
        commands[arm] = physical_channels("desktop-peak", layout, result)
    if (
        row["identical"] is not True
        or any(
            live[k] != row[k] for k in ("motor", "keys", "formed", "removed", "copies", "feedback")
        )
        or live["changes"] != row["increase"] + row["decrease"]
        or live["core"] != sum(v[0] for v in row["regions"][1:9])
        or live["homeostasis"] != sum(v[3] for v in row["regions"][1:9])
        or ([] if row["phase"] == 2 else commands["intact"]) != row["sent"]
    ):
        raise ValueError(f"unaltered replay differs from window {row['i']}")
    return commands


def block_done(totals, observed, before, offset, phase, blocked):
    blocks = {}
    for arm, total in totals.items():
        s = observed[arm]["structure"]
        r = total.summary()
        a = before[arm]["contacts"]
        b = s["contacts"]
        if (
            b[0] != a[0]
            or b[3] != a[3]
            or b[2] != a[2] + r["inhibitory_births"]
            or b[1] != a[1] + r["formed"] - r["inhibitory_births"] - r["removed"]
        ):
            raise ValueError("unbalanced contact inventory")
        blocks[arm] = r | {"structure": s}
        before[arm] = s
    return {"offset": offset, "phase": phase, "recorded_blocks": blocked, "arms": blocks}


def execute(source, child, previous, meta, out, root, binary, binary_hash, origin):
    start = previous["native"]["offset"]
    target = meta["native"]["offset"]
    settings = meta["config"]
    header = read(child / "header.json.gz")
    pending = journal.native_feedback(previous, header)
    blocked = previous["native"].get("last_blocked_motion")
    procs = {}
    beginnings = {}
    blocks = []
    paths = {}
    with TemporaryDirectory() as work, ExitStack() as stack:
        try:
            for arm in ARMS:
                paths[arm] = root / arm / "model.nvm"
                paths[arm].parent.mkdir(mode=0o700)
                p = stack.enter_context(
                    subprocess.Popen(
                        [binary, "--rate-comparison"],
                        stdin=subprocess.PIPE,
                        stdout=subprocess.PIPE,
                        text=True,
                    )
                )
                procs[arm] = p
                send(
                    p,
                    {
                        "source": str(
                            source if start == START else out / str(start) / arm / "model.nvm"
                        ),
                        "expected": str(child / "model.nvm"),
                        "save": str(paths[arm]),
                        "settings": settings
                        | (
                            {"rate_correction": True}
                            if arm == "corrected" and start != START
                            else {}
                        ),
                        "arm": arm,
                        "windows": target - start,
                        "initialize": start == START,
                    },
                )
                info = receive(p)
                if (
                    info["next"] != start * WIDTH + 1
                    or info["framework"] != meta["framework_revision"]
                    or info["correction_us"] != (2000000 if arm == "corrected" else None)
                ):
                    raise ValueError("incorrect replay source")
                beginnings[arm] = info["structure"]
            if start == START and any(beginnings[arm] != beginnings["intact"] for arm in ARMS):
                raise ValueError("copied starting inventories differ")
            before = beginnings.copy()
            previous_image = None
            relative = 0
            reference_blocks = 0
            n = 0
            for row in journal.entries(child):
                i = row["i"]
                if (
                    row["executed"] != pending
                    or row.get("blocked_feedback") != blocked
                    or row["end"] != (start + i + 1) * WIDTH
                    or row["phase"] != i // meta["steps"]
                ):
                    raise ValueError("incorrect recorded continuation")
                if i % BLOCK == 0:
                    totals = {arm: Totals() for arm in ARMS}
                    reference_blocks = 0
                if row["image"] != previous_image:
                    previous_image = row["image"]
                    relative = 1 - relative
                    frame = Path(work) / f"input-{relative}.ppm"
                    journal.restore_frame(child, previous_image, frame)
                request = journal.observation(frame, pending, blocked)
                for p in procs.values():
                    send(p, request)
                observed = {a: receive(p) for a, p in procs.items()}
                commands = inspect(row, observed, header["keys"])
                for arm, result in observed.items():
                    totals[arm].add(result, commands[arm])
                reference_blocks += row.get("blocked_motion") is not None
                pending, blocked = row["sent"], row.get("blocked_motion")
                n += 1
                if n % BLOCK == 0:
                    entry = block_done(
                        totals, observed, before, start + n, row["phase"], reference_blocks
                    )
                    blocks.append(entry)
                    print(
                        target,
                        n,
                        [(a, round(entry["arms"][a]["structure"]["weights"][0], 2)) for a in ARMS],
                        flush=True,
                    )
            if n != target - start:
                raise ValueError("incorrect replay length")
            for p in procs.values():
                p.stdin.close()
            for a, p in procs.items():
                if receive(p) != {"end": target * WIDTH, "identical": a == "intact"} or p.wait():
                    raise RuntimeError(f"failed checkpoint verification for {a}")
        finally:
            for p in procs.values():
                if p.poll() is None:
                    p.terminate()
    source_hash = journal.fingerprint(source)
    if (
        source_hash != origin
        or journal.fingerprint(child / "journal.jsonl") != meta["journal_sha256"]
        or journal.fingerprint(binary) != binary_hash
    ):
        raise ValueError("source changed")
    hashes = {a: journal.fingerprint(p) for a, p in paths.items()}
    journal.store(
        root / "summary.json",
        {
            "offset": target,
            "from": start,
            "hashes": hashes,
            "source": origin,
            "framework": meta["framework_revision"],
            "journal": meta["journal_sha256"],
            "expected": meta["native"]["sha256"],
            "binary": binary_hash,
            "initial": beginnings,
            "blocks": blocks,
        },
    )


def run(root, output, binary, through):
    root, output, binary = root.resolve(), output.resolve(), binary.resolve()
    if output.is_relative_to(root):
        raise ValueError("keep replay output outside the recorded trajectory")
    observer = root / "bin/observe"
    parent = root / "guarded/segment-0001"
    meta = journal.validated(parent)
    source = journal.native_input(parent, meta, observer=observer)
    origin = meta["native"]["sha256"]
    if meta["native"]["offset"] != START:
        raise ValueError("unexpected source age")
    output.mkdir(parents=True, mode=0o700, exist_ok=True)
    binary_hash = journal.fingerprint(binary)
    for i, target in enumerate(FINAL, 2):
        child = root / "guarded" / f"segment-{i:04d}"
        previous = meta
        meta = continuation(child, parent, previous, observer, False)
        if (
            not (child.parent / f"{child.name}-summary.json").is_file()
            or meta["native"]["offset"] != target
            or meta["steps"] != 2000
            or meta["guest_returns"]
        ):
            raise ValueError("unexpected observation schedule")
        saved = output / str(target) / "summary.json"
        if saved.exists():
            result = read(saved)
            if (
                result["journal"] != meta["journal_sha256"]
                or result["source"] != origin
                or result["expected"] != meta["native"]["sha256"]
                or result["from"] != previous["native"]["offset"]
                or result["offset"] != target
                or result["binary"] != binary_hash
                or any(
                    result["hashes"][arm] != journal.fingerprint(saved.parent / arm / "model.nvm")
                    for arm in ARMS
                )
            ):
                raise ValueError("can't continue from a changed checkpoint")
        else:
            if saved.parent.exists():
                raise ValueError(f"unfinished checkpoint directory: {saved.parent}")
            with TemporaryDirectory(prefix=f".{target}-", dir=output) as temp:
                staging = Path(temp)
                execute(source, child, previous, meta, output, staging, binary, binary_hash, origin)
                staging.rename(saved.parent)
        parent = child
        if target == through:
            break


if __name__ == "__main__":
    os.umask(0o077)
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--binary", type=Path, default=BINARY)
    parser.add_argument("--through", type=int, choices=FINAL, default=FINAL[-1])
    run(**vars(parser.parse_args()))
