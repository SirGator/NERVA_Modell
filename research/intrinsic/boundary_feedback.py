"""H193. Hold H135 key copies fixed, changing only the image paired at lesson boundaries.

The additional after-frame is already recorded. This is a local offline
contact intervention, with no simulation of future motor or guest actions.
"""
import argparse
from collections import Counter
import os
from pathlib import Path
from string import ascii_lowercase

import numpy as np
from observatory import journal
from . import terminal_audit as k
from .audit import require
from .local_check import history
from .local_pattern import Contacts, observe, patterns
from .sequence_origin import ORIGINS, archive, raster, overlap


class RecordedContacts(Contacts):
    """Audit the actual sequence delivered to the update, including empty transitions."""
    def __init__(self):
        super().__init__()
        self.copies = []

    def advance(self, active, copied, learn=True):
        if learn and copied is not None:
            self.copies.append(k.PORTS[copied])
        return super().advance(active, copied, learn)


def probes(root):
    """Four presentations of each H136 glyph must give identical signed pattern sets."""
    _, audit, rows = archive(root, "tests")
    templates = {letter:[] for letter in ascii_lowercase}
    for r in rows:
        if r["slot"] != 1 or not r["cue"]:
            continue
        letter, = r["cue"]
        before = rows[r["i"]-1]
        require(before["trial"] == r["trial"] and before["external"] == [letter]
                and not r["executed"], "H136 example")
        active = patterns(raster(root/"tests", before), raster(root/"tests", r))
        require(active == r["net"]["local"]["active"], "H136 transition")
        templates[letter].append((r["arm"], active))
    for refs in templates.values():
        require(len(refs) == 4 and len({arm for arm, _ in refs}) == 4 and
                all(fields == refs[0][1] for _, fields in refs), "unequal H136 examples")
    return {key:v[0][1] for key, v in templates.items()}, audit["manifest_sha256"]


def after_grid(folder, row):
    raw = k.pixels(folder, row["after"])
    return np.frombuffer(raw.translate(k.ATTENUATE), np.uint8).reshape(800, 1280, 3).sum(2, dtype=np.int16)


def advance(model, last, now, copied, after=None):
    """Exactly one opportunity to learn. A subsequent reset never receives the same copy."""
    active = patterns(last, now if after is None else after)
    model.advance(active, copied)
    if after is not None:
        model.advance(patterns(after, now), None)
    return active


def test_contacts(w, examples, threshold):
    """Use a stricter conduction threshold only in the frozen recognition probe."""
    require(threshold in (1, 2), "conduction threshold")
    frozen = Contacts()
    frozen.w[:] = w >= threshold
    letters, correct, wrong = {}, [], {}
    for key, fields in examples.items():
        drive = frozen.advance(fields, None, False)
        fired = [k.PORTS[i] for i, v in enumerate(drive) if v >= 8]
        index = k.PORTS.index(key)
        info = overlap(frozen.w[index], fields)
        require(info["drive"] == drive[index], "symmetric difference")
        letters[key] = dict(drive=drive[index], contacts=info["contacts"], matching=info["matching"],
                            extra=info["extra"], missing=info["missing"], fired=fired)
        if fired == [key]:
            correct.append(key)
        elif fired:
            wrong[key] = fired
    return dict(correct=correct, hits=len(correct), other=wrong, contacts=int(frozen.w.sum()), letters=letters)


def compare(original, treatment):
    a, b = set(original["correct"]), set(treatment["correct"])
    return dict(gained=sorted(b-a), lost=sorted(a-b), retained=sorted(a & b))


def branch(root, parts, audit, rows, arm, examples):
    require(len(parts) == 2 and parts[0]["old"] == "start.nvm" and
            parts[0]["after"] == parts[1]["before"], "H135 parts")
    binary = arm == "coupled"
    actual, corrected = RecordedContacts(), RecordedContacts()
    initial, last, spikes = history(root/"start.nvm", parts[0]["tick"])
    require(last is None and not initial.w.any(), "nonempty visual history")
    first = parts[0]["previous"]
    previous, pending = None, first
    copies, within, boundaries = [], [], []
    for part, run in enumerate(parts):
        require(run["part"] == part and run["count"] == 64 and run["previous"] == pending
                and run["before"] == journal.fingerprint(root/run["old"])
                and audit["endpoints"][run["save"]]["sha256"] == run["after"] == journal.fingerprint(root/run["save"]),
                "H135 origin")
        for r in rows[run["first"]:run["first"]+run["count"]]:
            require(r["arm"] == arm and r["executed"] == pending and
                    r["net"]["bins"][0]["copy"] == [pending == [p] for p in k.PORTS], "feedback order")
            current = raster(root/"train", r)
            copied = k.PORTS.index(pending[0]) if pending else None
            copies.extend(pending)
            fields = patterns(last, current)
            original = observe(actual, fields, copied)
            require(dict(original, coupled=binary) == r["net"]["local"], "H135 reference")
            for p in original["fired"]:
                spikes[p] += 1
            # Only a preceding lesson from this branch can supply an after-frame.
            after = None
            if previous is not None:
                require(previous["i"]+1 == r["i"] and previous["sent"] == pending
                        and previous["captured"] <= r["t"], "interrupted history")
                changed = previous["trial"] != r["trial"]
                require(changed == (r["slot"] == 0) and r["slot"] == (previous["slot"]+1) % 16,
                        "lesson boundary")
                matched = previous["after"] == r["image"]
                grid = after_grid(root/"train", previous)
                item = dict(index=r["i"], slot=r["slot"], feedback=pending, identical=matched,
                            same_grid=np.array_equal(grid, current))
                if changed:
                    after = grid
                    boundaries.append(item)
                else:
                    within.append(item)
            delivered = advance(corrected, last, current, copied, after)
            if after is not None:
                key, = pending
                item.update(original=len(fields), paired=len(delivered), after=previous["after"],
                            template=examples[key] == delivered if key in examples else None)
            last, previous, pending = current, r, r["sent"]
        saved, grid, counts = history(root/run["save"], run["tick"]+32*run["count"])
        require(pending == run["pending"] and np.array_equal(grid, last) and counts == spikes
                and np.array_equal(saved.w, actual.w), "H135 checkpoint")
    require(len(within) == 120 and len(boundaries) == 7 and copies == actual.copies == corrected.copies,
            "pair accounting")
    outcomes = dict(original=test_contacts(actual.w, examples, 1), timing=test_contacts(corrected.w, examples, 1),
                    strict=test_contacts(actual.w, examples, 2), both=test_contacts(corrected.w, examples, 2))
    comparisons = {name:compare(outcomes["original"], trial) for name, trial in outcomes.items() if name != "original"}
    comparisons["timing_to_both"] = compare(outcomes["timing"], outcomes["both"])
    comparisons["strict_to_both"] = compare(outcomes["strict"], outcomes["both"])
    return dict(incoming=first, pending=pending, copies=copies, feedback=dict(Counter(copies)),
                within=within, boundaries=boundaries, changed=int(np.count_nonzero(actual.w != corrected.w)),
                outcomes=outcomes, comparisons=comparisons)


def measure(directory):
    root = directory/"H135"
    examples, reference = probes(directory/"H136")
    runs, audit, rows = archive(root, "train")
    require(len(runs) == 4 and len(rows) == 256, "H135 extent")
    out = {}
    for name, arm in ORIGINS.items():
        parts = [run for run in runs if run["arm"] == arm]
        out[name] = branch(root, parts, audit, rows, arm, examples)
    return dict(protocol="H193", source=journal.fingerprint(Path(__file__)),
                H135=audit["manifest_sha256"], H136=reference, arms=out)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    root, output = args.archive.resolve(), args.output.resolve()
    require(not args.output.is_symlink() and not output.exists() and
            (not output.is_relative_to(root) or output.parent == root/"setup-H193"), "preserve archives")
    result = measure(root)
    report = journal.compact(result)
    output.parent.mkdir(exist_ok=True, parents=True)
    with output.open("x") as stream:
        stream.write(report)
    for name, arm in result["arms"].items():
        print(name, {k:v["hits"] for k, v in arm["outcomes"].items()})
    print(journal.fingerprint(output))
