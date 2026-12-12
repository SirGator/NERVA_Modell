"""H141. Retrospective audit of Backspace and the timing of silent trials.

Only reads completed H135 and H141 archives. A reversed exposure order
is a calculation on the contact row, never a motor or guest intervention.
"""
import argparse
import os
from pathlib import Path

import numpy as np
from observatory import journal
from .audit import require
from .letter_optics import sensor
from .local_check import history
from .local_pattern import Contacts, patterns
from .long_audit import checked_lines
from . import terminal_audit as k, trace_replay, trace_study as lab

PORT = k.PORTS.index("backspace")


def recorded(folder, protocol):
    meta, audit = (k.read(folder/name) for name in ("meta.json", "audit.json"))
    digest = journal.fingerprint(folder/"meta.json")
    require(meta["protocol"] == protocol and meta["completed"] and audit["replayed"]
            and audit["manifest_sha256"] == digest
            and meta["study"] == journal.fingerprint(folder.parent/"study.json"), "unchecked archive")
    rows = checked_lines(folder/"journal.jsonl", meta["hashes"]["journal.jsonl"])
    return digest, meta["runs"], rows


def change(folder, before, after):
    require(before["after"] == after["image"], "break in visible history")
    a, b = (sensor(folder, r).astype(np.int16) for r in (before, after))
    active = patterns(a.sum(2), b.sum(2))
    require(active == after["net"]["local"]["active"], "change pattern mismatch")
    delta = b-a
    y, x = np.where(np.any(delta != 0, axis=2))
    if not len(x):
        return active, (0, 0), delta[:0, :0]
    return active, (int(x.min()), int(y.min())), delta[y.min():y.max()+1, x.min():x.max()+1]


def learn(events):
    model = Contacts()
    for active in events:
        model.advance(active, PORT)
    return model.w[PORT].copy()


def probe(weights, active):
    difference = len(set(np.flatnonzero(weights)) ^ set(active))
    return dict(mismatch=difference, drive=len(active)-16*difference)


def ticks(trials, field):
    """Report every tick with at least two values. Differences can return."""
    result = []
    for slot in (3, 4, 5):
        for j in range(32):
            values = np.asarray([t[slot]["net"]["bins"][j][field] for t in trials])
            for i in np.flatnonzero(np.ptp(values, axis=0)):
                result.append(dict(slot=slot, tick=j+1, ms=((slot-2)*32+j+1)*10, index=int(i),
                                   values={t[0]["cue"][0]: int(row[i]) for t,row in zip(trials, values, strict=True)}))
    return result


def measure(root):
    study = lab.verify(root)
    folder, source = root/"tests", root.parent/"H135/train"
    training, runs, rows = recorded(source, "H135")
    path = [r for r in runs if r["arm"] == "coupled"]
    require(len(path) == 2 and path[0]["after"] == path[1]["before"]
            and path[1]["after"] == study["parent"]["sha256"], "training branch")
    start = source.parent/path[0]["old"]
    require(journal.fingerprint(start) == path[0]["before"], "training start")
    initial, _, _ = history(start, path[0]["tick"])
    final, _, _ = history(root/"start.nvm", lab.build.START)
    require(not initial.w[PORT].any(), "preexisting Backspace weights")
    branch = [r for r in rows if r["arm"] == "coupled"]
    require([r["i"] for r in branch] == list(range(128)), "training coverage")
    events, templates = [], {}
    for i, row in enumerate(branch):
        copied = row["executed"] == ["backspace"]
        require([int(tick["copy"][PORT]) for tick in row["net"]["bins"]] == [int(copied)]+[0]*31,
                "Backspace feedback")
        if not copied:
            continue
        require(i >= 2 and branch[i-1]["sent"] == ["backspace"]
                and branch[i-2]["sent"] == branch[i-1]["executed"]
                and not (branch[i-1]["external"] or branch[i-2]["external"]), "training action")
        key, = branch[i-2]["sent"]
        active, pos, diff = change(source, branch[i-1], row)
        require(key not in templates and key in k.PORTS[:26], "letter before deletion")
        templates[key] = (pos, diff)
        events.append(dict(row=i, prior=key, count=len(active), active=active))
    require(len(events) == 2, "expected two exposures")
    sequence = [e["active"] for e in events]
    weights, reversed_weights = learn(sequence), learn(reversed(sequence))
    require(np.array_equal(final.w[PORT], weights) and set(np.flatnonzero(weights)) == set(sequence[-1])
            and set(np.flatnonzero(reversed_weights)) == set(sequence[0]), "final contact row")
    digest, tests, rows = recorded(folder, "H141")
    probes = []
    groups = {arm: [] for arm in lab.ARMS}
    for run, condition in zip(tests, lab.schedule(), strict=True):
        arm, _, trial, _, cue = condition
        batch = rows[trial*6:trial*6+6]
        trace_replay.validate(study, run, batch, condition)
        before, after = batch[1:3]
        require(not after["executed"], "unexpected motor copy")
        key = cue[0] if cue else None
        active, pos, diff = change(folder, before, after)
        record = dict(arm=arm, key=key, count=len(active), original=probe(weights, active),
                      reversed=probe(reversed_weights, active), sent=after["sent"])
        if key in templates:
            old, reference = templates[key]
            require(np.array_equal(diff, reference), "different signed pixels after translation")
            record.update(translation=[a-b for a,b in zip(pos, old, strict=True)],
                          changed=int(np.any(diff != 0, axis=2).sum()))
        local = after["net"]["local"]
        drive = record["original"]["drive"]
        require(drive == local["drive"][PORT] and (drive >= 8) == (PORT in local["fired"]), "local response")
        probes.append(record)
        if key:
            groups[arm].append(batch)
    clean = [i for i in range(26) if all(not r["sent"] for group in groups.values() for r in group[i])]
    require(len(rows) == 324 and len(clean) >= 2, "matched sample")
    timing = {}
    for arm, group in groups.items():
        subset = [group[i] for i in clean]
        for j in (3, 4, 5):
            for t in subset:
                r = t[j]
                base = subset[0][j]
                require(not r["executed"] and r["sensor"] == base["sensor"]
                        and r["net"]["visual_trace"] == base["net"]["visual_trace"]
                        and r["net"]["local"]["active"] == base["net"]["local"]["active"], "sensory control")
        timing[arm] = {field: ticks(subset, field) for field in ("core", "motor_arrivals", "motor")}
    return dict(source=journal.fingerprint(Path(__file__)), training=training, tests=digest,
                events=events, weights=np.bincount(weights, minlength=5).tolist(), probes=probes,
                clean=[k.PORTS[i] for i in clean], timing=timing)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    root, output = args.archive.resolve(), args.output.resolve()
    require(not output.exists() and not output.is_relative_to(root)
            and not output.is_relative_to(root.parent/"H135"), "private output")
    result = measure(root)
    journal.store(output, result)
    print(result["weights"], result["clean"])
    for row in result["probes"]:
        if "translation" in row or max(row[x]["drive"] for x in ("original", "reversed")) >= 8:
            print(row)
    for arm, data in result["timing"].items():
        for field, counts in data.items():
            print(arm, field, sorted({x["ms"] for x in counts}), counts[-1:])
