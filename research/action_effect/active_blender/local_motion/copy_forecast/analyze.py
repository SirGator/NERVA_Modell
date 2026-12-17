"""Audit motor pre-arrivals, observation contact deliveries and predictions independently."""

import argparse
from itertools import product
from math import exp
from pathlib import Path
from struct import pack, unpack
from tempfile import TemporaryDirectory

from baby0.vm import require
from neural_scaling import runner
from selectivity.tables import write

from . import corpus, study

START = unpack("<I", pack("<f", .02))[0]
PANELS = ("translation", "rotation", "wait", "guest", "blocked")


def weight(bits):
    return unpack("<f", pack("<I", bits))[0]


def fwd(t):
    if not t:
        return 0
    return 2 * t[0][1] - 1 if len(t) == 1 else None


def check_trace(trace, pair, before, linked=True):
    """The early sum uses weights at emission, not the updates caused by arrival."""
    motor = pair["motor"]
    expected = [] if motor is None else [[4000, 8 * motor + k] for k in range(8)]
    require(trace["copies"] == expected, "wrong efference population")
    expected = []
    if motor is not None:
        for i in range(2):
            contacts = 16 * i + 8 * motor
            voltage = sum(map(weight, before[contacts:contacts + 8]))
            require(abs(voltage - 1) > 1e-5, "unresolved numerical threshold")
            if voltage >= 1:
                expected.append([4100, i])
    require(trace["early"] == expected, "early prediction not supported by the active copy")
    require(len(trace["sensed"]) <= 1 and all(t == 12700 and a in (0, 1) for t, a in trace["sensed"]),
            "invalid sensory direction")
    expected = [[12800, a] for _, a in trace["sensed"]] if linked else []
    require(trace["delivered"] == trace["late"] == expected, "non-sensory late confirmation")
    return fwd(trace["early"]), fwd(trace["sensed"])


def check_update(trace, pair, bits, previous, learning):
    """Recover the sign and damped magnitude without the native learning implementation."""
    motor = pair["motor"]
    expected = {}
    if learning and motor in previous:
        for sign in range(2):
            confirmed = sign in previous[motor]
            for member in range(8):
                edge = 16 * sign + 8 * motor + member
                current = weight(bits[edge])
                if confirmed:
                    expected[edge] = 1 - (1 - current) * exp(-.030 / (1 - current))
                elif current:
                    expected[edge] = current * exp(-.022 / current)
    for t, edge, old, new in trace["changes"]:
        require(t == 4100 and edge in expected and old == bits[edge] and old != new,
                "unexpected local change")
        corrected = expected.pop(edge)
        require(0 <= weight(new) <= 1 and abs(weight(new) - corrected) < 1e-7,
                "weight update disagrees with last sensor confirmation")
        bits[edge] = new
    require(not expected, "missing local changes")
    if motor is not None:
        previous[motor] = {a for _, a in trace["delivered"]}


def measure(record):
    seed, arm, r = (record[k] for k in ("seed", "arm", "trace"))
    job = study.request(seed, arm)
    warm, probes = study.cohort(seed)
    require(record["input"] == runner.digest(job) and (r["cells"], r["contacts"]) == (73941, 132514),
            "different input or graph budget")
    bits, previous = [START] * 32, {}
    for pair, trace in zip(job["training"][:2], r["before"], strict=True):
        check_trace(trace, pair, bits)
        require(not trace["changes"] and not trace["early"], "pre-existing action mapping")
    history = []
    for row, pair, trace in zip(warm, job["training"], r["training"], strict=True):
        prediction, observed = check_trace(trace, pair, bits, job["linked"])
        check_update(trace, pair, bits, previous, job["learning"])
        history.append({"seed": seed, "arm": arm, "step": row["step"], "actual_motor": row["motor"],
                        "copy_group": pair["motor"], "predicted": prediction, "observed": observed,
                        "updates": len(trace["changes"]),
                        **{f"sum_{sign}_{motor}": sum(weight(b) for b in bits[k:k + 8])
                           for k, sign, motor in ((0, "neg", 0), (8, "neg", 1), (16, "pos", 0), (24, "pos", 1))}})
    require(r["weights"] == bits, "terminal weights diverged from raw trace")
    rows = []
    for n, (row, pair, trace) in enumerate(zip(probes, job["probes"], r["probes"], strict=True)):
        prediction, observed = check_trace(trace, pair, bits)
        require(not trace["changes"], "probe leaked learning")
        truth = row["truth"]
        require(truth == row["before_pose"] - row["after_pose"] and
                pair["motor"] == (None if row["key"] == "wait" else corpus.KEYS.index(row["key"])),
                "inconsistent motor or motion label")
        rows.append({"seed": seed, "arm": arm, "case": n, "panel": row["panel"], "key": row["key"],
                     "scene": row["scene"], "source": row.get("arm"), "step": row.get("step"),
                     "truth": truth, "prediction": prediction, "observed": observed,
                     "early_spikes": len(trace["early"]), "motion_negative": trace["motion"][0],
                     "motion_positive": trace["motion"][1], "correct": int(prediction == truth),
                     "confirmed": int(prediction == observed == truth), "opposite": int(bool(truth) and
                                                                                      prediction == -truth)})
    return history, rows


def decision(records):
    require([(r["seed"], r["arm"]) for r in records] == list(product(corpus.SEEDS, study.ARMS)),
            "incomplete design")
    history, trials, totals = [], [], []
    for record in records:
        train, rows = measure(record)
        history.extend(train)
        trials.extend(rows)
        for panel in PANELS:
            group = [r for r in rows if r["panel"] == panel]
            require(len(group) == {"guest": 25, "blocked": 23}.get(panel, 16), "panel mismatch")
            totals.append({"seed": record["seed"], "arm": record["arm"], "panel": panel, "n": len(group),
                           "predictions": sum(r["early_spikes"] > 0 for r in group),
                           **{key: sum(r[key] for r in group) for key in ("correct", "confirmed", "opposite")}})
    for subset in ("training", "probes"):
        for seed in corpus.SEEDS:
            sensory = {runner.digest([(t["motion"], t["sensed"]) for t in r["trace"][subset]])
                       for r in records if r["seed"] == seed}
            require(len(sensory) == 1, "intervention changed the sensory path")
    gates = {}
    for seed in corpus.SEEDS:
        panel = {r["arm"]: r for r in totals if r["seed"] == seed and r["panel"] == "translation"}
        gates[str(seed)] = (panel["learned"]["confirmed"] >= 14 and panel["crossed"]["opposite"] >= 14
                            and panel["mixed"]["correct"] <= 8 and
                            all(panel[a]["predictions"] == 0 for a in ("frozen", "passive", "disconnected")))
    return {"by_start": gates, "passed": all(gates.values())}, {
        "trajectory.csv": history, "probes.csv.gz": trials, "groups.csv": totals}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("write", "verify"))
    args = parser.parse_args()
    archive = runner.load(study.ARCHIVE)
    require(archive["sources"] == study.sources(), "version changed")
    gates, tables = decision(archive["sessions"])
    root = corpus.RESULTS
    if args.command == "write":
        for name, rows in tables.items():
            write(root / name, rows)
        runner.save(root / "gates.json", gates)
    else:
        with TemporaryDirectory() as work:
            for name, rows in tables.items():
                target = Path(work) / name
                write(target, rows)
                require(target.read_bytes() == (root / name).read_bytes(), "public table differs")
        require(gates == runner.load(root / "gates.json"), "changed criteria")
    print(gates)


if __name__ == "__main__":
    main()
