"""Controlled uniform-threshold replay on the archived LR-0090-B pairs."""

import argparse
import csv
import itertools
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory

from activity_regulation.analysis import policy_name, score
from activity_regulation.study import design
from lateral_inhibition.analysis import measurements
from ndm0 import host
from ndm_choice.analysis import check, interval
from neural_scaling import runner
from neural_scaling.fit_models import crossed
from selectivity.tables import write
from temporal_access.study import checksum

HERE = Path(__file__).resolve().parent
LAB = HERE.parent
BASE = LAB / "activity_regulation/results"
BIN = LAB / "target/release/examples/uniform_threshold"
KEYS = ("correct", "signal", "silence", "cut", "spikes", "recruited", "difference_us")
POLICIES = ("fast", "local", "shuffled", "matched", "preset")
CELLS = 1248
CONTACTS = 3456
BANK = 384


def calibration():
    choice = runner.load(BASE / "selection.json")
    with (BASE / "screen/history.csv").open() as f:
        selected = [
            float(r["base_mean"])
            for r in csv.DictReader(f)
            if r["policy"] == f"local-{choice['rate']}" and int(r["at"]) == 700000
        ]
    check(len(selected) == 18, "wrong calibration cohort")
    return choice["rate"], round(mean(selected), 2)


def compact(arm, policy, identity, frozen):
    rows = []
    check(
        [(c["crowded"], c["weak"]) for c in arm["conditions"]]
        == list(itertools.product((False, True), repeat=2)),
        "changed test design",
    )
    for c, reference in zip(arm["conditions"], frozen["conditions"], strict=True):
        trials = [c["blank"], *c["trials"]]
        expected = [reference["blank"], *reference["trials"]]
        for x, y in zip(trials, expected, strict=True):
            check(
                (
                    x["spikes"][0],
                    x["arrivals"][:3],
                    x["magnitude"][:3],
                    x["active_contacts"],
                    x["canceled"],
                )
                == (
                    y["spikes"][0],
                    y["arrivals"][:3],
                    y["magnitude"][:3],
                    CONTACTS,
                    0,
                ),
                "changed afferents or contacts",
            )
        rows.append(
            {
                **identity,
                "policy": policy,
                "crowded": c["crowded"],
                "weak": c["weak"],
                "blank_spikes": len(c["blank"]["spikes"][2]),
                "probes": [
                    {k: probe[k] for k in KEYS}
                    for probe in map(score, measurements(c, 2))
                ],
            }
        )
    return rows


def replay(native, rate, preset, assignment):
    _, _, seed = assignment
    job = {
        "seed": seed,
        "rate": rate,
        "preset": preset,
        **{k: native[k] for k in ("background", "tape", "weak", "strong")},
    }
    out, cost = host.execute(job, 240, BIN)
    check(out is not None, f"Native failure for {assignment}: {cost}")
    check([a["offset"] for a in out] == [0, 2], "inhibition assignment")
    return out, cost


def measure(origin, assignment, expected_sha, rate, preset):
    kind, family, seed = assignment
    row = runner.load(origin / f"{kind}-{family}-{seed}.json.gz")
    native = row["result"]
    check(
        tuple(row["assignment"]) == assignment
        and row["sha"] == expected_sha
        and runner.digest(native) == expected_sha,
        "changed LR-0090-B replay",
    )
    out, cost = replay(native, rate, preset, assignment)
    previous = {(a["offset"], policy_name(a["policy"])): a for a in native["arms"]}
    rows = []
    thresholds = []
    for arm in out:
        offset = arm["offset"]
        identity = {"kind": kind, "family": family, "seed": seed, "offset": offset}
        local = previous[offset, f"local-{rate}"]
        fast = previous[offset, "fast"]
        shuffled = previous[offset, f"shuffled-{rate}"]
        history, bases = arm["local_history"], arm["local_bases"]
        check(
            history == local["history"] and bases == local["final_bases"],
            "local baseline replay changed",
        )
        check(len(bases) == BANK, "receiver count")
        m = mean(bases)
        thresholds.append({"offset": offset, "matched": m, "preset": preset})
        check(
            [x["policy"] for x in arm["uniform"]] == ["matched", "preset"]
            and all(x["lower"] == x["upper"] == 0 for x in arm["fixed_history"]),
            "policy or threshold drift",
        )
        for control in arm["uniform"]:
            inv = control["inventory"]
            check(
                inv == local["inventory"]
                and inv["actual"]["cells"] == CELLS
                and inv["actual"]["contacts"] == CONTACTS
                and inv["actual"]["active_contacts"] == CONTACTS,
                "changed budget",
            )
            p = control["policy"]
            base = m if p == "matched" else preset
            check(
                len(control["bases"]) == BANK
                and len(set(control["bases"])) == 1
                and abs(control["bases"][0] - base) < 1e-7,
                "nonuniform or wrong base",
            )
            rows.extend(compact(control, p, identity, local))
        for p, baseline in zip(POLICIES[:3], (fast, local, shuffled), strict=True):
            rows.extend(compact(baseline, p, identity, local))
    print(kind, family, seed, "ok", cost["cpu_us"], flush=True)
    return {
        "assignment": assignment,
        "input_sha": expected_sha,
        "native_sha": runner.digest(out),
        "cost": cost,
        "thresholds": thresholds,
        "rows": rows,
    }


def summarize(archive):
    groups = defaultdict(list)
    for record in archive["records"]:
        for r in record["rows"]:
            values = {
                k: mean(x[k] for x in r["probes"]) for k in KEYS if k != "difference_us"
            }
            groups[r["kind"], r["offset"], r["crowded"], r["weak"], r["policy"]].append(
                {
                    "n": len(r["probes"]),
                    "seed": r["seed"],
                    "family": r["family"],
                    "blank_spikes": r["blank_spikes"],
                    **values,
                }
            )
    totals, effects = [], []
    for (kind, offset, crowded, weak, policy), rows in sorted(groups.items()):
        identity = {
            "kind": kind,
            "offset": offset,
            "crowded": crowded,
            "weak": weak,
            "policy": policy,
        }
        totals.append(
            {
                **identity,
                "trials": sum(r["n"] for r in rows),
                "correct": sum(round(r["correct"] * r["n"]) for r in rows),
                "signal": sum(round(r["signal"] * r["n"]) for r in rows),
                "silence": sum(round(r["silence"] * r["n"]) for r in rows),
                "cut": sum(round(r["cut"] * r["n"]) for r in rows),
                "blank_spikes": sum(r["blank_spikes"] for r in rows),
                "mean_spikes": mean(r["spikes"] for r in rows),
                "mean_recruited": mean(r["recruited"] for r in rows),
            }
        )
        if policy in ("matched", "preset"):
            reference = groups[kind, offset, crowded, weak, "local"]
            for value in ("correct", "silence", "cut"):
                delta = interval(
                    crossed(rows, lambda r, name=value: r[name])
                    - crossed(reference, lambda r, name=value: r[name])
                )
                effects.append(
                    {**identity, "against": "local", "metric": value, **delta}
                )
    return {"groups": totals, "effects": effects}


def metrics_only(archive):
    return [
        {k: v for k, v in record.items() if k != "cost"}
        for record in archive["records"]
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--origin", type=Path)
    parser.add_argument("--output", type=Path, default=HERE / "results")
    parser.add_argument("--replay", type=Path)
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()
    output = args.output
    archive = output / "observations.json.gz"
    if args.origin:
        rate, preset = calibration()
        recorded = runner.load(BASE / "confirm/observations.json.gz")
        original = {
            (r["kind"], r["family"], r["seed"]): r["sha"] for r in recorded["records"]
        }
        check(set(original) == set(design("confirm")), "missing baseline assignment")
        manifest = host.metadata(args.workers, 240)
        manifest.update(
            binary=checksum(BIN),
            build="cargo build --offline --locked --release --example uniform_threshold",
            rate=rate,
            preset=preset,
            parent_capture=checksum(BASE / "confirm/observations.json.gz"),
            parent_calibration=checksum(BASE / "screen/history.csv"),
        )
        for p in (
            HERE / "PLAN.md",
            Path(__file__),
            LAB / "examples/uniform_threshold.rs",
            LAB / "relay_transfer/circuit.rs",
            LAB / "activity_regulation/circuit.rs",
        ):
            manifest["source"][str(p.relative_to(LAB.parents[1]))] = checksum(p)
        with ThreadPoolExecutor(args.workers) as pool:
            rows = list(
                pool.map(
                    lambda k: measure(args.origin, k, original[k], rate, preset),
                    design("confirm"),
                )
            )
        check(checksum(BIN) == manifest["binary"], "native binary changed")
        output.mkdir(parents=True, exist_ok=False)
        data = {"manifest": manifest, "records": rows}
        runner.save(archive, data)
        for label, rows in summarize(data).items():
            write(output / (label + ".csv"), rows)
    data = runner.load(archive)
    if args.replay:
        check(
            metrics_only(data) == metrics_only(runner.load(args.replay)),
            "deterministic replay changed",
        )
    check(len(data["records"]) == 60, "incomplete confirmation")
    for path, digest in data["manifest"]["source"].items():
        check(checksum(LAB.parents[1] / path) == digest, f"changed source: {path}")
    with TemporaryDirectory() as tmp:
        for label, rows in summarize(data).items():
            name = label + ".csv"
            p = Path(tmp) / name
            write(p, rows)
            check(p.read_bytes() == (output / name).read_bytes(), "changed table")
    print("Uniform control verified:", len(data["records"]), "pairs")


if __name__ == "__main__":
    main()
