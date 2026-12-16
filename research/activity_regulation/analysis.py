"""Audit local histories and compare activity-regulation policies on paired probes."""

import argparse
import itertools
from collections import defaultdict
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

from lateral_inhibition.analysis import decision, measurements
from ndm_choice.analysis import check, interval
from neural_scaling import runner
from neural_scaling.fit_models import crossed
from relay_transfer.analysis import BANK, CELLS, CONTACTS, expected_input, trial_valid
from selectivity.tables import write
from temporal_access.study import checksum

from .study import HERE, LAB, RATES, design

RESULTS = HERE / "results"
CLOCK = {"period_us": 25_000, "epochs": 28, "washout_us": 150_000, "window_us": 10_000}
METRICS = (
    "correct",
    "signal",
    "silence",
    "usable",
    "cut",
    "difference_correct",
    "spikes",
    "recruited",
)
BANKS = ("sensor", "relay", "receiver")


def policy_name(val):
    if isinstance(val, str):
        check(val in ("fixed", "fast"), "unknown policy")
        return val
    check(len(val) == 1, "unknown policy")
    k, v = next(iter(val.items()))
    check(k in ("local", "shuffled") and v in RATES, "unknown regulation rate")
    return f"{k}-{v}"


def planned(rates, stage):
    cases = ["fixed", "fast"]
    cases.extend(f"local-{v}" for v in rates)
    if stage == "confirm":
        cases.append(f"shuffled-{rates[0]}")
    return list(itertools.product((0, 2), cases))


def validate(row, assignment, stage, rates):
    check(
        row["stage"] == stage
        and tuple(row["assignment"]) == assignment
        and row["cost"]["exit"] == 0
        and runner.digest(row["result"]) == row["sha"],
        "invalid archive",
    )
    native = row["result"]
    check(native["clock"] == CLOCK, "changed time protocol")
    tapes = native["tape"]
    check(len(tapes) == CLOCK["epochs"], "wrong number of exposure periods")
    check(
        all(
            0 <= t < CLOCK["period_us"] and 0 <= i < BANK
            for tape in tapes
            for t, i in tape
        ),
        "invalid afferents",
    )
    variants = native["arms"]
    keys = [(a["offset"], policy_name(a["policy"])) for a in variants]
    check(keys == planned(rates, stage), "incomplete factorial design")
    strong, weak = native["strong"], native["weak"]
    check(
        len(strong)
        == len(weak)
        == len(row["images"])
        == (8 if assignment[0] == "raster" else 12),
        "frame count",
    )
    for x, y in zip(strong, weak, strict=True):
        check(
            [p for p in x if p[0] in (250, 3850)] == y
            and {p[1] for p in x} == {p[1] for p in y},
            "weak exposure altered receptor identities",
        )

    base = variants[0]["inventory"]
    original = {}
    afferents = {}
    for key, a in zip(keys, variants, strict=True):
        offset, policy = key
        inv = a["inventory"]
        for k in ("drive_hash", "degrees"):
            check(inv[k] == base[k], "changed common graph")
        check(
            abs(inv["effective_inhibition"] - base["effective_inhibition"]) < 1e-5,
            "changed effective inhibition",
        )
        budget = inv["actual"]
        check(
            [
                budget[k]
                for k in ("cells", "contacts", "active_contacts", "inhibitory_cells")
            ]
            == [CELLS, CONTACTS, CONTACTS, BANK // 4],
            "changed cell or contact budgets",
        )
        check(
            original.setdefault((offset, "graph"), inv) == inv,
            "policy changed topology or weights",
        )
        bases = a["final_bases"]
        check(
            len(bases) == BANK and all(0.55 <= v <= 1.50 for v in bases),
            "threshold bounds",
        )
        if policy.startswith("local-"):
            original[offset, "local_bases"] = bases
            original[offset, "local_history"] = a["history"]
        if policy.startswith("shuffled-"):
            for lane in range(6):
                check(
                    sorted(bases[lane::6])
                    == sorted(original[offset, "local_bases"][lane::6]),
                    "permutation failed to preserve threshold distribution",
                )
            check(
                a["history"] == original[offset, "local_history"],
                "shuffled arm did not use the same exposure",
            )
        history = a["history"]
        check(len(history) == CLOCK["epochs"], "missing rate history")
        for t, (epoch, tape) in enumerate(zip(history, tapes, strict=True), start=1):
            check(
                epoch["at"] == CLOCK["period_us"] * t
                and epoch["afferent_spikes"] == len(tape),
                "actual input history",
            )
            check(
                0.55 <= epoch["base_mean"] + 1e-7 <= 1.50 + 1e-7, "bad mean threshold"
            )
            if policy in ("fixed", "fast"):
                check(epoch["lower"] == epoch["upper"] == 0, "fixed threshold moved")
        check(
            [(c["crowded"], c["weak"]) for c in a["conditions"]]
            == list(itertools.product((False, True), repeat=2)),
            "missing condition",
        )
        for c in a["conditions"]:
            flags = (c["crowded"], c["weak"])
            bg = native["background"] if flags[0] else []
            trials = [c["blank"], *c["trials"]]
            expected = [
                expected_input(bg, pulses)
                for pulses in [[], *(weak if flags[1] else strong)]
            ]
            for i, (trial, inp) in enumerate(zip(trials, expected, strict=True)):
                trial_valid(trial, inp, None)
                before = (trial["arrivals"][:3], trial["magnitude"][:3])
                check(
                    afferents.setdefault((*flags, i), before) == before,
                    "afferent route changed",
                )
    return native


def extract(stage, raw):
    manifest = runner.load(raw / "manifest.json.gz")
    check(manifest["stage"] == stage, "manifest stage")
    evidence = []
    for kind, family, seed in design(stage):
        arc = runner.load(raw / f"{kind}-{family}-{seed}.json.gz")
        data = validate(arc, (kind, family, seed), stage, manifest["rates"])
        item = {
            "kind": kind,
            "seed": seed,
            "family": family,
            "cost": arc["cost"],
            "sha": arc["sha"],
            "images": arc["images"],
        }
        item["arms"] = []
        for a in data["arms"]:
            probes = []
            for c in a["conditions"]:
                flags = {"crowded": c["crowded"], "weak": c["weak"]}
                for i, bank in enumerate(BANKS):
                    probes.append(
                        {
                            **flags,
                            "bank": bank,
                            "blank_spikes": len(c["blank"]["spikes"][i]),
                            "samples": list(measurements(c, i)),
                        }
                    )
            item["arms"].append(
                {
                    "offset": a["offset"],
                    "policy": policy_name(a["policy"]),
                    "inventory": a["inventory"],
                    "bases": a["final_bases"],
                    "epochs": a["history"],
                    "probes": probes,
                }
            )
        evidence.append(item)
    return {"manifest": manifest, "records": evidence}


def score(sample):
    scene = sample["scene"]
    value = decision(sample["scores"], scene)
    delta = decision(sample["delta_scores"], scene)
    return {**sample, **value, "difference_correct": delta["correct"]}


def mean(rows, k):
    return sum(r[k] for r in rows) / len(rows)


def summarize(data):
    meta = data["manifest"]
    stage = meta["stage"]
    check(
        [(r["kind"], r["family"], r["seed"]) for r in data["records"]]
        == list(design(stage)),
        "incomplete campaign",
    )
    for path, sha in meta["source"].items():
        check(checksum(LAB.parents[1] / path) == sha, "changed source: " + path)

    sessions = []
    budgets = []
    timeline = []
    paired = defaultdict(list)
    for row in data["records"]:
        key = {k: row[k] for k in ("kind", "family", "seed")}
        for arm in row["arms"]:
            identity = {**key, "offset": arm["offset"], "policy": arm["policy"]}
            inv = arm["inventory"]
            budgets.append(
                {
                    **identity,
                    **inv["actual"],
                    **{k: v for k, v in inv.items() if k != "actual"},
                }
            )
            timeline.extend({**identity, **frame} for frame in arm["epochs"])
            for p in arm["probes"]:
                x = [score(s) for s in p["samples"]]
                denom = len(x)
                show = {
                    **identity,
                    "crowded": p["crowded"],
                    "weak": p["weak"],
                    "bank": p["bank"],
                    "n": denom,
                    "blank_spikes": p["blank_spikes"],
                    **{k: mean(x, k) for k in METRICS},
                }
                latencies = [
                    s["difference_us"] for s in x if s["difference_us"] is not None
                ]
                show["first_delta_us"] = median(latencies) if latencies else None
                margins = [s["margin"] for s in x if s["usable"]]
                show["valid_margin"] = sum(margins) / len(margins) if margins else None
                show["valid_n"] = len(margins)
                sessions.append(show)
                paired[
                    show["kind"],
                    show["offset"],
                    show["policy"],
                    p["crowded"],
                    p["weak"],
                    p["bank"],
                ].append((show, x))
    groups = []
    for k, items in sorted(paired.items()):
        s = [p[0] for p in items]
        head = {
            **dict(
                zip(
                    ("kind", "offset", "policy", "crowded", "weak", "bank"),
                    k,
                    strict=True,
                )
            )
        }
        head.update(
            sessions=len(s),
            trials=sum(x["n"] for x in s),
            blank_spikes=sum(x["blank_spikes"] for x in s),
        )
        for metric in METRICS:
            head[metric] = mean(s, metric)
        head["valid_n"] = sum(x["valid_n"] for x in s)
        groups.append(head)

    effects = []
    gates = []
    for kind, offset, rate in itertools.product(
        sorted({s["kind"] for s in sessions}), (0, 2), meta["rates"]
    ):
        treatment = f"local-{rate}"
        controls = (
            ("fixed", "fast", f"shuffled-{rate}")
            if stage == "confirm"
            else ("fixed", "fast")
        )
        values = {}
        arm_stats = {}
        for control, crowded, weak in itertools.product(
            controls, (False, True), (False, True)
        ):
            d, e = (
                paired[kind, offset, mode, crowded, weak, "receiver"]
                for mode in (treatment, control)
            )
            dx, ex = ([s for s, _ in cohort] for cohort in (d, e))
            head = {
                "kind": kind,
                "offset": offset,
                "rate": rate,
                "against": control,
                "crowded": crowded,
                "weak": weak,
            }
            for metric in ("correct", "signal", "silence", "usable"):
                effect = interval(
                    crossed(dx, lambda r, m=metric: r[m])
                    - crossed(ex, lambda r, m=metric: r[m])
                )
                effects.append(
                    {
                        **head,
                        "metric": metric,
                        **effect,
                        "paired_valid_n": None,
                        "gain_cases": None,
                        "loss_cases": None,
                    }
                )
                values[control, crowded, weak, metric] = effect
            x, y = ([sx for _, group in cohort for sx in group] for cohort in (d, e))
            margin = [
                p["margin"] - q["margin"]
                for p, q in zip(x, y, strict=True)
                if p["usable"] and q["usable"]
            ]
            effects.append(
                {
                    **head,
                    "metric": "valid_margin",
                    "mean": sum(margin) / len(margin) if margin else None,
                    "low": None,
                    "high": None,
                    "paired_valid_n": len(margin),
                    "gain_cases": sum(
                        p["correct"] > q["correct"] for p, q in zip(x, y, strict=True)
                    ),
                    "loss_cases": sum(
                        p["correct"] < q["correct"] for p, q in zip(x, y, strict=True)
                    ),
                }
            )
            if control == "fast":
                arm_stats[crowded, weak] = dx
        primary = arm_stats[False, True]
        quiet_signal = mean(primary, "signal")
        quiet_correct = mean(primary, "correct")
        delta = values["fast", False, True, "correct"]
        lo = "mean" if stage == "screen" else "low"
        hi = "mean" if stage == "screen" else "high"
        competing_protected = (
            all(values["fast", True, w, "correct"][lo] >= -0.05 for w in (False, True))
            and values["fast", True, True, "silence"][hi] <= 0.05
        )
        blank_ok = sum(r["blank_spikes"] for r in primary) == 0
        passed = (
            quiet_correct >= 0.50
            and quiet_signal >= 0.80
            and delta["mean"] >= 0.20
            and competing_protected
            and blank_ok
            and (stage == "screen" or delta["low"] > 0)
        )
        specificity = values.get((f"shuffled-{rate}", False, True, "correct"))
        gates.append(
            {
                "kind": kind,
                "offset": offset,
                "rate": rate,
                "quiet_correct": quiet_correct,
                "quiet_signal": quiet_signal,
                "gain": delta["mean"],
                "low": delta["low"],
                "high": delta["high"],
                "competing_protected": competing_protected,
                "blank_silent": blank_ok,
                "passed": passed,
                "gain_vs_shuffled": specificity["mean"] if specificity else None,
                "low_vs_shuffled": specificity["low"] if specificity else None,
            }
        )
    return {
        "sessions": sessions,
        "groups": groups,
        "effects": effects,
        "gates": gates,
        "budgets": budgets,
        "history": timeline,
    }


def choose(gates):
    screened = [g for g in gates if g["kind"] == "raster" and g["offset"] == 0]
    qualifying = [g for g in screened if g["passed"]]
    result = min(
        qualifying or screened,
        key=lambda g: (-round(g["quiet_correct"], 12), g["rate"]),
    )
    return {
        "rate": result["rate"],
        "met_screen_criteria": result["passed"],
        "screen_quiet_correct": result["quiet_correct"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("screen", "confirm"))
    parser.add_argument("--raw", type=Path)
    parser.add_argument("--replay", type=Path)
    args = parser.parse_args()
    directory = RESULTS / args.stage
    observations = directory / "observations.json.gz"
    selection = RESULTS / "selection.json"
    if args.raw:
        data = extract(args.stage, args.raw)
        directory.mkdir(parents=True, exist_ok=False)
        answer = summarize(data)
        runner.save(observations, data)
        for label, rows in answer.items():
            write(directory / (label + ".csv"), rows)
        if args.stage == "screen":
            check(not selection.exists(), "selection already fixed")
            runner.save(selection, choose(answer["gates"]))
    data = runner.load(observations)
    answer = summarize(data)
    with TemporaryDirectory() as tmp:
        for label, rows in answer.items():
            output = Path(tmp) / (label + ".csv")
            write(output, rows)
            check(
                output.read_bytes() == (directory / output.name).read_bytes(),
                "changed report",
            )
    choice = runner.load(selection)
    if args.stage == "screen":
        check(choice == choose(answer["gates"]), "selection changed")
        print("Selection locked", choice)
    else:
        check(choice == data["manifest"]["selection"], "holdout selection changed")
    if args.replay:
        second = extract(args.stage, args.replay)
        first = [{k: v for k, v in r.items() if k != "cost"} for r in data["records"]]
        later = [{k: v for k, v in r.items() if k != "cost"} for r in second["records"]]
        check(first == later, "paired replay changed")
        print(len(first), "exact native replays")
    print("Gates", answer["gates"])


if __name__ == "__main__":
    main()
