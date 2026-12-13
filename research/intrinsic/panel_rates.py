"""H176. Test rate sufficiency across menus and compare against fixed copy totals."""
import argparse
import os
from pathlib import Path

from observatory import journal
from . import correction_control, duration_replay, panel_study as lab, rate_profiles
from . import tail_motor, terminal_audit as k, variety_rates
from .audit import require
from .long_audit import checked_lines
from .trace_audit import score_trial


def summarize(group):
    return dict(variety_rates.summarize(group),
                agrees=sum(r["first_matches"] for r in group),
                solved=sum(r["solved"] for r in group),
                later=sum(any(r["slots"][1:]) for r in group))


def measure(root):
    study = lab.verify(root)
    folder = root/"tests"
    meta,audit = (k.read(folder/f) for f in ("meta.json","audit.json"))
    train = k.read(root/"train/audit.json")
    require(meta["protocol"] == audit["protocol"] == train["protocol"] == "H176"
            and meta["role"] == audit["role"] == "tests" and train["role"] == "train"
            and meta["completed"] and audit["replayed"] and train["replayed"]
            and meta["study"] == journal.fingerprint(root/"study.json")
            and meta["lessons"] == train["manifest_sha256"] == journal.fingerprint(root/"train/meta.json")
            and audit["manifest_sha256"] == journal.fingerprint(folder/"meta.json"), "H176 archive")
    rows = checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])
    require(len(rows) == audit["windows"] == 576 and len(meta["runs"]) == audit["trials"] == 96,
            "test coverage")
    exe = tail_motor.verified(root.parent/"setup-H144")
    results,starts = [],{}
    trials = zip(meta["runs"],lab.schedule(),audit["comparison"]["currents"],strict=True)
    for i,(run,case,comparison) in enumerate(trials):
        batch = rows[6*i:6*i+6]
        duration_replay.validate(case,i,6*i,run,batch)
        old,before,tick,binary = lab.origin(root,study,"tests",case.arm)
        require((run["old"],run["before"],run["tick"],run["binary"]) == (old,before,tick,binary)
                and train["endpoints"][old]["sha256"] == before,"motor origin")
        if old not in starts:
            starts[old] = tail_motor.header(root/old,before)
        require(starts[old]["tick"] == tick, "wrong motor clock")
        r = variety_rates.counterfactual(starts[old],exe,case,batch)
        actual = score_trial(batch)
        x = batch[1]["net"]["dendritic"]["current"][k.PORTS.index(case.cue)]
        require((comparison["trial"],comparison["expected"],comparison["observed"]) == (i,x,x)
                and r["observed"] == actual["slots"][0],"recorded current and response")
        predicted = case.cue if x >= 0 else None
        if r["sufficient"]:
            require(predicted == r["observed"] and r["flipped"] == (None if x >= 0 else case.cue),
                    "rate implication")
        results.append(dict(r,first_matches=predicted == r["observed"],current=x,slots=actual["slots"],
                            solved=actual["once"] if case.task%2 == 0 else actual["silent"]))
    require(len(starts) == 4 and len(results) == 96, "branch coverage")
    summary = summarize(results)
    print("all",summary)
    groups = []
    for arm in lab.ARMS:
        for base in lab.BASES:
            group = [r for r in results if r["arm"] == arm and base <= r["task"] < base+4]
            g = [q for q in audit["quartets"] if (q["arm"],q["base"]) == (arm,base)]
            require(len(group) == 8 and len(g) == 2 and {q["cue"] for q in g} == set("pz") and
                    sum(q["hits"] for q in g) == sum(r["solved"] for r in group),"menu coverage")
            traces = [q["responses"] for q in g]
            # Do not silently discard a response outside the two-state control.
            matched = None if any("?" in t for t in traces) else correction_control.matched(traces)
            groups.append(dict(arm=arm,base=base,matched=matched,**summarize(group)))
            print(arm,base,summarize(group))
    return dict(protocol="H176",method="H168",source=journal.fingerprint(Path(__file__)),
                audit=journal.fingerprint(folder/"audit.json"),training=journal.fingerprint(root/"train/audit.json"),
                profiles=journal.fingerprint(Path(rate_profiles.__file__)),
                control=journal.fingerprint(Path(correction_control.__file__)),
                counterfactual=journal.fingerprint(Path(variety_rates.__file__)),
                motor=tail_motor.receipt(exe.parent),ports=k.PORTS,summary=summary,groups=groups,results=results)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    require(not args.output.exists() and not args.output.resolve().is_relative_to(args.archive.resolve()),
            "preserve recording")
    journal.store(args.output,measure(args.archive.resolve()))
