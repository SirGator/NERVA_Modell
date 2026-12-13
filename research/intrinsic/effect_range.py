"""H215. Frozen visual readout, with no keys, feedback or weight updates.

Only the no-copy windows are candidates for the proposed learning input.
An optical probe on the other windows omits the copy term deliberately. It
does not reconstruct the network's drive or its actions during H211.
"""
import argparse
from collections import Counter
import os
from pathlib import Path

import numpy as np
from observatory import journal
from . import gated_contacts, live_contacts
from .audit import require
from .boundary_feedback import probes
from .feedback_contacts import digest
from .own_effect import local
from .sequence_origin import archive
from .terminal_audit import PORTS, read


FACTORS = (*range(1, 17), "dual")
ARMS = ("clean", "erase")
END = 29232


def distances(on, active):
    """Cardinality of each symmetric difference. A pattern is a set, not a count."""
    require(on.ndim == 2 and on.dtype == np.bool_, "Boolean contact mask")
    ids = list(active)
    require(all(isinstance(i, (int, np.integer)) and not isinstance(i, (bool, np.bool_))
                and 0 <= i < on.shape[1] for i in ids) and len(ids) == len(set(ids)), "pattern IDs")
    flags = np.zeros(on.shape[1], dtype=bool)
    flags[ids] = True
    return np.count_nonzero(on != flags, axis=1)


def firing(size, delta, factor):
    if factor == "dual":
        strict = firing(size, delta, 16)
        return strict or firing(size, delta, 4)
    require(type(factor) is int and 1 <= factor <= 16, "distance factor")
    return np.flatnonzero(size-factor*delta >= 8).tolist()


def response(on, active, factor=16):
    """Return all firing ports. Even a strict tie suppresses the fallback."""
    return firing(len(active), distances(on, active), factor)


def probe(on, active, target, **fields):
    delta = distances(on, active)
    x = len(active)
    hits = {str(f):[PORTS[i] for i in firing(x, delta, f)] for f in FACTORS}
    require(hits["16"] == [PORTS[i] for i in local(on, active, None)["fired"]], "reference drive")
    return dict(**fields, target=target, x=x, distance=delta.tolist(), fired=hits)


def source(previous, row):
    """Classify the stimulus transition, never the decision at its endpoint."""
    slot = row["slot"]
    if slot == 0:
        require(not row["executed"], "unexpected copy at start")
        return "start", None
    require(previous["trial"] == row["trial"] and previous["slot"]+1 == slot
            and previous["sent"] == row["executed"], "nonadjacent transition")
    if slot == 6:
        require(not (row["executed"] or previous["external"] or previous["perturb"]), "key before reset")
        return "reset", None
    if previous["external"]:
        require(not (row["executed"] or previous["perturb"]), "overlapping demonstration")
        key, = previous["external"]
        return "demo", key
    if row["executed"]:
        key, = row["executed"]
        return ("own_lab" if previous["perturb"] else "own"), key
    if previous["perturb"]:
        key, = previous["perturb"]
        return "lab", key
    return ("demo_pause" if slot < 6 else "pause"), None


def windows(on, rows):
    output = []
    previous = None
    for row in rows:
        kind, target = source(previous, row)
        output.append(probe(on, row["net"]["local"]["active"], target,
                            kind=kind, i=row["i"], episode=row["episode"], slot=row["slot"],
                            role=row["role"], copy=row["executed"], lab=row["slot"] != 0 and
                            bool(previous["perturb"])))
        previous = row
    return output


def groups(events):
    primary = {k:[e for e in events if e["kind"] == k] for k in
               ("demo","start","reset","demo_pause","pause","lab","own","own_lab")}
    require(sum(map(len, primary.values())) == len(events), "unclassified observation")
    other = [e for e in events if not e["copy"] and e["kind"] != "demo"]
    copies = [e for e in events if e["copy"]]
    return dict(**primary,
                demo_enter=[e for e in primary["demo"] if e["target"] == "ret"],
                demo_letters=[e for e in primary["demo"] if e["target"] != "ret"],
                no_copy=[e for e in events if not e["copy"]],
                outside=other,
                outside_active=[e for e in other if e["x"]],
                resets=primary["start"]+primary["reset"],
                no_action=primary["pause"]+primary["demo_pause"],
                no_external=primary["pause"]+primary["demo_pause"]+primary["own"],
                optical=copies,
                optical_active=[e for e in copies if e["x"]],
                optical_empty=[e for e in copies if not e["x"]])


def summary(events, factor):
    """Miss, wrong singleton and multiport responses are distinct outcomes."""
    events = list(events)
    outputs = Counter()
    fired = ambiguous = exact = wrong = off_target = 0
    for e in events:
        keys = e["fired"][str(factor)]
        wanted = e["target"]
        fired += bool(keys)
        ambiguous += len(keys) > 1
        exact += keys == [wanted]
        wrong += len(keys) == 1 and keys != [wanted]
        off_target += any(k != wanted for k in keys)
        outputs[(wanted, tuple(keys))] += 1
    return dict(n=len(events), fired=fired, silent=len(events)-fired, exact=exact,
                wrong_single=wrong, ambiguous=ambiguous, off_target=off_target,
                confusion=[dict(target=k, fired=list(v), n=n) for (k,v),n in outputs.items()])


def evaluate(on, rows, templates):
    letters = [probe(on, active, k) for k,active in templates.items()]
    events = windows(on, rows)
    selection = dict(letters=letters, **groups(events))
    require(len(events) == 136 and len(letters) == 26 and len(selection["demo"]) == 28
            and len(selection["demo_enter"]) == 8 and len(selection["resets"]) == 16,
            "incomplete evaluation")
    factors = {str(f):{name:summary(group, f) for name,group in selection.items()} for f in FACTORS}
    return dict(letters=letters, windows=events, factors=factors)


def measure(root):
    require(root.name == "H211", "expected H211")
    # Replay every archived raster transition and the original local updates,
    # including intermediate checkpoints. None of the candidate factors is used.
    stamp = root.parent/"setup-H211/contacts.json"
    reference = gated_contacts.measure(root)
    require(journal.compact(reference) == stamp.read_text(), "different H211 contact reconstruction")
    templates, signature = probes(root.parent/"H136")
    require(signature == reference["reference"], "changed H136 templates")
    runs, audit, rows = archive(root, "train")
    require(len(rows) == audit["windows"] == 272 and len(runs) == 4 and
            audit["manifest_sha256"] == reference["training"], "training coverage")
    for folder in (root/"train", root.parent/"H136/tests"):
        meta = read(folder/"meta.json")
        for name in ("actions.jsonl","clock.jsonl","guest.mp4"):
            require(journal.fingerprint(folder/name) == meta["hashes"][name], "changed recording")
    arms = {}
    for arm in ARMS:
        name = f"train/states/{arm}-1.nvm"
        run, = (r for r in runs if r["save"] == name)
        end = reference["arms"][arm]["endpoints"]["8"]
        require(run["tick"]+32*run["count"] == END and
                run["after"] == end["checkpoint"] == journal.fingerprint(root/name), "endpoint")
        model, _, _ = live_contacts.history(root/name, END)
        on = model.on
        require(digest(on) == end["original"]["mask"], "conducting switches")
        on.setflags(write=False)
        result = evaluate(on, [r for r in rows if r["arm"] == arm], templates)
        require(all(e["fired"]["16"] == end["original"]["letters"][e["target"]]["fired"]
                    for e in result["letters"]), "different H136 probe")
        arms[arm] = dict(checkpoint=run["after"], mask=digest(on), contacts=int(on.sum()), **result)
    return dict(protocol="H215", source=journal.fingerprint(Path(__file__)),
                plan=journal.fingerprint(Path(__file__).with_name("H215.md")),
                training=reference["training"], audit=reference["audit"], reference=signature,
                controls=journal.fingerprint(stamp), ports=list(PORTS), tick=END, arms=arms)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    root = args.archive.resolve()
    require(not args.output.exists() and not args.output.is_symlink() and
            not args.output.resolve().is_relative_to(root), "preserve archive and results")
    report = measure(root)
    args.output.parent.mkdir(exist_ok=True, parents=True)
    with args.output.open("x") as stream:
        stream.write(journal.compact(report))
    for arm,data in report["arms"].items():
        print(arm, "factor, H136 hits, demo hits, other no-copy activity, optical copy hits")
        for factor,counts in data["factors"].items():
            print(factor, counts["letters"]["exact"], counts["demo"]["exact"],
                  counts["outside"]["fired"], counts["optical"]["exact"])
    print(journal.fingerprint(args.output))
