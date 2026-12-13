"""H205. Fixed-mask capacity for observed terminal changes, entirely offline."""
import argparse
from collections import Counter
from itertools import combinations
import os
from pathlib import Path

import numpy as np
from observatory import journal
from . import damped_contacts as damped, feedback_contacts as base, live_contacts as live
from . import terminal_audit as k
from .audit import require
from .boundary_feedback import after_grid
from .local_pattern import patterns
from .sequence_origin import archive, raster

THRESHOLD = 8
LETTERS = "lpswd"
ENTER = k.PORTS.index("ret")


def drive(mask, active):
    """Without a key copy, measured in the existing local drive units."""
    return len(active)-16*len(set(active) ^ set(mask))


def solve(x, y):
    """Maximize the lesser drive. Every mask has distances summing to at least d.

    For distances a,b there is an i in [0,d] with i <= a and d-i <= b.
    Flipping i elements of the symmetric difference starting from X attains
    these latter distances. Thus the d+1 cases cover an optimum over all masks.
    """
    x, y = set(x), set(y)
    toggles = sorted(x ^ y)
    d = len(toggles)
    # Break ties by the smaller distance to X, then by ascending pattern ID.
    i = max(range(d+1), key=lambda j:min(len(x)-16*j, len(y)-16*(d-j)))
    witness = x ^ set(toggles[:i])
    drives = {name:[drive(mask,x), drive(mask,y)]
              for name, mask in (("x",x), ("y",y), ("witness",witness))}
    best = min(drives["witness"])
    bonus = max(0, THRESHOLD-best)
    radii = [(len(image)-THRESHOLD)//16 for image in (x,y)]
    require((min(radii) >= 0 and sum(radii) >= d) == (bonus == 0), "radius test")
    return dict(sizes=[len(x),len(y)], common=len(x & y), distance=d, radii=radii,
                possible=bonus == 0, highest_threshold=best, bonus=bonus,
                split=[i,d-i], witness=sorted(witness), drives=drives)


def mask(path, live_rule):
    return path.model.on if live_rule else path.model.w > 0


def check_end(root, run, path, live_rule):
    saved = root/run["save"]
    require(run["after"] == journal.fingerprint(saved), "checkpoint identity")
    tick = run["tick"]+32*run["count"]
    if live_rule:
        live.check_state(saved, tick, path)
    else:
        model, grid, spikes = damped.history(saved, tick)
        require(np.array_equal(model.w, path.model.w) and np.array_equal(grid, path.last)
                and spikes == path.spikes, "H199 local trajectory")


def arrival(previous, row):
    """The producing key is attached to the preceding window, even at slot 16."""
    if not previous or not (previous["external"] or previous["sent"] == ["ret"]):
        return None
    require(previous["trial"] == row["trial"] and previous["slot"]+1 == row["slot"]
            and previous["sent"] == row["executed"], "effect timing")
    if previous["external"]:
        require(not row["executed"] and previous["after"] == row["image"], "external demo")
        key, = previous["external"]
        return ("X" if row["task"] == 8 else "Y") if key == "ret" else key
    return "own"


def branch(root, parts, arm, rows, audit, templates):
    live_rule = root.name == "H203"
    path = live.LivePathway() if live_rule else damped.DampedPathway()
    before, older, prior, pending = journal.fingerprint(root/"start.nvm"), None, "start.nvm", ["r"]
    examples, own, endpoints = [], [], {}
    for part, run in enumerate(parts):
        require(run["part"] == part and run["count"] == 68 and run["old"] == prior
                and run["before"] == before and run["previous"] == pending
                and run["tick"] == base.local_build.START+part*68*32
                and run["after"] == audit["endpoints"][run["save"]]["sha256"], "training block")
        for j in range(68):
            i = part*68+j
            row = rows[run["first"]+j]
            base.validate(row, arm, i//17, i%17, pending)
            kind = arrival(older, row)
            if kind:
                port = ENTER if kind in ("X","Y","own") else k.PORTS.index(kind)
                line = np.flatnonzero(mask(path, live_rule)[port]).tolist()
                last = path.last
            obs = path.sample(raster(root/"train", row), pending)
            base.verify_response(row["net"], obs, pending)
            if kind:
                fields = obs["active"]
                raw = drive(line, fields)
                measured = obs["drive"][port]
                require(measured == raw-128*int(kind == "own"), "drive before learning")
                item = dict(kind=kind, index=row["i"], episode=row["episode"], slot=row["slot"],
                            contacts=len(line), drive=measured, no_copy=raw, fired=port in obs["fired"])
                if kind == "own":
                    reset = arm == "reset" and row["slot"] == 16
                    require(reset or older["after"] == row["image"], "missing own effect")
                    after = patterns(last, after_grid(root/"train", older)) if reset else fields
                    own.append(dict(item, active=fields, after=after, reset=reset))
                else:
                    require(templates.setdefault(kind, fields) == fields, "varying demonstration")
                    examples.append(item)
            older, pending = row, row["sent"]
        require(not pending and run["pending"] == pending, "pending feedback")
        check_end(root, run, path, live_rule)
        before, prior = run["after"], run["save"]
        endpoints[str(4*(part+1))] = np.flatnonzero(mask(path, live_rule)[ENTER]).tolist()
    require(Counter(item["kind"] for item in examples) == {key:4 for key in LETTERS+"XY"}
            and len(own) == audit["arms"][arm]["own"]["keys"].get("ret",0), "event coverage")
    return dict(windows=len(path.events), demonstrations=examples, own=own, endpoints=endpoints)


def score_own(events, lines, bonus, field):
    """Count windows and distinct sets separately. No copy subtraction in this probe."""
    unique = {tuple(event[field]) for event in events}
    result = dict(windows=len(events), distinct=len(unique))
    for name, line in lines.items():
        values = [drive(line, event[field]) for event in events]
        result[name] = dict(drives=values, hits=sum(d >= THRESHOLD for d in values),
                            raised=sum(d+bonus >= THRESHOLD for d in values),
                            distinct_hits=sum(drive(line,x) >= THRESHOLD for x in unique),
                            distinct_raised=sum(drive(line,x)+bonus >= THRESHOLD for x in unique))
    return result


def measure(directory):
    roots = [directory/name for name in ("H199","H203")]
    require(all((root/"train/audit.json").is_file() for root in roots), "both full audits required")
    records, templates, all_own = {}, {}, []
    for root in roots:
        runs, audit, rows = archive(root, "train")
        require(len(rows) == audit["windows"] == 272 and
                sorted(r["first"] for r in runs) == [0,68,136,204], "training coverage")
        arms = {}
        for arm in base.ARMS:
            parts = sorted((r for r in runs if r["arm"] == arm), key=lambda r:r["part"])
            require(len(parts) == 2, "missing branch")
            arms[arm] = branch(root, parts, arm, rows, audit, templates)
            all_own.extend(arms[arm]["own"])
        records[root.name] = dict(training=audit["manifest_sha256"],
                                  audit=journal.fingerprint(root/"train/audit.json"), arms=arms)
    pairs = {a+b:solve(templates[a], templates[b]) for a,b in [("X","Y"), *combinations(LETTERS,2)]}
    xy = pairs["XY"]
    lines = dict(x=templates["X"], y=templates["Y"], witness=xy["witness"])
    for study in records.values():
        for arm in study["arms"].values():
            arm["fixed"] = score_own(arm["own"], lines, xy["bonus"], "active")
            for step, line in arm["endpoints"].items():
                arm["endpoints"][step] = dict(mask=line, drives=[drive(line,templates[t]) for t in "XY"],
                                             own=[drive(line,event["active"]) for event in arm["own"]])
    return dict(protocol="H205", source=journal.fingerprint(Path(__file__)),
                plan=journal.fingerprint(Path(__file__).with_name("H205.md")), threshold=THRESHOLD,
                recordings=records, templates=templates, pairs=pairs, resets=sum(e["reset"] for e in all_own),
                own=score_own(all_own, lines, xy["bonus"], "active"),
                after=score_own(all_own, lines, xy["bonus"], "after"))


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    root, output = args.archive.resolve(), args.output.resolve()
    require(not output.exists() and not args.output.is_symlink() and
            (not output.is_relative_to(root) or output.parent == root/"setup-H205"), "preserve archives")
    data = journal.compact(measure(root))
    output.parent.mkdir(exist_ok=True, parents=True)
    with output.open("x") as stream:
        stream.write(data)
    print(journal.fingerprint(output))
