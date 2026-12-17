"""Audit matched graph histories and score prospective early motor access."""

import argparse
from collections import Counter
from itertools import product
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

from baby0.vm import require
from neural_scaling import runner
from selectivity.tables import write

from .. import analysis as reference, fixture
from . import study


ACTIVE = ("direct", "gated")
UPSTREAM = ("forecast", "prepared_us", "ready_us", "matches", "trace_copy", "trace_latches", "opponent_us")


def check_record(seed, pair, arm, record, data):
    require((record["seed"], record["center"], record["arm"], record["binding"]) ==
            (seed, pair.center, arm, study.base.binding(seed)), "study pairing mismatch")
    inputs = dict(study.requests(seed, pair, arm, data))
    outputs = record["outputs"]
    require(record["inputs"] == {tag: runner.digest(req) for tag, req in inputs.items()}
            and set(outputs) == set(inputs), "different episode sequence or incomplete replies")
    require(outputs["repeat_anchor"] == outputs["intact-0"], "fork changed later probe")
    for tag, payload in inputs.items():
        reply = outputs[tag]
        require(reply["op"] == payload["op"], "wrong receipt")
        if reply["op"] == "init":
            require(reply["ports"] == 4 and reply["frame_us"] == 64_000 and reply["read_us"] == 43_000
                    and reply["cells"] == 11165 and reply["contacts"] == 1208092, "incompatible graph")
        elif reply["op"] == "experience":
            reference.verify_receipt(payload, reply, int(tag.split("-")[1]), arm == "frozen")
        else:
            reference.verify_probe(payload, reply, 1 if tag == "before" else 33)
            for pulses, ready in zip(reply["forecast"], reply["ready_us"], strict=True):
                require(ready == (min(t for t, _ in pulses) + 100 if pulses else None),
                        "readiness must follow the first forecast")
    if arm in ACTIVE:
        for d in (0, 1):
            intact, cut = (outputs[f"{ctrl}-{d}"] for ctrl in ("intact", "cut"))
            require(all(intact[k] == cut[k] for k in UPSTREAM), "lesion changed upstream activity")


def compare_upstream(runs):
    direct, gated = (runs[a]["outputs"] for a in ACTIVE)
    for name in direct:
        if direct[name]["op"] == "probe":
            require(all(direct[name][k] == gated[name][k] for k in UPSTREAM),
                    "early input changed upstream events")
        else:
            require(direct[name] == gated[name], "different experience receipt or anatomy")
    require(gated["before"] == runs["frozen"]["outputs"]["before"], "different initial probes")


def timing(seed, pair, arm, record, data):
    rows = []
    for probe in ("before", "after_wait", "intact-0", "intact-1"):
        reply = record["outputs"][probe]
        observed = Counter()
        for ready, prep, at in zip(reply["ready_us"], reply["prepared_us"], reply["quorum_us"], strict=True):
            early = at is not None and at == prep + 4_000
            late = at is not None and at == prep + 20_000
            observed.update(ports=1, ready=int(ready is not None), early=int(early), late=int(late),
                            unsupported_early=int(early and ready is None),
                            unsupported_late=int(late and ready is None), other=int(not early and not late))
        winner = reference.action(reply)
        rows.append({"seed": seed, "q": data[2][pair.center], "panel": pair.panel, "mode": arm,
                     "probe": probe, **observed, "wait": int(winner == "wait"),
                     "unsupported_winner": int(winner != "wait" and reply["ready_us"][winner] is None)})
    return rows


def summary(seed, records, data):
    by_key = {(r["center"], r["arm"]): r for r in records}
    expected = {(pair.center, arm) for pair in study.base.centers(data) for arm in study.ARMS}
    require(len(by_key) == len(records) and set(by_key) == expected, "incomplete starting cohort")
    observed, trials = [], []
    for pair in study.base.centers(data):
        runs = {arm: by_key[pair.center, arm] for arm in study.ARMS}
        for arm, record in runs.items():
            check_record(seed, pair, arm, record, data)
            observed += timing(seed, pair, arm, record, data)
        compare_upstream(runs)
        for mode in ACTIVE:
            inputs = {"learned": runs[mode], "frozen": runs["frozen"]}
            for trial in reference.evidence_rows(seed, pair, inputs, data):
                # Both contrasts use the same frozen recording. Store it just once.
                if trial["arm"] != "frozen" or mode == "gated":
                    trials.append({"mode": mode if trial["arm"] != "frozen" else "frozen", **trial})
    return observed, trials


def gates(rows):
    index = {(r["seed"], r["mode"], r["arm"], r["panel"]): r for r in rows}
    require(len(index) == len(rows), "duplicated gate counts")
    deltas = []
    for seed in study.SEEDS:
        own = index[seed, "gated", "intact", "twin"]
        baseline = index[seed, "direct", "intact", "twin"]
        advantage = own["witness"] - baseline["witness"]
        controls = {arm: index[seed, "frozen" if arm == "frozen" else "gated", arm, "twin"]["success"]
                    for arm in reference.COMPARISONS}
        win = own["success"] > max(controls.values())
        deltas.append({"seed": seed, "witness": own["witness"], "direct": baseline["witness"],
                       "gain": advantage, **controls,
                       "vote_pass": int(advantage >= 4 and own["witness"] > max(controls.values())),
                       "original_win": int(win), "repeat": index[seed, "gated", "intact", "repeat"]["witness"]})
    passed = sum(d["vote_pass"] for d in deltas)
    paired = sum(d["original_win"] for d in deltas)
    central = {field: median(row[field] for row in deltas) for field in ("gain", "witness", "repeat")}
    return deltas, {"passed": passed >= 5, "positive_starts": passed, "starts": len(deltas),
                    "medians": central, "original_wins": paired,
                    "original_passed": (paired >= 5 and central["witness"] >= 4 and central["repeat"] >= 2)}


def aggregate_results():
    data = fixture.fixtures()
    sources = study.sources()
    decisions, times = [], []
    for seed in study.SEEDS:
        bundle = runner.load(study.archive(seed))
        require(bundle["sources"] == sources and bundle["host"] == study.BINARY, "input drift")
        observed, trials = summary(seed, bundle["records"], data)
        decisions.extend(trials)
        times.extend(observed)
    pairs, starts = [], []
    for mode in ACTIVE:
        raw = [r for r in decisions if r["mode"] in (mode, "frozen")]
        paired = reference.pair_totals(raw)
        for group, records in ((pairs, paired), (starts, reference.by_start(paired, study.SEEDS))):
            for row in records:
                if mode == "gated" or row["arm"] != "frozen":
                    group.append({"mode": "frozen" if row["arm"] == "frozen" else mode, **row})
    deltas, decision = gates(starts)
    totals = []
    for mode in study.ARMS:
        per_arm = [{key: value for key, value in row.items() if key != "mode"}
                   for row in starts if row["mode"] == mode]
        totals.extend({"mode": mode, **row} for row in reference.aggregate(per_arm))
    return {"responses.csv.gz": decisions, "timing.csv": times, "pairs.csv": pairs, "seeds.csv": starts,
            "deltas.csv": deltas, "summary.csv": totals}, decision


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("write", "verify"))
    args = parser.parse_args()
    tables, result = aggregate_results()
    with TemporaryDirectory() as work:
        for name, rows in tables.items():
            path = study.OUT / name
            if args.command == "write":
                write(path, rows)
            else:
                rebuilt = Path(work) / name
                write(rebuilt, rows)
                require(path.read_bytes() == rebuilt.read_bytes(), "changed table: " + name)
    gate_file = study.OUT / "gates.json"
    if args.command == "write":
        runner.save(gate_file, result)
    else:
        require(runner.load(gate_file) == result, "gate comparison changed")
    print(result)


if __name__ == "__main__":
    main()
