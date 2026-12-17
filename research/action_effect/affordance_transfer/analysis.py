"""Verify held-out transfers against the original physical hashes and observer table."""

import argparse
from csv import DictReader
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from baby0.vm import require
from neural_scaling import runner
from selectivity.tables import write

from ..affordance_lab import analysis as observer
from . import capture as run
from .capture import fixture, lab


def carriers(pulses):
    return frozenset(a for _, a in pulses)


def check_session(session, base, states):
    variant = session["variant"]
    images, tonic = {}, {}
    observations = observer.evidence(session, images, tonic)
    references = {state: states[state]["screen"] for state in states}
    mapping = {observer.code(s): image for s, image in images.items()}
    crosswalk = []
    for state, original in references.items():
        current = mapping.get(state)
        pulses = tonic.get(current, [])
        old = base["tonic"][original]
        left, right = carriers(old), carriers(pulses)
        crosswalk.append({
            "variant": variant, "state": state, "original": original, "screen": current,
            "original_pulses": len(old), "pulses": len(pulses),
            "original_addresses": len(left), "addresses": len(right),
            "intersection": len(left & right), "union": len(left | right),
            "same_carriers": int(left == right), "same_tonic": int(pulses == old),
        })

    trials, transitions = [], []
    for i, observation in enumerate(observations):
        original = base["records"][i]
        recorded = session["records"][i] if i < len(session["records"]) else None
        before = observation["from"]
        after = observation["target"]
        key = observation["key"]
        require(original["before"] == references[before] and original["after"] == references[after]
                and original["action"] == key and states[before][key] == after,
                "observer no longer matches the original measured table")
        paired = bool(recorded and observation["valid"] and
                      recorded["before"] == mapping[before] and recorded["after"] == mapping[after]
                      and original["event"] == recorded["event"] and
                      original["reports"] == recorded["reports"])
        trials.append({"variant": variant, **observation, "paired": int(paired)})
        if observation["phase"] == "test":
            transitions.append({
                "variant": variant, "index": observation["index"],
                "from": before, "action": key, "target": after,
                "original_before": original["before"], "original_after": original["after"],
                "before": recorded["before"] if recorded else None,
                "after": recorded["after"] if recorded else None,
                **{k: observation[k] for k in ("visible", "pixels", "pulse", "old")},
                "paired": int(paired),
            })

    unique = len(set(mapping.values()))
    exact = len({tuple(map(tuple, p)) for p in tonic.values()})
    paired = sum(r["paired"] for r in trials)
    visible = sum(r["visible"] for r in transitions)
    detected = sum(bool(r["pulse"]) and r["visible"] for r in transitions)
    false = sum(bool(r["pulse"]) and not r["visible"] for r in transitions)
    old = sum(bool(r["old"]) and r["visible"] for r in transitions)
    different = set(tonic).isdisjoint(base["tonic"])
    physical = (not session["failure"] and unique == 21 and different and paired == len(trials) == 748
                and len(transitions) == 84 and visible == 49)
    result = {
        "variant": variant, "paired": paired, "states": unique, "disjoint_original": different,
        "distinct_tonic": exact, "distinct_carriers": len({carriers(p) for p in tonic.values()}),
        "unchanged_carriers": sum(r["same_carriers"] for r in crosswalk),
        "unchanged_tonic": sum(r["same_tonic"] for r in crosswalk),
        "visible": visible, "detected": detected, "old_detected": old,
        "unchanged": 84 - visible, "false": false,
        "physical_passed": physical, "sensor_passed": physical and exact == 21 and detected == 49 and false == 0,
    }
    return result, crosswalk, transitions, trials


def analyze(data):
    require(data["sources"] == run.sources(), "acquisition dependencies differ")
    base = runner.load(fixture.ARCHIVE)
    require(all(data[k] == base[k] for k in ("iso", "qemu", "sensor", "phasic", "threshold")),
            "measurement chain differs")
    require(tuple(s["variant"] for s in data["sessions"]) == run.VARIANTS, "missing variant")
    require(data["renderer"] == {v: sha256(run.guest_source(v).encode()).hexdigest() for v in run.VARIANTS},
            "different GTK renderer source")
    with run.STATE_TABLE.open() as file:
        states = {row["state"]: row for row in DictReader(file)}
    require(len(states) == 21, "incomplete reference table")
    tables = {"summary.csv": [], "states.csv": [], "transitions.csv": [], "trials.csv.gz": []}
    for session in data["sessions"]:
        result, rows, pairs, trials = check_session(session, base["sessions"][1], states)
        tables["summary.csv"].append(result)
        tables["states.csv"].extend(rows)
        tables["transitions.csv"].extend(pairs)
        tables["trials.csv.gz"].extend(trials)
    return tables


def translation_errors(base, shifted, width=1280, height=800, margin=8, dx=run.DX, dy=run.DY,
                       locations=None):
    """Count all mismatches. Optionally collect the coordinates without excluding any."""
    require(len(base) == len(shifted) == 3 * width * height, "non-RGB frame")
    background = bytes((17, 34, 41))
    left, right = margin, width - margin
    errors = 0
    for y in range(height):
        offset = y * width * 3
        original = base[offset:offset + 3 * width]
        if y < margin or y >= height - margin:
            target = original
        else:
            body = background * (right - left)
            if y >= margin + dy:
                line = (y - dy) * width * 3
                body = background * dx + base[line + 3 * left:line + 3 * (right - dx)]
            target = original[:3 * left] + body + original[3 * right:]
        actual = shifted[offset:offset + 3 * width]
        if target != actual:
            differing = [i for i, (a, b) in enumerate(zip(target, actual, strict=True)) if a != b]
            errors += len(differing)
            if locations is not None:
                locations.extend((i // 3, y) for i in differing)
    return errors


def measure_shift(rows, private, reference):
    results = []
    for row in rows:
        if row["variant"] != "shift":
            continue
        base = lab.desktop.read_rgb(reference / "reference/frames", row["original"])
        shifted = lab.desktop.read_rgb(private / "shift/frames", row["screen"])
        locations = []
        different = translation_errors(base, shifted, locations=locations)
        x, y = zip(*locations) if locations else ([], [])
        results.append({"state": row["state"], "dx": run.DX, "dy": run.DY,
                        "bytes": len(base), "different": different,
                        "different_pixels": len(set(locations)), "min_x": min(x, default=None),
                        "max_x": max(x, default=None), "min_y": min(y, default=None),
                        "max_y": max(y, default=None)})
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("write", "verify", "replay"))
    parser.add_argument("--private", type=Path)
    parser.add_argument("--reference", type=Path)
    opt = parser.parse_args()
    saved = runner.load(run.ARCHIVE)
    tables = analyze(saved)
    if opt.command in ("write", "replay"):
        require(opt.private is not None and opt.reference is not None, "private RGB archives required")
        tables["shift.csv"] = measure_shift(tables["states.csv"], opt.private, opt.reference)
        print("Fixed shift mismatch count", sum(r["different"] for r in tables["shift.csv"]))
    if opt.command == "write":
        for name, rows in tables.items():
            write(run.OUT / name, rows)
    else:
        with TemporaryDirectory() as work:
            for name, rows in tables.items():
                target = Path(work) / name
                write(target, rows)
                require(target.read_bytes() == (run.OUT / name).read_bytes(), "changed " + name)
        if opt.command == "replay":
            # Use the original private replay implementation, rooted in each variant folder.
            for session in saved["sessions"]:
                observer.replay({"sessions": [{**session, "arm": session["variant"]}]}, opt.private)
    print(tables["summary.csv"])


if __name__ == "__main__":
    main()
