"""H247. Passive optical-contact reconstruction on H239, compared with H242 and archived probes."""
import argparse
import os
from pathlib import Path

import numpy as np
from observatory import journal
from . import anticipation_study, terminal_audit as k
from .anticipate import Anticipation
from .audit import require
from .field_order import pairs
from .located_trace import fields
from .long_audit import checked_lines
from .sequence_origin import archive, raster

MODES = ("single", "twice", "right32", "right128", "either128")


def inputs(grid, mode):
    """Use transient indices per raster and restore exact, global identities before learning."""
    require(mode in MODES, "representation")
    keys, inverse, counts = np.unique(grid, return_inverse=True, return_counts=True)
    require(len(keys) <= 2**32, "pair width")
    if mode in ("single", "twice"):
        active = set(keys.tolist())
        if mode == "twice":
            active.update((1 << 64) | x for x in keys[counts >= 2].tolist())
        return active
    dense = inverse.reshape(grid.shape).astype(np.uint64)
    code = np.unique(pairs(dense, 32 if mode == "right32" else 128, mode != "either128"))
    left = keys[code >> 32].tolist()
    right = keys[code & 0xffffffff].tolist()
    return {(x << 64) | y for x, y in zip(left, right, strict=True)}


class Contacts:
    def __init__(self):
        self.layer = Anticipation()
        self.required = [None for _ in k.PORTS]
        self.counts = [0 for _ in k.PORTS]

    def observe(self, previous, optical):
        self.layer.learn(previous, optical)
        for j in optical:
            prior = self.required[j]
            self.required[j] = previous.copy() if prior is None else prior & previous
            self.counts[j] = min(2, self.counts[j]+1)

    def verify(self, state):
        source, gate = state["source"], state["required"]
        def counters(c):
            return {int(key): value for key, value in c.items()}
        require(self.layer.seen == counters(source["seen"]) and
                self.layer.coactive == list(map(counters, source["coactive"])) and
                self.counts == gate["counts"][:-1] and
                [sorted(s or ()) for s in self.required] == gate["shared"][:-1], "H242 contact mismatch")

    def snapshot(self):
        self.known = {x for x, n in self.layer.seen.items() if n == 2}
        self.confirmed = {i: {x for x,n in row.items() if n == 2}
                          for i,row in enumerate(self.layer.coactive) if row}
        return dict(inputs=len(self.layer.seen), familiar=len(self.known),
                    contacts=sum(len(x) for x in self.layer.coactive),
                    confirmed=sum(len(x) for x in self.confirmed.values()),
                    required=sum(len(row or ()) for row in self.required))

    def thresholds(self, active):
        known = active & self.known
        return {k.PORTS[i]: max(len(known - row), len(self.required[i] - active))
                for i,row in self.confirmed.items() if self.counts[i] == 2 and not known.isdisjoint(row)}


def interval(conditions):
    """A desired output of None requires no proposal. No thresholds are applied to a guest."""
    low, high = 0, None
    for target, thresholds in conditions:
        if target is not None:
            if target not in thresholds:
                return None
            low = max(low, thresholds[target])
        for key, bound in thresholds.items():
            if key != target:
                high = bound-1 if high is None else min(high, bound-1)
    return [low, high] if high is None or high >= low else None


def train(base, rows, mode, state):
    contacts = Contacts()
    previous = None
    for i, row in enumerate(rows):
        optical = row["net"]["source"]["prediction"]["optical"]
        require(row["i"] == i and (previous is not None or not optical), "training order")
        if previous is not None:
            contacts.observe(previous, optical)
        previous = inputs(fields(raster(base/"H239/train", row)), mode)
    if mode == "single":
        contacts.verify(state)
    return contacts


def probes(base):
    for name in ("H242", "H243", "H237"):
        root = base/name
        _, audit, rows = archive(root, "tests")
        if name == "H242":
            cases = [(145+j*17, "old", r["name"][0].lower())
                     for j,r in enumerate(audit["arms"]["joined"]["trials"])]
        elif name == "H243":
            cases = [(j*9, r["condition"], r["expected"]) for j,r in enumerate(audit["outcomes"])]
        else:
            cases = [(offset+j*34, "list" if offset == 9 else "path", goal)
                     for offset in (9,145) for j,goal in enumerate("dsvp")]
        for i, group, target in cases:
            row = rows[i]
            require(row["i"] == i and row["slot"] == (0 if name == "H243" else 9)
                    and row["task"] in (34,36,38,40,42), "wrong probe")
            yield root, row, dict(study=name, i=i, task=row["task"], group=group, target=target,
                                  sensor=row["sensor"], values={})


def measure(base):
    root = base/"H242"
    meta = k.read(root/"course.json")
    state = anticipation_study.header(root/"course.nvm")
    rows = checked_lines(root/"course.jsonl", meta["trace"])
    require(len(rows) == meta["samples"] == 48 and meta["protocol"] == "H242" and
            meta["reference"] == journal.fingerprint(base/"H239/course.json") and
            meta["endpoint"]["sha256"] == journal.fingerprint(root/"course.nvm"), "training origin")
    cases = list(probes(base))
    require(len(cases) == 32, "case coverage")
    summary = {}
    for mode in MODES:
        layer = train(base, rows, mode, state)
        record = layer.snapshot()
        for folder, row, case in cases:
            levels = layer.thresholds(inputs(fields(raster(folder/"tests", row)), mode))
            if mode == "single" and case["study"] != "H237":
                from .lookup_effect import threshold
                require(levels == threshold(row["net"]), "reference readout")
            case["values"][mode] = dict(limits=levels,
                strict=sorted(k for k,t in levels.items() if t == 0),
                eight=sorted(k for k,t in levels.items() if t <= 8))
        for n in (3,4):
            wanted = [(v["target"], v["values"][mode]["limits"]) for _,_,v in cases[:8+n]]
            rejected = [(None, v["values"][mode]["limits"]) for _,_,v in cases[20:20+n]]
            require(all(v["group"] == "last" for _,_,v in cases[20:20+n]), "negative controls")
            record[str(n)] = dict(first=interval(wanted), with_last_silent=interval(wanted+rejected))
        summary[mode] = record
        print(mode, record, flush=True)
    return dict(protocol="H247", source=journal.fingerprint(Path(__file__)),
                plan=journal.fingerprint(Path(__file__).with_name("H247.md")),
                references={s:journal.fingerprint(base/s/"tests/audit.json")
                            for s in ("H237", "H242", "H243")},
                course=meta["endpoint"]["sha256"], summary=summary, cases=[v for _,_,v in cases])


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    folder = cli.parse_args().archive.resolve()
    data = measure(folder)
    (folder/"H247").mkdir(exist_ok=True)
    dest = folder/"H247/results.json"
    with dest.open("x") as stream:
        print(journal.compact(data), file=stream)
    print("verified", journal.fingerprint(dest))
