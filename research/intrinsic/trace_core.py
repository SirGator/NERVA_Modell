"""H142. Passive cross-prompt comparison of the last binary core spike vectors.

The only classifier input is the last spike tick of each core cell. Images,
receptor events and actions are checked separately for possible confounding.
No guest, network, training or readout is started.
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import struct

import numpy as np

from observatory import journal
from . import terminal_audit as k
from . import trace_study as lab
from .audit import require
from .hundred_controls import memory_limit
from .letter_optics import sensor
from .long_audit import checked_lines


START = 24624
END = START + 6*32
LETTERS = k.PORTS[:26]
ARMS = ("damped", "quiet")


def endpoint(path, digest, net):
    """NV135C01 records store the last spike in the fifth little-endian word."""
    with path.open("rb") as stream:
        magic, length = struct.unpack("<8sI", stream.read(12))
        require(magic == b"NV135C01" and 0 < length < 32*2**20 and
                path.stat().st_size == 20+length+44*k.N and journal.fingerprint(path) == digest,
                "changed endpoint or layout")
        header = json.loads(stream.read(length))
        require((header["n"], header["seed"], header["tick"]) == (k.N, 71, END)
                and net["end"] == END*10000, "state clock")
        del header
        cells = np.frombuffer(stream.read(44*k.N), "<u4").reshape(k.N, 11)
    updated, last, count = cells[:, 3:6].T
    require(np.all(last <= updated) and updated.max() <= END and np.all(count <= last) and
            np.array_equal(last == 0, count == 0), "invalid last-spike history")
    fired = last == END
    recorded = net["bins"][-1]
    require(fired.reshape(8, -1).sum(axis=1).tolist() == recorded["core"] and
            np.count_nonzero(count) == recorded["ever"], "regional totals disagree with endpoint")
    return fired


def distances(left, right):
    """Hamming distance without a trials × trials × neurons array."""
    return [[int(np.count_nonzero(a != b)) for b in right] for a in left]


def nearest(table, labels=LETTERS):
    require(len(table) == len(labels) and all(len(row) == len(labels) for row in table), "wrong candidates")
    details = []
    for label, row in zip(labels, table, strict=True):
        best = min(row)
        tied = [key for key, d in zip(labels, row, strict=True) if d == best]
        details.append(dict(cue=label, minimum=best, nearest=tied,
                            outcome="tie" if len(tied) > 1 else "hit" if label in tied else "wrong"))
    counts = {tag: sum(r["outcome"] == tag for r in details) for tag in ("hit", "wrong", "tie")}
    unique = counts["hit"] + counts["wrong"]
    return dict(**counts, unique=unique, relabel_mean=unique/len(labels), rows=details)


def vector_summary(bits):
    letters, empty = bits[:-1], bits[-1]
    require(letters, "missing endpoint")
    packed = [np.packbits(v, bitorder="little").tobytes() for v in bits]
    return dict(distinct=len(set(packed[:-1])), distinct_with_empty=len(set(packed)),
                to_empty=distances([empty], letters)[0], spikes=[int(v.sum()) for v in bits],
                sha256=[sha256(v).hexdigest() for v in packed])


def signals(row):
    """Count accepted spikes by channel and tick. No sub-tick timing is inferred."""
    net = row["net"]
    require(len(net["bins"]) == len(net["visual_trace"]) == 32, "sensor window")
    planes = [[], [], []]
    for tick, (events, b) in enumerate(zip(net["visual_trace"], net["bins"], strict=True)):
        sums = [0, 0, 0]
        seen = set()
        for ch, n in sorted(events):
            require(ch not in seen and 0 <= ch < 12288 and n > 0, "sensor trace")
            seen.add(ch)
            planes[ch//4096].append((tick, ch, n))
            sums[ch//4096] += n
        require(sums == b["planes"], "plane counts")
    streams = tuple(tuple(p) for p in planes)
    return dict(image=row["image"], sensor=row["sensor"], own=tuple(row["sent"]),
                copy=tuple(row["executed"]), local=tuple(net["local"]["active"]), receptor=streams,
                brightness=streams[0], on=streams[1], off=streams[2],
                last_tick=tuple(sorted(map(tuple, net["visual_trace"][-1]))))


def inputs(trials):
    samples = [[signals(r) for r in group] for group in trials]
    slots = []
    for batch in zip(*samples, strict=True):
        letters, empty = batch[:-1], batch[-1]
        slots.append(dict(distinct={name: len({s[name] for s in letters}) for name in empty},
                          differs_from_empty={name: sum(s[name] != v for s in letters)
                                              for name, v in empty.items()}))
    return dict(slots=slots, free_keys=[[r["sent"] for r in batch[2:]] for batch in trials],
                feedback=[[r["executed"] for r in batch[2:]] for batch in trials],
                changed_screens=[[r["slot"] for r in batch[2:] if
                                  (r["image"], r["sensor"]) != (batch[0]["image"], batch[0]["sensor"])]
                                 for batch in trials])


def validate(batch, run, start, condition, events, folder, seen):
    arm, ep, trial, task, cue = condition
    require((run["first"], run["arm"], run["part"], run["count"], run["binary"], run["old"],
             run["before"], run["tick"], run["save"], run["previous"]) ==
            (trial*6, arm, ep, 6, "damped/hold", "start.nvm", start["sha256"], START,
             f"tests/states/{arm}-{ep}.nvm", start["last_action"]), "trial origin")
    events.event("restore", [trial, 0, task], run["info"]["ready"], batch[0]["t"])
    events.event("handover", [trial, 0, "observe"], events.last+550000, batch[0]["t"])
    copy = run["previous"]
    for j, r in enumerate(batch):
        lab_key = cue if not j else ["backspace"] if j == 1 and cue else []
        sent = r["net"]["keys"] if j >= 2 else []
        require((r["arm"], r["episode"], r["trial"], r["task"], r["slot"], r["cue"], r["role"],
                 r["external"], r["executed"], r["sent"]) ==
                (arm, ep, trial, task, j, cue, "observe" if j < 2 else "own", lab_key, copy, sent),
                "action or copy history")
        require(r["net"]["bins"][0]["copy"] == [copy == [ch] for ch in k.PORTS] and
                not any(any(t["copy"]) for t in r["net"]["bins"][1:]), "copy pulses")
        if sent or lab_key:
            events.tap(sent or lab_key, r["decided"], r["released"], "neuronal" if sent else "demo")
        else:
            require(r["after"] == r["image"], "change without action")
        if j:
            require(batch[j-1]["after"] == r["image"], "unrecorded screen change")
        pair = r["image"], r["sensor"]
        if pair not in seen:
            sensor(folder, r)  # checks the raw image, attenuation and the entire model input
            seen.add(pair)
        copy = sent
    require(copy == run["pending"] and (batch[0]["sensor"] != batch[1]["sensor"]) == bool(cue)
            and batch[2]["image"] == batch[0]["image"], "missing cue or failed erasure")


def audit(root):
    folder = root/"tests"
    study = lab.verify(root)
    meta = k.read(folder/"meta.json")
    require(meta.get("completed") and (meta["protocol"], meta["role"]) == ("H141", "tests")
            and meta["study"] == journal.fingerprint(root/"study.json")
            and meta["setup"] == journal.fingerprint(root.parent/"H136/setup/meta.json")
            and meta["sources"] == {p: journal.fingerprint(Path(lab.__file__).parent/p) for p in lab.SOURCES}
            and meta["hashes"] == {p: journal.fingerprint(folder/p) for p in
                                   ("actions.jsonl", "clock.jsonl", "journal.jsonl", "guest.mp4")},
            "unverified recording")
    rows = checked_lines(folder/"journal.jsonl", meta["hashes"]["journal.jsonl"])
    require(len(rows) == 324 and len(meta["runs"]) == 54, "incomplete trial set")
    events = k.Events(folder, meta["clock"])
    vectors, groups = ({arm: [] for arm in ARMS} for _ in range(2))
    seen = set()
    for run, condition in zip(meta["runs"], lab.schedule(), strict=True):
        arm, ep, trial, _, cue = condition
        require(cue == ([LETTERS[ep]] if ep < 26 else []), "label order")
        batch = rows[trial*6:trial*6+6]
        validate(batch, run, study["parent"], condition, events, folder, seen)
        groups[arm].append(batch)
        bits = endpoint(root/run["save"], run["after"], batch[-1]["net"])
        vectors[arm].append(bits)
        print(trial, arm, cue, int(bits.sum()), flush=True)
    events.finish()
    table = distances(vectors["damped"][:-1], vectors["quiet"][:-1])
    # Post hoc sensitivity analysis. Remove an entire label on both sides
    # whenever either real free sequence contained a key, even backspace.
    keep = [i for i in range(len(LETTERS)) if not any(r["sent"] for arm in ARMS for r in groups[arm][i][2:])]
    labels = [LETTERS[i] for i in keep]
    sub = [[table[i][j] for j in keep] for i in keep]
    subset = None
    if keep:
        subset = dict(letters=labels, excluded=[ch for ch in LETTERS if ch not in labels],
                      vectors={a: vector_summary([v[i] for i in keep]+[v[-1]]) for a, v in vectors.items()},
                      signals={a: inputs([v[i] for i in keep]+[v[-1]]) for a, v in groups.items()},
                      repeat_to_quiet=nearest(sub, labels), quiet_to_repeat=nearest(list(zip(*sub)), labels))
    return dict(protocol="H142", letters=LETTERS, tick=END, manifest=journal.fingerprint(folder/"meta.json"),
                plan=journal.fingerprint(Path(__file__).with_name("H142.md")), source=journal.fingerprint(Path(__file__)),
                signals={arm: inputs(group) for arm, group in groups.items()},
                vectors={arm: vector_summary(bits) for arm, bits in vectors.items()},
                hamming=table, repeat_to_quiet=nearest(table), quiet_to_repeat=nearest(list(zip(*table))),
                posthoc_no_own_key=subset)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    memory_limit(100_000_000)
    require(not args.output.exists() and not args.output.resolve().is_relative_to(args.archive.resolve()),
            "private output")
    result = audit(args.archive.resolve())
    journal.store(args.output, result)
    for key in ("repeat_to_quiet", "quiet_to_repeat"):
        print(key, {k: v for k, v in result[key].items() if k != "rows"})
