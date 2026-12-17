"""Paired test of mature-synapse LTD in the native context graph."""

import argparse
import itertools
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory

from context_relearning.study import PHASES, plan
from native_context.schedule import CONTEXT_US, response
from native_context.study import BIN as D_BIN
from native_context.study import CELLS, DEGREE, LAB, LIMIT, metadata
from ndm0.host import execute
from ndm_choice.analysis import check, interval
from neural_scaling import runner
from neural_scaling.fit_models import crossed
from selectivity.tables import write
from temporal_access.study import checksum

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
BIN = LAB / "target/release/examples/selective_relearning"
SEEDS = tuple(range(900041, 900047))
FAMILIES = tuple(range(91301, 91305))
ARMS = {
    "baseline": ("switch", "baseline"),
    "weighted": ("switch", "weighted"),
    "uniform": ("switch", "uniform"),
    "continue": ("continue", "weighted"),
    "frozen": ("switch", "frozen"),
}
BOUNDARY = 2_560_000
NOMINAL = 0.065


def design():
    return itertools.product(SEEDS, FAMILIES, ARMS)


def weights(native, job, observations, output):
    contacts = native["src"]
    before = dict(native["before"])
    after = dict(native["changed"])
    inhib = set(native["inh"])
    changes = {name: [] for name in ("old", "new")}
    for frame, phase, mode, _, expected in observations:
        if phase != "pre" or mode != "joint":
            continue
        ctx = {j for t, j in job["frames"][frame]["pulses"] if t == CONTEXT_US}
        for name, targets in (("old", output[expected]), ("new", output[1 - expected])):
            for post in targets:
                for edge in range(DEGREE * post, DEGREE * (post + 1)):
                    if contacts[edge] in ctx and contacts[edge] not in inhib:
                        a, b = before.get(edge, NOMINAL), after.get(edge, NOMINAL)
                        changes[name].append((a, b))
    return [
        {
            "path": name,
            "contacts": len(rows),
            "start": mean(a for a, _ in rows),
            "end": mean(b for _, b in rows),
            "delta": mean(b - a for a, b in rows),
        }
        for name, rows in changes.items()
    ]


def prepare(seed, family, arm):
    exposure, mode = ARMS[arm]
    original, observations, output, anchor = plan(seed, family, exposure)
    return (
        original,
        {"seed": seed, "arm": mode, "frames": original["frames"]},
        observations,
        output,
        anchor,
    )


def measure(case):
    seed, family, arm = case
    original, job, observations, output, anchor = prepare(*case)
    native, cost = execute(job, LIMIT, BIN)
    check(native is not None, f"Native failure for {case}: {cost}")
    contacts = native["src"]
    check(len(contacts) == native["enabled"] == CELLS * DEGREE, "changed budget")
    check(len(native["events"]) == len(job["frames"]), "missing frames")
    if arm == "baseline":
        reference, reference_cost = execute(original, LIMIT, D_BIN)
        check(reference is not None, f"Reference failure {case}: {reference_cost}")
        check(
            all(native[k] == v for k, v in reference.items()),
            "baseline differs from original D/F native executable",
        )
    at = 0
    for frame, event in zip(job["frames"], native["events"], strict=True):
        check(event["at"] == at and event["muted"] == 0, "discontinuous native history")
        if frame["probe"]:
            check(event["changes"] == 0, "diagnostic probe changed weights")
        else:
            at += 32_000
    check(at == native["sim_us"], "changed simulation time")
    if arm == "frozen":
        check(native["before"] == native["changed"], "frozen acquired weights changed")
    rows = []
    for frame, phase, mode, context, expected in observations:
        ev = native["events"][frame]
        extra = native["extra_ltd"][frame]
        observed, choice = response(
            ev["spikes"], anchor if mode == "anchor" else output
        )
        rows.append(
            {
                "phase": phase,
                "mode": mode,
                "context": context,
                "expected": expected,
                "choice": choice,
                "output0": observed[0],
                "output1": observed[1],
                "extra_events": extra[0],
                "extra_depression": extra[1],
                "time_us": ev["at"],
            }
        )
    print(*case, "ok", cost["cpu_us"], flush=True)
    return {
        "seed": seed,
        "family": family,
        "arm": arm,
        "wiring": runner.digest([contacts, native["inh"]]),
        "native_hash": runner.digest(native),
        "input_hash": runner.digest(job),
        "pre_weights": runner.digest(native["before"]),
        "pre_history": runner.digest(
            [x for x in native["events"] if x["at"] < BOUNDARY]
        ),
        "contacts": len(contacts),
        "positive": native["positive"],
        "cost": cost,
        "probes": rows,
        "weights": weights(native, job, observations, output),
    }


def phase_measures(record, phase, acquired):
    available = [r for r in record["probes"] if r["phase"] == phase]
    joint = [r for r in available if r["mode"] == "joint"]
    anchor = [r for r in available if r["mode"] == "anchor"]
    concerns = [r for r in available if r["expected"] < 0]
    check(len(joint) == len(anchor) == 2 and len(concerns) == 4, "incomplete probes")
    correct = sum(r["choice"] == 1 - r["expected"] for r in joint)
    abstain = all(r["choice"] < 0 for r in concerns)
    return {
        "old": int(all(r["choice"] == r["expected"] for r in joint)),
        "new": int(correct == 2),
        "relearned": int(acquired and correct == 2),
        "conjunction": int(correct == 2 and abstain),
        "strict_relearned": int(acquired and correct == 2 and abstain),
        "anchor": int(all(r["choice"] == r["expected"] for r in anchor)),
        "new_responses": correct,
        "active_own_rival": sum(min(r["output0"], r["output1"]) >= 4 for r in joint),
        "old_activity": mean(r[f"output{r['expected']}"] for r in joint),
        "new_activity": mean(r[f"output{1 - r['expected']}"] for r in joint),
        "isolated_abstain": int(abstain),
        "extra_events": available[0]["extra_events"],
        "extra_depression": available[0]["extra_depression"],
    }


def summarize(data):
    for path, digest in data["manifest"]["sources"].items():
        check(checksum(LAB.parents[1] / path) == digest, f"changed source: {path}")
    records = data["records"]
    check(
        [tuple(r[k] for k in ("seed", "family", "arm")) for r in records]
        == list(design()),
        "incomplete paired histories",
    )
    cohorts = defaultdict(list)
    paths = defaultdict(list)
    graphs, before = {}, {}
    sessions, inventories = [], []
    for row in records:
        seed, family, arm = (row[k] for k in ("seed", "family", "arm"))
        key = {"seed": seed, "family": family, "arm": arm}
        check(row["contacts"] == CELLS * DEGREE, "wrong contact count")
        check(graphs.setdefault(seed, row["wiring"]) == row["wiring"], "changed graph")
        early = [row["pre_weights"], row["pre_history"]]
        check(before.setdefault((seed, family), early) == early, "changed acquisition")
        _, job, *_ = prepare(seed, family, arm)
        check(runner.digest(job) == row["input_hash"], "changed experimental input")
        acquired = phase_measures(row, "pre", False)["old"]
        for phase in PHASES:
            p = {**key, "phase": phase, **phase_measures(row, phase, acquired)}
            sessions.append(p)
            cohorts[arm, phase].append(p)
        for w in row["weights"]:
            paths[arm, w["path"]].append(w)
        inventories.append(
            {**key, "contacts": row["contacts"], "positive": row["positive"]}
        )

    primary = (
        "old",
        "new",
        "relearned",
        "conjunction",
        "strict_relearned",
        "anchor",
        "new_responses",
        "active_own_rival",
        "isolated_abstain",
    )
    summary = []
    for (arm, phase), series in cohorts.items():
        summary.append(
            {
                "arm": arm,
                "phase": phase,
                "sessions": len(series),
                **{k: sum(x[k] for x in series) for k in primary},
                **{
                    k: mean(x[k] for x in series)
                    for k in (
                        "old_activity",
                        "new_activity",
                        "extra_events",
                        "extra_depression",
                    )
                },
            }
        )
    effects = []
    for arm, phase, metric in itertools.product(
        ("baseline", "uniform", "continue", "frozen"),
        (48, 96, 192, "rest"),
        (
            "new",
            "relearned",
            "conjunction",
            "strict_relearned",
            "anchor",
            "active_own_rival",
        ),
    ):
        a, b = cohorts["weighted", phase], cohorts[arm, phase]
        values = interval(
            crossed(a, lambda r, k=metric: r[k]) - crossed(b, lambda r, k=metric: r[k])
        )
        effects.append({"control": arm, "phase": phase, "metric": metric, **values})
    experiment = cohorts["weighted", 192]
    comparison = next(
        x
        for x in effects
        if x["control"] == "baseline"
        and x["phase"] == 192
        and x["metric"] == "strict_relearned"
    )
    anchor_before, anchor_hold = 0, 0
    for p, q in zip(cohorts["weighted", "pre"], experiment, strict=True):
        anchor_before += p["anchor"]
        anchor_hold += p["anchor"] and q["anchor"]
    strict = sum(x["strict_relearned"] for x in experiment)
    gates = [
        {
            "metric": "strict_relearned",
            "correct": strict,
            "denominator": 24,
            "pass": strict >= 6
            and comparison["mean"] >= 0.15
            and comparison["low"] > 0,
        },
        {
            "metric": "anchor",
            "correct": anchor_hold,
            "denominator": anchor_before,
            "pass": anchor_before >= 12 and anchor_hold >= anchor_before * 0.75,
        },
    ]
    grouped_weights = [
        {
            "arm": arm,
            "path": path,
            **{
                k: mean(w[k] for w in rows)
                for k in ("contacts", "start", "end", "delta")
            },
        }
        for (arm, path), rows in paths.items()
    ]
    return {
        "summary": summary,
        "effects": effects,
        "sessions": sessions,
        "gates": gates,
        "weights": grouped_weights,
        "inventory": inventories,
    }


def comparable(data):
    return [{k: v for k, v in r.items() if k != "cost"} for r in data["records"]]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect", action="store_true")
    parser.add_argument("--output", type=Path, default=RESULTS)
    parser.add_argument("--replay", type=Path)
    parser.add_argument("--workers", type=int, choices=range(1, 13), default=8)
    args = parser.parse_args()
    directory = args.output
    archive = directory / "observations.json.gz"
    if args.collect:
        meta = metadata(args.workers)
        meta.update(
            binary_sha=checksum(BIN),
            reference_sha=checksum(D_BIN),
            build="cargo build --offline --locked --release --example selective_relearning",
        )
        for path in (
            Path(__file__),
            HERE / "PLAN.md",
            LAB / "context_relearning/study.py",
            LAB / "examples/selective_relearning.rs",
            LAB / "ndm_choice/analysis.py",
        ):
            meta["sources"][str(path.relative_to(LAB.parents[1]))] = checksum(path)
        with ThreadPoolExecutor(args.workers) as pool:
            rows = list(pool.map(measure, design()))
        check(meta["binary_sha"] == checksum(BIN), "native binary changed")
        check(meta["reference_sha"] == checksum(D_BIN), "reference binary changed")
        data = {"manifest": meta, "records": rows}
        tables = summarize(data)
        directory.mkdir(parents=True, exist_ok=False)
        runner.save(archive, data)
        for k, values in tables.items():
            write(directory / (k + ".csv"), values)
    data = runner.load(archive)
    with TemporaryDirectory() as tmp:
        for k, values in summarize(data).items():
            file = Path(tmp) / (k + ".csv")
            write(file, values)
            check(
                file.read_bytes() == (directory / file.name).read_bytes(),
                "changed table",
            )
    if args.replay:
        check(
            comparable(data) == comparable(runner.load(args.replay)),
            "native replay changed",
        )
    print("Selective relearning verified:", len(data["records"]), "histories")


if __name__ == "__main__":
    main()
