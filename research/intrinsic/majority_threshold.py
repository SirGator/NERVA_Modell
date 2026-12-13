"""H184. Exact ratio thresholds in the local H183 history and fixed-input motor controls.

This is retrospective. The phase labels are used only for subtraction tests
after reconstructing both checkpoints. No change is made to an experiment.
"""
import argparse
from fractions import Fraction
import os
from pathlib import Path

import numpy as np
from observatory import journal
from .audit import require
from . import majority_study as lab, panel_drive as drive, rate_profiles, tail_motor, variety_rates
from . import duration_replay, terminal_audit as k
from .long_audit import checked_lines
from .order_replay import memory
from .repeat_lesson import image
from .trace_audit import score_trial


def intervals(a, z):
    """The lower endpoint is included. Only the last interval contains one."""
    require(a.ndim == 1 and z.ndim == 2 and a.dtype == z.dtype == np.int64 and len(a) == len(z)
            and z.shape[1] > 0 and np.all((0 <= a) & (a <= 1024))
            and np.all((0 <= z) & (z <= a[:,None])), "pattern counts")
    levels = {Fraction(0)}
    for width, cells in zip(a,z,strict=True):
        if width:
            levels.update(Fraction(int(v),int(width)) for v in cells)
    edges = sorted(levels)
    for i,lo in enumerate(edges):
        hi = edges[i+1] if i+1 < len(edges) else Fraction(1)
        bits = z*lo.denominator > a[:,None]*lo.numerator
        yield lo,hi,i == len(edges)-1,bits.astype(np.int64)


def result(v):
    require(v.shape == (2,8), "two cues by eight questions")
    slow = v >= 0
    hits = (slow == (np.arange(8)%2 == 0)).reshape(2,2,4)
    return dict(currents=v.tolist(),hits=int(hits.sum()),complete=int(hits.all(2).sum()),
                patterns=["".join("+" if b else "-" for b in col) for col in slow])


def scan(root,study):
    _, branches, _ = drive.courses(root.parent)
    x,z,rows = drive.unpack(branches["AA"])
    a = np.array([r["active"] for r in rows],dtype=np.int64)
    q = []
    for t in lab.desk.INDICES:
        raw = k.pixels(root/"setup",study["images"][str(t)]).translate(k.ATTENUATE)
        q.append(image(np.frombuffer(raw,np.uint8).reshape(800,1280,3).sum(2,dtype=np.int16)))
    q = np.stack(q)
    d = memory(root/"AA.nvm")
    factor = drive.project(x,q,z,d)
    mm = memory(root/"MM.nvm")
    majority = (2*z > a[:,None]).astype(np.int64)
    drive.endpoint(x,majority,mm)
    for arm,signal in (("AA",z),("MM",majority)):
        expected = np.array([study["predictions"][arm][str(t)] for t in lab.desk.INDICES])
        require(np.array_equal(factor.T@signal,expected), "archived current")
    ports = drive.CHANNELS
    levels = []
    for lo,hi,last,bits in intervals(a,z[:,ports]):
        v = bits.T @ factor
        # Independent check at an interior point, with exact comparisons.
        mid = (lo+hi)/2
        test = np.array([[int(bool(w) and Fraction(int(j),int(w)) > mid) for j in c]
                         for w,c in zip(a,z[:,ports],strict=True)],dtype=np.int64)
        c = d.n*(test.T@x)-np.outer(test.sum(0),d.sx)
        require(np.array_equal(bits,test) and np.array_equal(v,c@np.sign(d.n*q-d.sx).T),
                "threshold or readout")
        levels.append(dict(start=str(lo),stop=str(hi),closed=last,events=bits.sum(0).tolist(),**result(v)))
    # Diagnose the effect of deleting only the contributions from erasures.
    # This privileged mask is never used in either neural rule.
    removed = {}
    for letter in ("b","n","k","q","all"):
        mask = np.array([r["kind"] == "erase" and letter in (r["letter"],"all") for r in rows])
        active = majority[:,ports].copy()
        active[mask] = 0
        removed[letter] = dict(count=int(mask.sum()),**result(active.T @ factor))
    return dict(intervals=levels,without=removed,majority=result(majority[:,ports].T@factor))


def motor(root,study):
    folder = root/"tests"
    meta, audit = (k.read(folder/f) for f in ("meta.json","audit.json"))
    require(meta["protocol"] == audit["protocol"] == "H183" and audit["replayed"]
            and meta["study"] == journal.fingerprint(root/"study.json")
            and audit["manifest_sha256"] == journal.fingerprint(folder/"meta.json"), "guest evidence")
    rows = checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])
    require(len(rows) == 192 and len(meta["runs"]) == 32, "test extent")
    exe = tail_motor.verified(root.parent/"setup-H144")
    results, starts = [], {}
    for j,(run,case) in enumerate(zip(meta["runs"],lab.schedule(),strict=True)):
        seq = rows[6*j:6*j+6]
        duration_replay.validate(case,j,6*j,run,seq)
        old,before,tick,binary = lab.origin(root,study,"tests",case.arm)
        require((run["old"],run["before"],run["tick"],run["binary"]) == (old,before,tick,binary),
                "trial origin")
        if old not in starts:
            starts[old] = tail_motor.header(root/old,before)
        info = variety_rates.counterfactual(starts[old],exe,case,seq)
        obs = score_trial(seq)
        current = study["predictions"][case.arm][str(case.task)][k.PORTS.index(case.cue)]
        require(info["observed"] == obs["slots"][0] and
                current == seq[1]["net"]["dendritic"]["current"][k.PORTS.index(case.cue)], "trial")
        if info["sufficient"]:
            require(info["observed"] == (case.cue if current >= 0 else None)
                    and info["flipped"] == (None if current >= 0 else case.cue), "rate sufficiency")
        results.append(dict(info,current=current,slots=obs["slots"]))
    return dict(summary=variety_rates.summarize(results),results=results,receipt=tail_motor.receipt(exe.parent),
                profiles=journal.fingerprint(Path(rate_profiles.__file__)),audit=journal.fingerprint(folder/"audit.json"))


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    root = args.archive.resolve()
    require(not args.output.exists() and not args.output.is_symlink() and
            not args.output.resolve().is_relative_to(root), "preserve archive and analysis")
    study = lab.verify(root)
    report = dict(protocol="H184",study=journal.fingerprint(root/"study.json"),
                  source=journal.fingerprint(Path(__file__)),drive=journal.fingerprint(Path(drive.__file__)),
                  scan=scan(root,study),motor=motor(root,study))
    with args.output.open("x") as stream:
        stream.write(journal.compact(report))
    print(report["motor"]["summary"])
    for row in report["scan"]["intervals"]:
        print(row["start"],row["stop"],row["patterns"],row["hits"],row["complete"])
