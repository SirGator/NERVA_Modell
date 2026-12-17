"""External observability, physical receipts, text shifts and planned denominators."""

import argparse
from collections import Counter
from itertools import groupby
from pathlib import Path
from tempfile import TemporaryDirectory

from baby0.vm import require
from neural_scaling import runner
from selectivity.tables import write

from ..intrinsic_native.study import reconstruct
from ..saturation_live import analysis as checks
from . import capture as run


def advance(text, action):
    """External check only. No calling path from selection or plasticity."""
    return text if action in ("wait", "idle") else (text + action)[-48:]


def physical(row, action, previous, text):
    if not row:
        return False
    differs = previous != row["after"]
    reports = [] if action in ("wait", "idle") else [[action], []]
    return (row["action"] == action and row["reports"] == reports
            and row["event"] == checks.hid(action) and row["before"] == previous
            and row["elapsed_us"] > 0 and differs == (row["pixels"] > 0)
            and differs == (advance(text, action) != text)
            and (differs or not (row["pulse"] or row["old"])))


def slots(seed):
    for letter, arm in run.schedule(seed):
        yield {"kind": "start", "letter": letter, "arm": arm, "scene": run.SCENE}
        yield {"kind": "idle"}
        if arm in run.MODES:
            yield {"kind": "graph"}
            if arm.startswith("trained"):
                for packet in run.training(seed):
                    yield {"kind": "experience", **packet}
        for slot in range(1, run.HORIZON + 1):
            for kind in ("proposal", "physical", "receipt"):
                yield {"kind": kind, "slot": slot}
        yield {"kind": "end"}
    yield {"kind": "complete"}


def proposal(choice, groups, index, mode):
    times, (action, _) = reconstruct(choice, groups)
    require(choice["op"] == "propose" and times == choice["quorum_us"] and
            choice["action"] == action and choice["opportunity"] == index, "bad motor readout")
    require(choice["spikes"] == sorted(choice["spikes"]) and
            all(0 <= t <= 64000 and 0 <= p < 16 for t, p in choice["spikes"]), "bad motor spike")
    if mode == "frozen":
        require(not choice["changes"], "weight update in frozen control")
    return action


def audit(session):
    seed = session["seed"]
    groups = run.live.groups(seed)
    failed = session["records"][-1]["kind"] == "failure"
    reason = session["records"][-1]["reason"] if failed else ""
    actual = session["records"][:-1] if failed else session["records"]
    expected = list(slots(seed))
    require(len(actual) <= len(expected) and (failed or len(actual) == len(expected)), "bad length")
    errors = controls = starts = pretraining = 0
    references, firsts, trials = {}, {}, []
    for i, stage in enumerate(expected):
        kind = stage["kind"]
        row = actual[i] if i < len(actual) else None
        if row:
            require(all(row[k] == v for k, v in stage.items()), "sequence changed")
        if kind == "start":
            letter, arm = stage["letter"], stage["arm"]
            mode = run.MODES.get(arm)
            external = None if mode else run.control(seed, letter, arm)
            text, previous, seen_key, pre = letter * 48, None, None, 0
            if row:
                previous = row["before"]
                starts += 1
                errors += int(row["keys"] != [checks.hid(letter)] * 48 or
                              references.setdefault(letter, previous) != previous)
        elif kind == "idle" and row:
            controls += 1
            errors += int(not physical(row, "idle", previous, text))
        elif kind == "graph" and row:
            init = row["initial"]
            require(row["groups"] == groups and init == {
                "cells": 26997, "contacts": 87952, "frame_us": 94000, "op": "init", "quorum": 6,
            }, "different native inventory")
        elif kind == "experience" and row:
            pretraining += 1
            pre += 1
            proposal(row["proposal"], groups, pre, mode)
            checks.check_receipt(row["feedback"], mode, pre,
                                 {"event": checks.hid(row["motor"]), "pulse": row["pulses"]})
        elif kind == "proposal":
            slot = stage["slot"]
            choice = None
            action = "missing"
            if row:
                require(row["before"] == previous, "not the preceding measured post-image")
                choice = row["native"]
                if mode:
                    action = proposal(choice, groups, pre + slot, mode)
                    if pre + slot == 1:
                        require(firsts.setdefault(letter, choice) == choice, "different initial spikes")
                else:
                    require(choice is None, "control unexpectedly used native motor output")
                    action = external[slot - 1]
                require(action == row["action"], "physical request differs from decision")
        elif kind == "physical":
            measurement = row
            valid = physical(row, action, previous, text)
            errors += int(row is not None and not valid)
        elif kind == "receipt":
            receipt = row["native"] if row else None
            if mode and receipt is not None:
                checks.check_receipt(receipt, mode, pre + slot, measurement)
            require(not row or bool(receipt) == bool(mode), "misrouted feedback")
            visible = bool(measurement and previous != measurement["after"])
            verdict = checks.verdict(action, visible, valid and bool(row))
            key = action if measurement and action in "ab" and verdict != "invalid" else None
            trials.append({
                "seed": seed, "letter": letter, "arm": arm, "slot": slot,
                "action": action if measurement else "missing", "outcome": verdict,
                "mixed": int(bool(measurement) and len(set(text)) > 1),
                "before": previous if measurement else None,
                "after": measurement["after"] if measurement else None,
                "transition": (seen_key + key) if seen_key and key else "",
                "pixels": measurement["pixels"] if measurement else 0,
                "pulse": len(measurement["pulse"]) if measurement else 0,
                "old": len(measurement["old"]) if measurement else 0,
                "observation": len(receipt["observations"]) if receipt else 0,
                "spikes": len(choice["spikes"]) if choice else 0,
                "changes": choice["changes"] if choice else 0,
            })
            if key:
                seen_key = key
            if measurement:
                text, previous = advance(text, action), measurement["after"]
    return trials, {"seed": seed, "complete": not failed, "failure": reason, "errors": errors,
                    "controls": controls, "starts": starts, "pretraining": pretraining}


def summarize_path(rows):
    tally = Counter(r["outcome"] for r in rows)
    keys = [r["action"] for r in rows if r["outcome"] in ("useful", "ineffective")]
    transitions = Counter(r["transition"] for r in rows if r["transition"])
    images = {r[k] for r in rows for k in ("before", "after") if r[k]}
    visible = [r for r in rows if r["outcome"] == "useful"]
    result = {k: rows[0][k] for k in ("seed", "letter", "arm")}
    return {
        **result, "n": len(rows),
        **{v: tally[v] for v in ("useful", "ineffective", "wait", "invalid")},
        "first": visible[0]["slot"] if visible else None, "first_action": rows[0]["action"],
        "mixed": sum(r["mixed"] for r in rows), "distinct_frames": len(images),
        "distinct_keys": len(set(keys)), "a": keys.count("a"), "b": keys.count("b"),
        "distinct_transitions": len(transitions),
        **{name: transitions[name] for name in ("aa", "ab", "ba", "bb")},
        "repeats": transitions["aa"] + transitions["bb"],
        "ineffective_repeats": sum(r["outcome"] == "ineffective" and
                                  r["transition"] in ("aa", "bb") for r in rows),
        "longest_run": max((len(list(group)) for _, group in groupby(keys)), default=0),
        "old_visible": sum(bool(r["old"]) for r in visible),
        "pulse_visible": sum(bool(r["pulse"]) for r in visible),
        "observed_visible": sum(bool(r["observation"]) for r in visible),
        "observed_static": sum(bool(r["observation"]) for r in rows if not r["pixels"]),
        "changes": sum(r["changes"] for r in rows), "spikes": sum(r["spikes"] for r in rows),
    }


def pool(episodes, by_letter):
    totals = []
    grouping = ("letter", "arm") if by_letter else ("arm",)
    for code in sorted({tuple(r[k] for k in grouping) for r in episodes}):
        rows = [r for r in episodes if tuple(r[k] for k in grouping) == code]
        totals.append({**dict(zip(grouping, code)), "paths": len(rows),
                       "first_effect": sum(r["first"] == 1 for r in rows),
                       **{k: sum(r[k] for r in rows) for k in rows[0] if k not in
                          ("seed", "arm", "letter", "first", "first_action")}})
    return totals


def gate(episodes, reports):
    def score(arm, **filters):
        selected = [r for r in episodes if r["arm"] == arm and
                    all(r[k] == v for k, v in filters.items())]
        return sum(r["useful"] for r in selected)
    complete = all(r["complete"] and r["errors"] == 0 for r in reports)
    ceiling = score("alternating") == len(run.SEEDS) * 2 * run.HORIZON
    contexts = {}
    for letter in "ab":
        learned, frozen, random = [score(m, letter=letter) for m in
                                    ("trained", "trained_frozen", "random_ab")]
        contexts[letter] = {"n": len(run.SEEDS) * run.HORIZON, "over_frozen": learned - frozen,
                            "over_random": learned - random,
                            "passed": learned >= frozen + 3 and learned >= random - 3}
    differences = [score("trained", seed=s) - score("trained_frozen", seed=s) for s in run.SEEDS]
    return {"technical": complete, "ceiling": ceiling, "contexts": contexts,
            "paired_improvements": differences,
            "passed": complete and ceiling and all(c["passed"] for c in contexts.values()) and
            sum(d > 0 for d in differences) >= 2}


def motor_comparison(session):
    """Exploratory paired diagnosis on existing traces. No new choices or gate changes."""
    proposals = {}
    for row in session["records"]:
        if row["kind"] == "start":
            letter, arm = row["letter"], row["arm"]
        if row["kind"] == "proposal" and row["native"]:
            proposals[letter, arm, row["slot"]] = row["native"]
    rows = []
    for letter in "ab":
        for arm in ("direct", "trained"):
            pairs = [(proposals.get((letter, arm, slot)),
                      proposals.get((letter, arm + "_frozen", slot)))
                     for slot in range(1, run.HORIZON + 1)]
            complete = [(x, y) for x, y in pairs if x and y]
            rows.append({
                "seed": session["seed"], "letter": letter, "arm": arm, "paired": len(complete),
                **{"same_" + field: sum(x[field] == y[field] for x, y in complete)
                   for field in ("action", "spikes", "quorum_us", "features")},
                "brakes": sum(sum(x["brakes"].values()) for x, _ in complete),
                "frozen_brakes": sum(sum(y["brakes"].values()) for _, y in complete),
            })
    return rows


def summarize(data):
    require(data["sources"] == run.sources(), "acquisition source drift")
    original = runner.load(run.live.ARCHIVE)
    require(all(data[k] == original[k] for k in ("host", "sensor", "phasic", "threshold", "iso")),
            "different native or sensor input")
    require(data["scene"] == run.SCENE and data["horizon"] == run.HORIZON, "different study")
    require(tuple(s["seed"] for s in data["sessions"]) == run.SEEDS, "different starts")
    rows, reports = [], []
    for session in data["sessions"]:
        trials, report = audit(session)
        rows.extend(trials)
        reports.append(report)
    paths = [summarize_path(list(g)) for _, g in groupby(rows, lambda r: (r["seed"], r["letter"], r["arm"]))]
    require(len(paths) == 36 and all(r["n"] == 64 for r in paths), "incomplete design")
    return {"trials.csv.gz": rows, "sessions.csv": reports, "paths.csv": paths,
            "motor.csv": [r for s in data["sessions"] for r in motor_comparison(s)],
            "contexts.csv": pool(paths, True), "total.csv": pool(paths, False)}, gate(paths, reports)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("write", "verify"))
    args = parser.parse_args()
    saved = runner.load(run.ARCHIVE)
    tables, decision = summarize(saved)
    if args.command == "write":
        for name, rows in tables.items():
            write(run.RESULTS / name, rows)
        runner.save(run.RESULTS / "gate.json", decision)
    else:
        with TemporaryDirectory() as work:
            for name, rows in tables.items():
                target = Path(work) / name
                write(target, rows)
                require(target.read_bytes() == (run.RESULTS / name).read_bytes(), "changed " + name)
            require(decision == runner.load(run.RESULTS / "gate.json"), "changed criteria")
    print(decision)


if __name__ == "__main__":
    main()
