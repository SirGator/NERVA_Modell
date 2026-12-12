"""D01, first decision only. All signed differences are location minus contents.

Run on the completed D01 folder or its journal.jsonl. --archive points to E7
(07) for read-only inspection. --calibration adds a reconstruction from the
E2a (02) and E7 spike histories. No images or decisions go back to a model.
"""
import argparse
import json
import math
from pathlib import Path
import subprocess

from echo import command_audit as e7
from echo.audit import require
from . import file_choice as choice, journal


# Direct sensory arrivals at +10 us decay until the +20 us E7 readout.
DECAY = math.exp(-10 / 300)


def graphs(meta, archive, calibration=None):
    binary, states = choice.verify(archive, meta["iso"])
    hashes = {str(p.relative_to(archive)): journal.fingerprint(p) for p in states.values()}
    require(meta["states"] == hashes and meta["binary"] == journal.fingerprint(binary),
            "D01 and E7 states differ")
    result = {}
    for (layout, condition), path in states.items():
        state = json.loads(subprocess.check_output([binary, "--inspect", path], stdin=subprocess.DEVNULL))
        edges = state["edges"]
        plastic = {(s, p): w for s, p, w, learn, _ in edges if learn}
        require(len(edges) == len(plastic)+e7.FIXED
                and all(delay == 10 and 0 <= w <= 1 and (s >= e7.COPY or learn)
                        and (not learn or (s < e7.MOTOR and 0 <= p < e7.PORTS))
                        for s, p, w, learn, delay in edges), "unexpected E7 projection")
        result[layout, condition] = (state["next"], plastic)

    if calibration is not None:
        for layout, name in choice.SOURCES.items():
            saved, rows = e7.archive(archive/name, meta["binary"])
            parent = calibration/f"{saved['parent_seed']}-{layout}"
            old, prior = e7.archive(parent, json.loads((parent/"meta.json").read_text())["binary"])
            require(old["hashes"]["journal.jsonl"] == saved["parent_journal"]
                    and saved["layout"] == old["layout"] == layout, "wrong calibration")
            nets = [r["net"] for r in prior[:e7.CALIBRATION]]
            for condition in ("initial", "learned"):
                require(result[layout, condition] == (nets[-1]["end"]+1, e7.reconstruct(nets)),
                        "E7 spikes disagree with checkpoint")
                if condition == "initial":
                    nets.extend(r["net"] for r in rows[:e7.PRACTICE])
    return result


def first(row):
    """Validate actual firing at handover, including a possible silent decision."""
    net = row["net"]
    active = net["active"]
    require(row["slot"] == 0 and row["copy"] is None and all(net[k] == 0 for k in e7.FROZEN)
            and net["context_edges"] == 0, "not a frozen, copy-free E7 start")
    require(len(active) <= 80 and active == sorted(set(active))
            and all(type(i) is int and 0 <= i < e7.COPY for i in active)
            and sorted(net["spikes"]) == [[net["start"], i] for i in active], "unexpected first spikes")
    port = e7.select(net["drive"])
    e7.check_port(net["choice"], port, "invalid peak")
    e7.check_port(row["port"], port, "invalid output")
    require(row["sent"] == (None if port is None else e7.keyboard(row["layout"])[port]),
            "incorrect key mapping")
    return set(active)


def compare(contents, location, graph=None):
    """Attribute measured changes to excitatory sensory paths at the first readout."""
    a, b = first(contents), first(location)
    switched = a ^ b
    left, right = contents["net"], location["net"]
    require(left["start"] == right["start"] and
            all(contents[k] == location[k] for k in ("layout", "condition")), "unmatched pair")
    ports = {}
    connected = set()
    if graph is not None:
        start, weights = graph
        require(start == left["start"], "wrong model time")
    for p, key in enumerate(e7.keyboard(contents["layout"])):
        x, y = left["drive"][p], right["drive"][p]
        item = dict(port=p, contents=x, location=y, delta=y-x)
        if graph is not None:
            paths = {i: weights[i, p] for i in sorted(a | b) if weights.get((i, p), 0) > 0}
            connected.update(paths)
            counts, estimates = [], []
            for fired, observed in ((a, x), (b, y)):
                inputs = [w for i, w in paths.items() if i in fired]
                counts.append(len(inputs))
                estimates.append(math.fsum(inputs)*DECAY)
                # The simulator integrates in binary32. Never round a measured delta to zero.
                require(math.isclose(estimates[-1], observed, rel_tol=5e-6, abs_tol=1e-7),
                        f"unexplained {key} drive")
            changes = {i: w*DECAY*(1 if i in b else -1) for i, w in paths.items() if i in switched}
            item.update(active_paths=counts, contributions=changes, estimated_delta=math.fsum(changes.values()),
                        max_error=max(abs(estimates[0]-x), abs(estimates[1]-y)))
        ports[key] = item
    changed = [key for key, item in ports.items() if item["delta"] != 0]
    return dict(layout=contents["layout"], condition=contents["condition"],
                trials=[contents["trial"], location["trial"]], same_blank=contents["before"] == location["before"],
                choices=[contents["sent"], location["sent"]], common=len(a & b),
                only_contents=sorted(a-b), only_location=sorted(b-a), sensor_delta=len(switched),
                without_path=sorted(switched-connected) if graph is not None else None,
                changed_keys=changed, same_drive=not changed, motors=ports)


def audit(folder, archive=None, calibration=None):
    if folder.name == "journal.jsonl":
        folder = folder.parent
    meta = json.loads((folder/"meta.json").read_text())
    digest = journal.fingerprint(folder/"journal.jsonl")
    require(meta.get("completed") and meta["hashes"]["journal.jsonl"] == digest
            and meta["protocol"] == "D01" and meta["frozen"] and not meta["teacher"]
            and meta["preopened"] and meta["span"] == choice.WINDOW, "incomplete or changed D01")
    rows, plan = list(journal.entries(folder)), choice.schedule()
    require(len(rows) == choice.SLOTS*len(plan), "incomplete D01 schedule")
    starts = {}
    for i, row in enumerate(rows):
        trial, slot = divmod(i, choice.SLOTS)
        require((row["trial"], row["slot"], row["phase"]) == (trial, slot, "test")
                and (row["layout"], row["condition"], row["task"]) == plan[trial], "plan mismatch")
        if slot == 0:
            starts[plan[trial]] = row
    if archive is None and calibration is not None:
        archive = calibration.parent/"07"
    states = graphs(meta, archive, calibration) if archive is not None else {}
    pairs = []
    for layout in choice.SOURCES:
        for condition in ("initial", "learned"):
            for template in choice.TEMPLATES:
                a, b = [starts[layout, condition, template.format(word)] for word in choice.NOUNS]
                pairs.append(dict(template=template, **compare(a, b, states.get((layout, condition)))))
    summary = dict(pairs=len(pairs), different_blanks=sum(not p["same_blank"] for p in pairs),
                   changed_sensors=sum(p["sensor_delta"] > 0 for p in pairs),
                   changed_sensors_same_drive=sum(p["sensor_delta"] > 0 and p["same_drive"] for p in pairs),
                   changed_drive=sum(not p["same_drive"] for p in pairs),
                   changed_choices=sum(p["choices"][0] != p["choices"][1] for p in pairs))
    if states:
        summary["max_error"] = max(m["max_error"] for p in pairs for m in p["motors"].values())
    return dict(journal=digest, states=meta["states"], inspected=bool(states), reconstructed=calibration is not None,
                order=choice.NOUNS, delta="location - contents", slot=0, summary=summary, pairs=pairs)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--archive", type=Path, help="E7 directory (07)")
    parser.add_argument("--calibration", type=Path, help="E2a directory (02), assumes adjacent 07 unless supplied")
    print(json.dumps(audit(**vars(parser.parse_args())), indent=2, allow_nan=False))
