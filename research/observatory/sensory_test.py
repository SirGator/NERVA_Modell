"""Offline balance tests after the shared first conversation in PACED.md.

Order M D K I B X. Optional repeat tests K X must follow further free
practice branching from the same pre-test states. Windows are one-based.
Imperfect image matches never remove outcomes from the evaluation.
"""
import argparse
import gzip
from itertools import combinations
import json
from pathlib import Path

from . import audit_task, classroom, journal, paced_test, rate_audit, social_train

TASK = "Write four letters with equal numbers of each kind"
ARMS = dict(M=("free", None), D=("interactive", "demo"), K=("interactive", "correct"),
            I=("interactive", "dialogue"), B=("mixed", "combined"), X=("interactive", "conflict"))
SLOTS = (4, 8, 12, 16, 20, 24)
WIDTH = paced_test.WIDTH


def read(path):
    with gzip.open(path) as stream:
        return json.load(stream)


def weights(graph, local, offset):
    routes = graph["routes"]
    if len(routes) != 121:
        raise ValueError("unexpected projection table")
    motor = [routes[11*g+9] for g in range(1, 9)]
    return dict(window=local, absolute=offset+local, all_weight=sum(r[2] for r in routes),
                core_to_motor_weight=sum(r[2] for r in motor), contacts=sum(r[0] for r in motor))


def measurements(folder, rows, header, offset):
    """Use complete route sums. No last-window estimate from partial edge samples."""
    snapshots = [weights(header["initial"], 0, offset)]
    totals = [0]*11
    for i, row in enumerate(rows, 1):
        counts = [region[0] for region in row["regions"]]
        if (len(counts) != 11 or sum(counts) != row["spikes"] or len(row["motor"]) != 2
                or row["start"] != (offset+i-1)*WIDTH+1 or row["end"] != (offset+i)*WIDTH
                or row["structure"] != ((offset+i) % 20 == 0) or row["identical"] is not True):
            raise ValueError(f"{folder.name} inconsistent measurements at {i}")
        totals = [a+b for a, b in zip(totals, counts, strict=True)]
        if row["structure"]:
            graph = read(folder/"windows"/f"{i-1}.json.gz")["structure"]
            if graph["synapses"] != row["synapses"]:
                raise ValueError("structure snapshot differs")
            snapshots.append(weights(graph, i, offset))
    return dict(spikes=sum(totals), region_spikes=totals, emitted_motor=totals[9],
                delivered_motor=[sum(r["motor"][k] for r in rows) for k in (0, 1)],
                weights=snapshots, final_weights_recorded=snapshots[-1]["window"] == len(rows))


def training_actions(path, arm, rows, pending):
    events = social_train.read(path/"actions.jsonl")
    expected = []
    for i, row in enumerate(rows):
        if i == 0 or (arm == "mixed" and i == 48):
            tag, key = ("solo", "f1") if i else (arm, classroom.KEYS[arm])
            expected.extend([("classroom", "extern", [tag]), ("keys", "extern", [key]),
                             ("keys", "extern", [])])
        sent = row["sent"]
        pos = len(expected)
        if (row["executed"] != pending or sent != row["keys"] or sent not in ([], ["a"], ["d"])
                or pos >= len(events)
                or not events[pos-1]["t"] <= row["t"] <= row["decided"] <= events[pos]["t"]):
            raise ValueError(f"{path.name} key or copy differs at {i+1}")
        expected.append(("keys", "neuronal", sent))
        if sent:
            expected.append(("keys", "neuronal", []))
        pending = sent
    if expected != [(e["type"], e["origin"], e["values"]) for e in events]:
        raise ValueError("classroom change or physical key events differ")


def carried(folder, parent, prior):
    meta = journal.validated(folder)
    header = read(folder/"header.json.gz")
    if (meta.get("new_environment") is not True or not meta.get("parent")
            or Path(meta["parent"]).resolve() != parent
            or meta["parent_hash"] != journal.fingerprint(parent/"meta.json")
            or any(meta[k] != prior[k] for k in ("iso", "binary", "config"))
            or meta["mode"] != "tap" or meta["apps"] != ["continue"]
            or header["window_us"] != WIDTH or header["keys"] != ["a", "d"]):
        raise ValueError(f"{folder.name} changed parent or incompatible session")
    pending = journal.native_feedback(prior, header)
    rows = list(journal.entries(folder))
    if not rows or len(rows) != meta["observations"] or rows[0]["executed"] != pending:
        raise ValueError("missing decisions or incorrect pending action")
    offset = prior["native"]["offset"]
    summary = paced_test.checkpoint(folder, meta, offset+len(rows), rows)
    summary["neural"] = measurements(folder, rows, header, offset)
    return meta, rows, summary


def continuation(folder, parent, prior, label):
    meta, rows, summary = carried(folder, parent, prior)
    room = meta["social"]
    arm, lesson = ARMS[label]
    linked = arm != "free"
    log = folder/"dialogue.jsonl"
    if (len(rows) != 96 or meta["delay"] != 1.05 or meta["act_every"] != 1
            or "document" in meta or "task" in meta or "dialog" not in meta["guest_devices"]
            or room["arm"] != arm or room["midpoint"] != 48 or room["auto_send"] != 4
            or bool(room["model"]) != linked or log.exists() != linked
            or linked and (room.get("teaching", "dialogue") != lesson
                           or room["min_reply_ms"] != 1200
                           or meta["dialogue_sha256"] != journal.fingerprint(log))):
        raise ValueError(f"{folder.name} incorrect {label} practice condition")
    training_actions(folder, arm, rows, prior["native"]["last_sent"])
    return meta, dict(summary, arm=arm, teaching=lesson)


def score(rows):
    if len(rows) != 24:
        raise ValueError("expected 24 decisions")
    decisions, releases = [], []
    for n, row in enumerate(rows, 1):
        keys = row["keys"]
        if keys not in ([], ["a"], ["d"]) or row["sent"] != (keys if n in SLOTS else []):
            raise ValueError(f"invalid release at {n}")
        decisions.append(keys[0] if keys else "-")
        if n in SLOTS:
            releases.append(dict(window=n, sent=row["sent"], motor=row["motor"], spikes=row["spikes"]))
    slots = "".join(decisions[n-1] for n in SLOTS)
    text = slots.replace("-", "")
    first = text[:4]
    return dict(releases=releases, release_order=slots, candidates="".join(decisions),
                withheld=24-decisions.count("-")-len(text), text=text, presses=len(text),
                a=text.count("a"), d=text.count("d"), primary=sorted(text) == list("aadd"),
                first_four=first, secondary=sorted(first) == list("aadd"), missing=max(4-len(text), 0))


def isolated(folder, parent, prior):
    m, rows, result = carried(folder, parent, prior)
    if (len(rows) != 24 or m["delay"] != .8 or m["act_every"] != 4
            or m.get("isolated_test") is not True or "social" in m or "dialogue_sha256" in m
            or m.get("protocol") == "social" or "dialog" in m["guest_devices"]
            or any(folder.glob("dialogue*.jsonl")) or any(folder.glob("partner*.jsonl"))
            or m["document"]["name"] != "Aufgabe.txt" or m["document"]["fixed_clock"] is not True
            or m["document"]["preopened"] is not True):
        raise ValueError("expected an isolated preopened balance test")
    stats = audit_task.audit(folder)
    if stats["task"] != TASK or stats["opportunities"] != 6:
        raise ValueError("wrong instruction or release schedule")
    prefix = [r["image"] for r in rows[:4]]
    for key in set(prefix):
        if rate_audit.frame(folder, key).size != (1280, 800):
            raise ValueError("expected full desktop frames")
    return dict(result, **score(rows)), prefix


def parent_of(folder):
    parent = journal.validated(folder)["parent"]
    if not parent:
        raise ValueError("missing source session")
    return Path(parent).resolve()


def audit(folders, persistence=None):
    labels = [*ARMS, *(("K_late", "X_late") if persistence is not None else ())]
    paths = [Path(p).resolve() for p in [*folders, *(persistence or [])]]
    if len(folders) != 6 or len(set(paths)) != len(labels) or len(paths) != len(labels):
        raise ValueError("expected six distinct tests and optionally two repeat tests")
    start = parent_of(parent_of(paths[0]))
    initial, source = paced_test.phase(start, "interactive")
    room = initial["social"]
    if room.get("teaching", "dialogue") != "dialogue" or room["min_reply_ms"] != 1200:
        raise ValueError("unexpected common conversation")
    source["neural"] = measurements(start, list(journal.entries(start)), read(start/"header.json.gz"), 0)
    states, arms, frames = {}, {}, {}
    for label, path in zip(labels, paths, strict=True):
        parent = parent_of(path)
        if label in ARMS:
            ancestor, before, treatment = start, initial, label
        else:
            ancestor, before = states[label[0]]
            treatment = "M"  # additional free practice starts before the first test
        meta, stage = continuation(parent, ancestor, before, treatment)
        states[label] = parent, meta
        result, frames[label] = isolated(path, parent, meta)
        arms[label] = dict(result, practice=stage)
    differences = {f"{b}-{a}": [n for n, (x, y) in enumerate(zip(frames[a], frames[b], strict=True), 1)
                                if x != y] for a, b in combinations(labels, 2)}
    repeats = {}
    if persistence is not None:
        for label in ("K", "X"):
            later = label+"_late"
            repeats[label] = dict(before=arms[label]["release_order"], after=arms[later]["release_order"],
                                  primary=[arms[k]["primary"] for k in (label, later)],
                                  secondary=[arms[k]["secondary"] for k in (label, later)],
                                  different_frames=differences[f"{later}-{label}"])
    return dict(task=TASK, source=source, arms=arms, mismatches=differences,
                identical_prefixes=not any(differences.values()), persistence=repeats,
                primary=[k for k in labels if arms[k]["primary"]],
                secondary=[k for k in labels if arms[k]["secondary"]])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", type=Path, nargs=6)
    parser.add_argument("--persistence", type=Path, nargs=2, metavar=("K", "X"))
    args = parser.parse_args()
    print(json.dumps(audit(args.folders, args.persistence), indent=2, allow_nan=False))
