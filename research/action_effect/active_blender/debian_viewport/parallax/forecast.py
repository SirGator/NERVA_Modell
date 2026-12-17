"""Capture-blind input preparation and independent three-frame forecast scoring."""

import argparse
from collections import Counter
import json
from pathlib import Path
from random import Random
from subprocess import run

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from . import readout

HOLDOUT = Path(__file__).parent / "family_transfer" / "results" / "observations.json.gz"
HOLDOUT_SHA = "5adf721513df048d742cfe65025240b0a10c3a7bb7166a3ad5040caeab8f678e"
CONTROLS = ("intact", "frozen", "cut_receipt")
CUTS = ("prior", "anchor", "copy")
PORT = {"left": 0, "right": 1}
OTHER = {"left": "right", "right": "left"}
EARLY_US = 28_000


def spatial_rows(session):
    edges = {}
    for row in session["rows"]:
        if row["key"] in PORT:
            edges.setdefault((row["before_pose"], row["key"]), row)
    require(len(edges) == 10, "incomplete acquisition edges")
    return edges


def native_case(data, spec):
    return {entry: data["stimuli"][spec[entry]] for entry in "abc"} | {"motor": PORT[spec["key"]]}


def prepare(original, holdout):
    a_set, a_support = picture_sets(original["stimuli"].values())
    b_set, b_support = picture_sets(holdout["stimuli"].values())
    require(not (a_set & b_set or a_support & b_support or set(original["stimuli"]) & set(holdout["stimuli"])),
            "held-out captures overlap the original input")
    training = []
    for session in original["sessions"]:
        if session["condition"] != "translation":
            continue
        edges = spatial_rows(session)
        for before in edges.values():
            if before["before_pose"] == before["after_pose"]:
                continue
            for key in PORT:
                after = edges[before["after_pose"], key]
                require(original["stimuli"][before["after"]] == original["stimuli"][after["before"]],
                        "middle input changed while joining recorded edges")
                training.append(native_case(original, {"a": before["before"], "b": before["after"],
                                                       "c": after["after"], "key": key}))
    require(len(training) == 32, "different acquisition corpus")
    presentations = []
    for seed in range(62821, 62824):
        order = list(range(len(training)))
        Random(seed).shuffle(order)
        presentations.extend(training[i] for i in order)

    sessions = {s["scene"]: s for s in holdout["sessions"]}
    probes, labels = [], []
    triples = holdout["triples"]
    require(len(triples) == 8, "different held-out triple count")
    for triple in triples:
        scene, role, key = (triple[k] for k in ("scene", "kind", "key"))
        opposite = next(t for t in triples if (t["kind"], t["key"]) == (role, key) and t["scene"] != scene)
        fixed, variable = ("b", "a") if role == "inner" else ("a", "b")
        for name in ("stimuli", "coarse"):
            source = holdout[name]
            require(source[triple[fixed]] == source[opposite[fixed]] and
                    source[triple[variable]] != source[opposite[variable]] and
                    source[triple["c"]] != source[opposite["c"]], "confounded depth-swap triple")
        probe = native_case(holdout, triple)
        def append(kind, case, observer=triple):
            labels.append(observer | {"arm": kind})
            probes.append(case)

        append("primary", probe)
        append("no_c", probe | {"c": None})
        for cut in CUTS:
            append(cut, probe | {"cut": cut})
        if role == "inner":
            append("swapped_prior", probe | {"a": holdout["stimuli"][opposite["a"]]}, opposite)
        session = sessions[scene]
        previous = next(row for row in session["rows"] if row["step"] == triple["steps"][0])
        other = spatial_rows(session)[previous["after_pose"], OTHER[key]]
        require(holdout["stimuli"][other["before"]] == probe["b"], "counterfactual changed the prefix")
        reversal = triple | {"c": other["after"], "key": OTHER[key]}
        append("reversal", native_case(holdout, reversal), reversal)
    return presentations, probes, labels


def picture_sets(rasters):
    codes = {tuple(tuple(p) for p in pulses) for pulses in rasters}
    return codes, {frozenset(address for _, address in pulses) for pulses in codes}


def score(fields, data, row):
    before, after = (data["panels"][row[k]] for k in "bc")
    movement = {name: after[name]["x"] - before[name]["x"] for name in readout.PANELS}
    near = max(movement, key=lambda name: abs(movement[name]))
    direction = 1 if row["key"] == "left" else -1
    counts = readout.native_fields(fields, before, after, direction)
    signal = Counter(spike["direction"] for field in ("slow", "fast") for spike in fields[field])
    result = readout.order(counts, near)
    return {"counts": counts, "rank": result, "direction": signal[direction] > signal[-direction],
            "success": result == "correct" and signal[direction] > signal[-direction],
            "expected_side": near, "signed_spikes": [signal[direction], signal[-direction]]}


def invoke(binary, control, training, probes):
    payload = {"control": control, "training": training, "probes": probes}
    child = run([binary], input=json.dumps(payload), text=True, capture_output=True, timeout=600)
    require(child.returncode == 0, f"{control} Rust trial failed: {child.stderr}")
    return json.loads(child.stdout)


def persist(prefix):
    fields = {"slow": [], "fast": []}
    for cell in prefix:
        dx = cell["dx"]
        anchor = cell["x"] + dx
        if not (0 <= anchor + dx < 32):
            continue
        midpoint = 2 * anchor + dx
        field = "fast" if abs(dx) == 2 else "slow"
        for y in range(2, 20, 4):
            if abs(y - cell["y"]) > 2:
                continue
            for x in range(2, 32, 4):
                if abs(2 * x - midpoint) <= 4:
                    fields[field].append({"x": x, "y": y, "direction": 1 if dx > 0 else -1})
    return fields


def audit(holdout, records, labels):
    budgets = {tuple(record[k] for k in ("cells", "contacts", "regions")) for record in records.values()}
    require(len(budgets) == 1, "acquisition control changed cell or contact budgets")
    rows = []
    summaries = {}
    for name, result in records.items():
        require(len(result["probes"]) == len(labels), "missing blind probes")
        primary = {}
        counts = {arm: Counter() for arm in {row["arm"] for row in labels}}
        for row, native in zip(labels, result["probes"], strict=True):
            arm = row["arm"]
            key = row["scene"], row["kind"], row["key"]
            require(all(event["time_us"] <= EARLY_US for field in ("fast", "slow")
                        for event in native["early"][field]), "forecast arrived after the blind window")
            if arm == "primary":
                primary[key] = native
            if arm == "no_c":
                require(native["early"] == primary[key]["early"] and
                        native["forecast"] == primary[key]["forecast"], "early forecast depended on C")
            measured = score(native["early"], holdout, row)
            observed = score(native["late"], holdout, row)
            counts[arm]["trials"] += 1
            counts[arm]["early_correct"] += measured["success"]
            counts[arm]["early_direction"] += measured["direction"]
            counts[arm]["late_correct"] += observed["success"]
            counts[arm]["early_spikes"] += sum(measured["signed_spikes"])
            baseline = score(persist(native["prefix"]), holdout, row) if arm in ("primary", "reversal") else None
            if baseline is not None:
                counts[arm]["persistence_correct"] += baseline["success"]
                counts[arm]["persistence_direction"] += baseline["direction"]
            rows.append({**row, "control": name, "early": measured, "late": observed, "persistence": baseline})
        summaries[name] = counts
    scores = summaries["intact"]
    primary = [r for r in rows if r["control"] == "intact" and r["arm"] == "primary"]
    criterion = (scores["primary"]["early_correct"] >= 6 and
                 {r["scene"] for r in primary if r["early"]["success"]} == {"near_left", "near_right"} and
                 scores["reversal"]["early_direction"] >= 6 and
                 all(scores["primary"]["early_correct"] > summaries[c]["primary"]["early_correct"]
                     for c in CONTROLS if c != "intact"))
    return {"rows": rows, "groups": summaries, "gate": criterion}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--raw-output", type=Path)
    parser.add_argument("--verify-against", type=Path)
    args = parser.parse_args()
    require(fingerprint(readout.ARCHIVE) == readout.OBSERVATIONS and fingerprint(HOLDOUT) == HOLDOUT_SHA,
            "physical input changed")
    original, holdout = (runner.load(p) for p in (readout.ARCHIVE, HOLDOUT))
    training, probes, labels = prepare(original, holdout)
    if args.binary is None:
        print("prepared", len(training), "training episodes and", len(probes), "blind queries")
        return
    require(args.output is not None, "choose a private result path")
    binary = args.binary.resolve()
    signature = fingerprint(binary)
    records = {control: invoke(binary, control, training, probes) for control in CONTROLS}
    require(fingerprint(binary) == signature, "native executable changed during acquisition")
    report = audit(holdout, records, labels) | {"binary": signature, "original": readout.OBSERVATIONS,
                                              "holdout": HOLDOUT_SHA, "native_sha256": runner.digest(records)}
    if args.verify_against:
        require(runner.encode(report) == runner.encode(runner.load(args.verify_against)), "different blind replay")
    require(not args.output.exists() and (args.raw_output is None or not args.raw_output.exists()),
            "preserve previous measurement")
    if args.raw_output is not None:
        runner.save(args.raw_output, records)
    runner.save(args.output, report)
    print(report["groups"], flush=True)


if __name__ == "__main__":
    main()
