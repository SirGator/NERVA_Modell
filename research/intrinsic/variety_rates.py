"""H171. Apply H168's exact rate counts to the first free decision of every test.

The column independence and rank argument is the one in CheckRateProfiles.lean.
Hold each recorded input fixed. The 2**87 assignments are possibilities of the
motor calculation, not probabilities or a claim that every profile is reachable.
"""
import argparse
import os
from pathlib import Path

from observatory import journal
from . import duration_replay, rate_profiles as rates, tail_motor, terminal_audit as k
from . import variety_study as lab
from .audit import require
from .long_audit import checked_lines


def counterfactual(start, exe, case, batch):
    seq = batch[:3]
    require(case.gate == 2 and len(seq) == 3 and not any(r["executed"] for r in seq)
            and not any(r["sent"] for r in seq[:2]), "feedback before first free choice")
    result = rates.check(seq, rates.replay(start,exe,seq), case.cue)
    for branch in ("slow","fast"):
        counts = result[branch]
        require(counts["total"] == counts["quiet"]+counts["ties"]+sum(counts["winners"]) == 2**86,
                "incomplete rate partition")
    return result


def summarize(results):
    return dict(trials=len(results), sufficient=sum(r["sufficient"] for r in results),
                switches=sum(r["observed"] != r["flipped"] for r in results),
                fast_quiet=sum(r["fast"]["quiet"] == 2**86 for r in results),
                with_ties=sum(bool(r["slow"]["ties"] or r["fast"]["ties"]) for r in results))


def measure(root):
    study = lab.verify(root)
    folder = root/"tests"
    meta,audit = (k.read(folder/f) for f in ("meta.json","audit.json"))
    train = k.read(root/"train/audit.json")
    require(meta["protocol"] == audit["protocol"] == train["protocol"] == "H171"
            and meta["role"] == audit["role"] == "tests" and train["role"] == "train"
            and meta["completed"] and audit["replayed"] and train["replayed"]
            and meta["study"] == journal.fingerprint(root/"study.json")
            and meta["lessons"] == train["manifest_sha256"] == journal.fingerprint(root/"train/meta.json")
            and audit["manifest_sha256"] == journal.fingerprint(folder/"meta.json"), "H171 archive")
    rows = checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])
    require(len(rows) == audit["windows"] == 384 and len(meta["runs"]) == audit["trials"] == 64,
            "test coverage")
    exe = tail_motor.verified(root.parent/"setup-H144")
    results,starts = [],{}
    for i,(run,case) in enumerate(zip(meta["runs"],lab.schedule(),strict=True)):
        batch = rows[6*i:6*i+6]
        duration_replay.validate(case,i,6*i,run,batch)
        old,before,tick,binary = lab.origin(root,study,"tests",case.arm)
        require((run["old"],run["before"],run["tick"],run["binary"]) == (old,before,tick,binary)
                and train["endpoints"][old]["sha256"] == before, "motor origin")
        if old not in starts:
            starts[old] = tail_motor.header(root/old,before)
        require(starts[old]["tick"] == tick, "wrong motor clock")
        results.append(counterfactual(starts[old],exe,case,batch))
    require(len(starts) == 4 and len(results) == 64, "branch coverage")
    summary = summarize(results)
    print("all",summary)
    for arm in lab.ARMS:
        for base in (34,38):
            group = [r for r in results if r["arm"] == arm and base <= r["task"] < base+4]
            require(len(group) == 8, "wording coverage")
            print(arm,base,summarize(group))
    return dict(protocol="H171",method="H168",recording=audit["manifest_sha256"],
                audit=journal.fingerprint(folder/"audit.json"),training=journal.fingerprint(root/"train/audit.json"),
                source=journal.fingerprint(Path(__file__)),profiles=journal.fingerprint(Path(rates.__file__)),
                plan=journal.fingerprint(Path(__file__).with_name("H171.md")),
                motor=tail_motor.receipt(exe.parent),ports=k.PORTS,summary=summary,results=results)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    require(not args.output.exists() and not args.output.resolve().is_relative_to(args.archive.resolve()),
            "preserve recording")
    journal.store(args.output,measure(args.archive.resolve()))
