"""H230. Frozen readout of optical successors, without a motor connection.

python -B -m intrinsic.optical_successor "$INTR" "$INTR/setup-H230/results.json"
"""
import argparse
from collections import Counter
import os
from pathlib import Path

import numpy as np
from observatory import journal
from . import live_contacts, quiet_study as lab
from .audit import require
from .effect_range import response
from .hundred_controls import memory_limit
from .local_pattern import patterns
from .sequence_origin import archive, raster
from .terminal_audit import COMMANDS, PORTS, read

QUIET = len(PORTS)
NAMES = (*PORTS, "quiet")
LAGS = (1, 0, 2)


def observe(on, previous, current, net, first=False):
    """Rebuild the signed change set and the dual readout before copy suppression."""
    active = patterns(previous, current)
    optical = [] if first else response(on, active, "dual")
    require(net["local"]["active"] == active and net["prediction"]["optical"] == optical,
            "optical response differs from the archived frame")
    # At course entry local optics still has an older image. H220 starts
    # its predictive layer with an empty trace, so this is not a teaching pair.
    return dict(active=len(active), optical=optical, quiet=not first and not active)


def posts(frame):
    return [QUIET] if frame["quiet"] else frame["optical"]


def learn(frames, lag):
    """Pure sensory input. No wrap, trial boundaries, key names or right answers."""
    require(lag in LAGS and len(frames) > lag, "unsupported lag")
    weights = Counter()
    for j in range(max(lag, 1), len(frames)):
        for x in frames[j-lag]["optical"]:
            for y in posts(frames[j]):
                weights[x, y] = min(2, weights[x, y]+1)
    return weights


def predict(weights, optical):
    return [y for y in range(len(NAMES)) if any(weights.get((x, y), 0) == 2 for x in optical)]


def event(weights, before, after):
    proposed = predict(weights, before["optical"])
    observed = posts(after)
    return dict(pre=[PORTS[x] for x in before["optical"]],
                prediction=[NAMES[y] for y in proposed], observed=[NAMES[y] for y in observed],
                exact=proposed == observed)


def comparison(task, sent, prediction):
    """Only for reporting, after the complete optical readout."""
    goal = COMMANDS[task % 2]
    started = next((command for command in COMMANDS if command[:1] == sent), None)
    correct = sent == goal[:1]
    return dict(wanted=goal, first=sent, started=started, correct_start=correct,
                desired_exact=prediction == goal[1:2] if correct else None,
                continuation_exact=prediction == started[1:2] if started else None)


def totals(rows):
    def counts(selected):
        return dict(n=len(selected), predicted=sum(bool(r["prediction"]) for r in selected),
                    exact=sum(r["exact"] for r in selected))
    result = dict(all=counts(rows), active_pre=counts([r for r in rows if r["pre"]]),
                  optical=counts([r for r in rows if r["observed"] and "quiet" not in r["observed"]]),
                  quiet=counts([r for r in rows if "quiet" in r["observed"]]),
                  unrecognized=counts([r for r in rows if not r["observed"]]))
    if rows and "correct_start" in rows[0]:
        correct = [r for r in rows if r["correct_start"]]
        other = [r for r in rows if not r["correct_start"] and r["started"]]
        result.update(correct_start=dict(**counts(correct), desired=sum(r["desired_exact"] for r in correct)),
                      other_start=dict(**counts(other), continuation=sum(r["continuation_exact"] for r in other)),
                      unknown_start=counts([r for r in rows if not r["started"]]))
    return result


def course(root):
    info = lab.course(root)
    folder, source = lab.old.teaching(root)
    rows = lab.k.h.lines(root/"course.jsonl")
    require(len(source) == len(rows) == 48 and info["start"]["tick"] == lab.START
            and info["start"]["sha256"] == journal.fingerprint(root/"start.nvm"), "course origin")
    model, previous, _ = live_contacts.history(root/"start.nvm", lab.START)
    frames = []
    for j, (original, row) in enumerate(zip(source, rows, strict=True)):
        net = row["net"]
        require((row["i"], row["sensor"]) == (original["i"], original["sensor"])
                and net["start"] == (lab.START+32*j)*10000+1
                and net["end"] == (lab.START+32*(j+1))*10000
                and not any(any(t["copy"]) for t in net["bins"]), "course input or clock")
        gray = raster(folder, original)
        frame = observe(model.on, previous, gray, net, first=j == 0)
        require(frame["quiet"] or not any(net["quiet"]["changes"]), "unexpected quiet update")
        frames.append(frame)
        previous = gray
    end, last, _ = live_contacts.history(root/"course.nvm", lab.END)
    require(np.array_equal(end.on, model.on) and np.array_equal(end.w, model.w)
            and np.array_equal(last, previous), "course contacts or final image")
    return info, model.on, frames, source


def samples(root, arm, learned, on):
    _, audit, rows = archive(root, "tests")
    study = read(root/"study.json")
    require(study["parent"] == learned["endpoint"] and
            study["course"] == journal.fingerprint(root.parent/"H220/course.json") and
            len(rows) == audit["windows"] == (136 if arm == "keep" else 272), "guest history")
    folder = root/"tests"
    probes = []
    for r in rows:
        if r["arm"] != arm or r["slot"] != 10:
            continue
        i = r["i"]
        a, b, c = rows[i-1:i+2]
        require(all((s["slot"], s["arm"], s["stage"], s["task"], s["trial"]) ==
                    (j, arm, "second", 18+len(probes), r["trial"]) for j,s in enumerate((a,b,c), 9))
                and len(a["sent"]) == 1 and a["sent"] == b["executed"] and b["sent"] == c["executed"]
                and a["after"] == b["image"] and b["after"] == c["image"], "second task timeline")
        x, y, z = (raster(folder, s) for s in (a, b, c))
        current = observe(on, x, y, b["net"])
        following = observe(on, y, z, c["net"])
        probes.append(dict(i=i, task=r["task"], sent=a["sent"], current=current, following=following,
                           sensors=[s["sensor"] for s in (a,b,c)]))
    require(len(probes) == 8, "eight initial keystrokes")
    return audit, probes


def evaluate(frames, probes, lag):
    weights = learn(frames, lag)
    edges = [dict(pre=PORTS[x], post=NAMES[y], weight=w) for (x,y),w in sorted(weights.items())]
    course_rows = [dict(j=j, **event(weights, previous, current))
                   for j,(previous,current) in enumerate(zip(frames, frames[1:]))]
    result = dict(lag=lag, pairs=len(frames)-max(1,lag), edges=edges,
                  confirmed=sum(w == 2 for w in weights.values()),
                  course=dict(rows=course_rows, totals=totals(course_rows)))
    for arm, tests in probes.items():
        rows = []
        for test in tests:
            check = event(weights, test["current"], test["following"])
            judgment = comparison(test["task"], test["sent"], check["prediction"])
            rows.append(dict(i=test["i"], task=test["task"], **check, **judgment))
        result[arm] = dict(rows=rows, totals=totals(rows))
    return result


def measure(parent):
    info, on, frames, source = course(parent/"H220")
    keep, actual = samples(parent/"H227", "keep", info, on)
    reset, reference = samples(parent/"H223", "reset", info, on)
    require(keep["matched_h223"] == 72 and reset["matched_h220"] == 144 and
            keep["reference"] == journal.fingerprint(parent/"H223/tests/audit.json"), "paired audits")
    probes = dict(keep=actual, reset=reference)
    variants = [evaluate(frames, probes, lag) for lag in LAGS]
    return dict(protocol="H230", source=journal.fingerprint(Path(__file__)),
                plan=journal.fingerprint(Path(__file__).with_name("H230.md")),
                h211=journal.fingerprint(parent/"H211/train/audit.json"),
                course=journal.fingerprint(parent/"H220/course.json"), trace=info["trace"],
                h227=journal.fingerprint(parent/"H227/tests/audit.json"), h223=keep["reference"],
                frames=[dict(i=r["i"], sensor=r["sensor"], **f) for f,r in zip(frames, source, strict=True)],
                probes=probes, variants=variants)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    parent, output = args.archive.resolve(), args.output.resolve()
    require(not args.output.is_symlink() and not output.exists()
            and output.parent == parent/"setup-H230", "private output")
    memory_limit(100_000_000)
    result = measure(parent)
    output.parent.mkdir(exist_ok=True)
    with output.open("x") as f:
        f.write(journal.compact(result))
    for v in result["variants"]:
        print(v["lag"], v["confirmed"], [v[k]["totals"]["all"] for k in ("course", "keep", "reset")])
    print(journal.fingerprint(output))
