"""Paired continued exposure and retention using the original D Rust graph."""

import argparse
import itertools
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from native_context.schedule import CONTEXT_US, CUE_US, TARGET_US, request, response
from native_context.study import BIN, CELLS, DEGREE, LAB, LIMIT, metadata
from ndm0.host import execute
from ndm_choice.analysis import check, interval
from neural_scaling import runner
from neural_scaling.fit_models import crossed
from selectivity.tables import write
from temporal_access.study import checksum

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
SEEDS = tuple(range(900031, 900037))
FAMILIES = tuple(range(91201, 91205))
ARMS = ("switch", "continue", "frozen")
DOSES = (12, 24, 48, 96, 192)
PHASES = ("naive", "pre", *DOSES, "rest")
FRAME_US = 32_000


def assignments():
    return itertools.product(SEEDS, FAMILIES, ARMS)


def physical_frame(*stimuli, probe=False):
    return {
        "pulses": sorted((t, i) for t, cells in stimuli for i in cells),
        "probe": probe,
        "cut": [],
    }


def plan(seed, family, arm):
    reference, notes, output = request(seed, family, "learned")
    coords = Random(family).sample(range(CELLS), CELLS)
    contexts = (coords[:8], coords[32:40])
    cue = coords[64:72]
    old = [
        expected
        for _, phase, mode, _, expected in notes
        if phase == "before" and mode == "joint"
    ]
    check(sorted(old) == [0, 1], "invalid D mapping")
    new = old[::-1]
    alien = tuple(
        (coords[i : i + 8], coords[i + 8 : i + 16], coords[i + 16 : i + 32])
        for i in (128, 160)
    )
    anchor_outputs = [a[2] for a in alien]
    start = max(i for i, phase, *_ in notes if phase == "interference") + 1
    end = min(i for i, phase, *_ in notes if phase == "reversal")
    check(end - start == 24, "invalid initial reversal schedule")
    prefix = reference["frames"][:start]
    frames, observations = [], []

    def diagnostic(phase):
        for i, (ctx, anchor_cue, _) in enumerate(alien):
            observations.append((len(frames), phase, "anchor", i, i))
            frames.append(
                physical_frame((CONTEXT_US, ctx), (CUE_US, anchor_cue), probe=True)
            )
        for mode, ctx_list, show in (
            ("joint", contexts, True),
            ("context", contexts, False),
            ("cue", ((),), True),
            ("empty", ((),), False),
        ):
            for i, ctx in enumerate(ctx_list):
                expected = old[i] if mode == "joint" else -1
                observations.append((len(frames), phase, mode, i, expected))
                stimuli = ((CONTEXT_US, ctx), (CUE_US, cue if show else ()))
                frames.append(physical_frame(*stimuli, probe=True))

    def train(i, mapping):
        return physical_frame(
            (CONTEXT_US, contexts[i]), (CUE_US, cue), (TARGET_US, output[mapping[i]])
        )

    diagnostic("naive")
    frames.extend(prefix)
    diagnostic("pre")
    if arm == "continue":
        for frame in reference["frames"][start:end]:
            actual = {j for t, j in frame["pulses"] if t == CONTEXT_US}
            i = next(i for i, ctx in enumerate(contexts) if actual == set(ctx))
            frames.append(train(i, old))
    else:
        frames.extend(reference["frames"][start:end])
    diagnostic(12)
    rng = Random(family ^ 0x900F6)
    mapping = old if arm == "continue" else new
    for earlier, later in itertools.pairwise(DOSES):
        for _ in range(later - earlier):
            for i in rng.sample(range(2), 2):
                frames.append(train(i, mapping))
        diagnostic(later)
    frames.extend(physical_frame() for _ in range(32))
    diagnostic("rest")
    return (
        {"seed": seed, "plastic": arm != "frozen", "frames": frames},
        observations,
        output,
        anchor_outputs,
    )


def measure(case):
    seed, family, arm = case
    job, observations, output, anchor = plan(seed, family, arm)
    native, cost = execute(job, LIMIT, BIN)
    check(native is not None, f"Native failure for {case}: {cost}")
    contacts = native["src"]
    check(len(contacts) == CELLS * DEGREE, "wrong connectivity budget")
    for post in range(CELLS):
        incoming = contacts[post * DEGREE : (post + 1) * DEGREE]
        check(
            len(set(incoming)) == DEGREE
            and all(0 <= i < CELLS and i != post for i in incoming),
            "wrong recurrent graph",
        )
    check(len(native["events"]) == len(job["frames"]), "missing frames")
    history = {}
    at, changes = 0, 0
    for i, (frame, event) in enumerate(
        zip(job["frames"], native["events"], strict=True)
    ):
        check(event["at"] == at and event["muted"] == 0, "discontinuous native history")
        if frame["probe"]:
            check(event["changes"] == 0, "diagnostic probe changed weights")
            history[i] = (at, changes)
        else:
            at += FRAME_US
            changes += event["changes"]
    check(at == native["sim_us"], "wrong duration")
    check(
        arm != "frozen" or (not native["changed"] and changes == 0),
        "frozen history learned",
    )

    rows = []
    for i, phase, mode, target, expected in observations:
        spikes = native["events"][i]["spikes"]
        counts, choice = response(spikes, anchor if mode == "anchor" else output)
        time, updates = history[i]
        rows.append(
            {
                "phase": phase,
                "mode": mode,
                "context": target,
                "expected": expected,
                "choice": choice,
                "output0": counts[0],
                "output1": counts[1],
                "time_us": time,
                "cumulative_updates": updates,
            }
        )
    print(*case, "ok", cost["cpu_us"], flush=True)
    return {
        "seed": seed,
        "family": family,
        "arm": arm,
        "wiring_sha": runner.digest([contacts, native["inh"]]),
        "native_sha": runner.digest(native),
        "request_sha": runner.digest(job),
        "cost": cost,
        "cells": CELLS,
        "contacts": len(contacts),
        "changed_weights": len(native["changed"]),
        "probes": rows,
    }


def measures(record, phase):
    trials = [r for r in record["probes"] if r["phase"] == phase]
    joint = [r for r in trials if r["mode"] == "joint"]
    anchor = [r for r in trials if r["mode"] == "anchor"]
    check(len(joint) == len(anchor) == 2, "missing paired context probes")
    correct_old = sum(r["choice"] == r["expected"] for r in joint)
    correct_new = sum(r["choice"] == 1 - r["expected"] for r in joint)
    quiet = all(r["choice"] == -1 for r in trials if r["expected"] == -1)
    return {
        "old": int(correct_old == 2),
        "new": int(correct_new == 2),
        "conjunction_new": int(correct_new == 2 and quiet),
        "anchor": int(all(r["choice"] == r["expected"] for r in anchor)),
        "old_responses": correct_old,
        "new_responses": correct_new,
        "abstain_responses": sum(r["choice"] < 0 for r in joint),
        "silent_responses": sum(r["output0"] == r["output1"] == 0 for r in joint),
        "cumulative_updates": trials[0]["cumulative_updates"],
        "time_us": trials[0]["time_us"],
    }


def retention(rows, arm, learned, start, end):
    before = rows[arm, start]
    after = rows[arm, end]
    return sum(a[learned] for a in before), sum(
        a[learned] and b[learned] for a, b in zip(before, after, strict=True)
    )


def summarize(data):
    for path, digest in data["manifest"]["sources"].items():
        check(checksum(LAB.parents[1] / path) == digest, f"source changed: {path}")
    check(
        [tuple(r[k] for k in ("seed", "family", "arm")) for r in data["records"]]
        == list(assignments()),
        "missing histories",
    )
    wiring = {}
    cohorts = defaultdict(list)
    sessions = []
    probes = []
    for r in data["records"]:
        key = {k: r[k] for k in ("seed", "family", "arm")}
        check(r["contacts"] == CELLS * DEGREE and r["cells"] == CELLS, "wrong budgets")
        check(
            wiring.setdefault(r["seed"], r["wiring_sha"]) == r["wiring_sha"],
            "graph changed",
        )
        job, _, _, _ = plan(r["seed"], r["family"], r["arm"])
        check(r["request_sha"] == runner.digest(job), "changed input history")
        probes.extend({**key, **dict(sorted(trial.items()))} for trial in r["probes"])
        for phase in PHASES:
            row = {**key, "phase": phase, **measures(r, phase)}
            sessions.append(row)
            cohorts[r["arm"], phase].append(row)
    summary = []
    for (arm, phase), rows in cohorts.items():
        fields = (
            "old",
            "new",
            "conjunction_new",
            "anchor",
            "old_responses",
            "new_responses",
            "abstain_responses",
            "silent_responses",
        )
        summary.append(
            {
                "arm": arm,
                "phase": phase,
                "sessions": len(rows),
                **{k: sum(x[k] for x in rows) for k in fields},
                "time_us": rows[0]["time_us"],
            }
        )
    effects = []
    for phase in (*DOSES, "rest"):
        for control, baseline_phase, metric in (
            ("switch", 12, "new"),
            ("continue", phase, "new"),
            ("frozen", phase, "new"),
            ("continue", phase, "anchor"),
        ):
            a, b = cohorts["switch", phase], cohorts[control, baseline_phase]
            values = interval(
                crossed(a, lambda r, k=metric: r[k])
                - crossed(b, lambda r, k=metric: r[k])
            )
            effects.append(
                {
                    "phase": phase,
                    "control": control,
                    "baseline_phase": baseline_phase,
                    "metric": metric,
                    **values,
                }
            )
    gate_effects = [
        r
        for r in effects
        if r["phase"] == 192
        and r["metric"] == "new"
        and r["control"] in ("continue", "switch")
    ]
    acquired, persisted = retention(cohorts, "switch", "new", 192, "rest")
    anchors, retained_anchors = retention(cohorts, "switch", "anchor", "pre", 192)
    _, anchor_rest = retention(cohorts, "switch", "anchor", "pre", "rest")
    primary = acquired >= 12 and all(
        x["mean"] >= 0.30 and x["low"] > 0 for x in gate_effects
    )
    gates = [
        {"metric": "new", "success": acquired, "denominator": 24, "pass": primary},
        {
            "metric": "anchor",
            "success": retained_anchors,
            "denominator": anchors,
            "pass": anchors >= 12 and retained_anchors / max(anchors, 1) >= 0.75,
        },
        {
            "metric": "anchor_rest",
            "success": anchor_rest,
            "denominator": anchors,
            "pass": None,
        },
        {
            "metric": "new_rest",
            "success": persisted,
            "denominator": acquired,
            "pass": persisted / acquired >= 0.8 if primary else None,
        },
    ]
    return {
        "summary": summary,
        "sessions": sessions,
        "probes": probes,
        "effects": effects,
        "gates": gates,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect", action="store_true")
    parser.add_argument("--output", type=Path, default=RESULTS)
    parser.add_argument("--replay", type=Path)
    parser.add_argument("--workers", type=int, choices=range(1, 13), default=6)
    args = parser.parse_args()
    output = args.output
    archive = output / "observations.json.gz"
    if args.collect:
        meta = metadata(args.workers)
        for path in (
            Path(__file__),
            HERE / "PLAN.md",
            LAB / "native_context/schedule.py",
            LAB / "ndm_choice/analysis.py",
        ):
            meta["sources"][str(path.relative_to(LAB.parents[1]))] = checksum(path)
        with ThreadPoolExecutor(args.workers) as pool:
            all_rows = list(pool.map(measure, assignments()))
        check(meta["binary_sha"] == checksum(BIN), "native binary changed")
        data = {"manifest": meta, "records": all_rows}
        tables = summarize(data)
        output.mkdir(parents=True, exist_ok=False)
        runner.save(archive, data)
        for k, table in tables.items():
            write(output / (k + ".csv"), table)
    data = runner.load(archive)
    with TemporaryDirectory() as tmp:
        for k, table in summarize(data).items():
            file = Path(tmp) / (k + ".csv")
            write(file, table)
            check(
                file.read_bytes() == (output / file.name).read_bytes(), "changed table"
            )
    if args.replay:

        def comparable(d):
            return [{k: v for k, v in r.items() if k != "cost"} for r in d["records"]]

        check(
            comparable(data) == comparable(runner.load(args.replay)),
            "native replay changed",
        )
    print("Native relearning verified:", len(data["records"]), "histories")


if __name__ == "__main__":
    main()
