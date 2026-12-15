"""E09b paired, crossed evaluation of completed simulations. Never sends input to the network."""

import argparse
from itertools import product
from pathlib import Path

import numpy as np

from neural_scaling.fit_models import crossed, indices, interval
from neural_scaling.metrics import compare, csv_write
from neural_scaling.runner import digest, load, save

from .study import ARMS, LEADS, PHASES, SAMPLES, design, schedule

COPY = 1100
DEN = {
    "access": 4,
    "ms1": 4,
    "outside": 4,
    "blank": 4,
    "all": 4,
    "paired": 4,
    "control": 4,
    "lost": 4,
    "added": 4,
    "silent": 18,
    "saturated": 18,
    "pre_a": 2,
    "early_a": 2,
    "new_a": 2,
    "new_b": 2,
    "held": 2,
    "both": 1,
    "fixed_new_a": 2,
    "fixed_new_b": 2,
}


def port(spikes, start, end):
    return {j for t, j in spikes if 32 <= j < 96 and start <= t < end}


def motor_read(event, case, onset):
    spikes = event["spikes"]
    hits = port(spikes, COPY, onset)
    off = [t for t, j in spikes if COPY <= t < onset and j >= 32]
    if any(t < COPY + 1000 for t in off):
        raise ValueError("unexpected background activity before first arrival")
    if len({j for t, j in spikes if t == COPY and j in range(case, 32, 4)}) != 8:
        raise ValueError("incomplete motor volley")
    arms = {arm: event[arm]["edges"] for arm in ("all", "paired", "control")}
    if not set(map(tuple, arms["paired"])).issubset(set(map(tuple, arms["all"]))):
        raise ValueError("mismatched lesion")
    for x, y in zip(arms["paired"], arms["control"], strict=True):
        if x[2:5] != y[2:5] or x[1] not in range(case, 32, 4) or y[1] in range(case, 32, 4):
            raise ValueError("unmatched control")
    cuts = {arm: int(bool(port(event[arm]["spikes"], COPY, onset))) for arm in arms}
    for arm, edges in arms.items():
        cuts[arm + "_edges"] = len(edges)
        cuts[arm + "_mass"] = sum(row[-1] for row in edges)
        cuts[arm + "_history"] = sum(row[-2] for row in edges)
        cuts[arm + "_cancel"] = event[arm]["cancelled"]
    return hits, {
        "access": int(bool(hits)),
        "ms1": int(bool(port(spikes, COPY, COPY + 1001))),
        "outside": int(bool(off)),
        "first_us": min(off) - COPY if off else None,
        "after_ms1": len({j for t, j in spikes if COPY + 1000 < t < onset and j >= 32}),
        **event["geometry"],
        **cuts,
    }


def memory(choices):
    new_a = (choices["early"] - choices["pre"]) & {0, 1}
    new_b = (choices["final"] - choices["rest"]) & {2, 3}
    held = new_a & choices["final"]
    return {
        "pre_a": len(choices["pre"] & {0, 1}),
        "early_a": len(choices["early"] & {0, 1}),
        "new_a": len(new_a),
        "new_b": len(new_b),
        "held": len(held),
        "both": int(bool(held and new_b)),
    }


def score(record):
    spec, res = record["spec"], record["result"]
    onset = res["onset_us"]
    initial = res["initial"]
    phases = [a["at_us"] for a in res["audit"]]
    if (
        COPY + spec["lead"] != onset
        or res["frame_us"] != 32000
        or res["sim_us"] != 576000
        or phases != [0, 0, 256000, 320000, 576000]
        or res["audit"][0] != res["audit"][1]
        or initial["n"] != 512
        or initial["s"] != 8192
        or initial["degree"] != [16, 16]
        or digest(res) != record["output_sha"]
    ):
        raise ValueError("invalid timeline, design or replay digest")
    if schedule(spec["seed"], spec["arm"]) != (record["actions"], record["tags"]):
        raise ValueError("schedule mismatch")
    events = {(s, i, v): e for (s, i, v), e in zip(record["tags"], res["events"], strict=True)}
    images = []
    for i, view in product(range(6), (2, 3, 4)):
        spikes = events["post", i, view]["spikes"]
        n = len({j for t, j in spikes if onset <= t < onset + 12000 and 256 <= j < 512})
        images.append(
            {
                "id": spec["id"],
                "case": i,
                "view": view,
                "fired": n,
                "silent": int(n == 0),
                "saturated": int(10 * n >= 9 * 256),
            }
        )
    trials = []
    correct = {p: set() for p in PHASES}
    fixed = {p: set() for p in PHASES}
    for phase in PHASES:
        gallery = [port(events[phase + "Image", i, 0]["spikes"], onset, onset + 1) for i in range(4)]
        if phase == "pre":
            initial_gallery = gallery
        blank = port(events[phase + "Empty", -1, -1]["spikes"], COPY, onset)
        for i in range(4):
            motor = events[phase + "Motor", i, -1]
            both = events[phase + "Both", i, 0]["spikes"]
            hits, readout = motor_read(motor, i, onset)
            if hits != port(both, COPY, onset):
                raise ValueError("future input changed early response")
            image = port(both, onset, onset + 1)
            ok, choice, margin = compare(hits, gallery, i)
            if ok:
                correct[phase].add(i)
            original = compare(hits, initial_gallery, i)[1]
            if original == i:
                fixed[phase].add(i)
            trials.append(
                {
                    "id": spec["id"],
                    "phase": phase,
                    "case": i,
                    "primary": int((phase == "early" and i < 2) or (phase == "final" and i >= 2)),
                    **readout,
                    "blank": int(bool(blank)),
                    "correct": ok,
                    "choice": choice,
                    "margin": margin,
                    "choice_pre": original,
                    "ports": len(hits),
                    "image": len(gallery[i]),
                    "both_image": len(image),
                    "lost": int(bool(gallery[i] - image)),
                    "added": int(bool(image - gallery[i])),
                }
            )
    primary = [r for r in trials if r["primary"]]
    counts = {
        k: sum(r[k] for r in primary)
        for k in ("access", "ms1", "outside", "blank", "all", "paired", "control", "lost", "added")
    }
    counts.update({k: sum(r[k] for r in images) for k in ("silent", "saturated")})
    counts.update(memory(correct))
    counts.update({"fixed_" + k: v for k, v in memory(fixed).items() if k.startswith("new_")})
    run = {
        **spec,
        **counts,
        "init": initial["graph"],
        "end": res["end"]["graph"],
        "learned": res["end"]["learned"],
        **{f"state_{i}": a["state"] for i, a in enumerate(res["audit"])},
        **{k: record[k] for k in ("stimuli_sha", "request_sha", "output_sha")},
        **record["cost"],
    }
    return run, trials, images


def ratio(a, b):
    if not b.sum():
        return [None, None, None], 4000
    i, j = indices(a.shape, 4000)
    x, y = [m[i[:, :, None], j[:, None, :]].sum(axis=(1, 2)) for m in (a, b)]
    mask = y > 0
    return [float(a.sum() / b.sum()), *np.quantile(x[mask] / y[mask], [0.025, 0.975]).tolist()], int(
        (~mask).sum()
    )


def evaluate(cohort, runs):
    summary, effects, grids = [], [], {}

    def line(key, lead, arm, outcome):
        return {"cohort": cohort, "arm": arm, "lead_us": lead, key: outcome}

    def estimate(ci):
        return dict(zip(("rate", "lo95", "hi95"), ci, strict=True))

    for arm, lead in product(ARMS, LEADS):
        subset = [r for r in runs if r["arm"] == arm and r["lead"] == lead]
        for k, den in DEN.items():
            n = crossed(subset, lambda r, k=k: r[k])
            grids[arm, lead, k] = n / den
            summary.append(
                {
                    **line("metric", lead, arm, k),
                    "count": int(n.sum()),
                    "den": len(subset) * den,
                    **estimate(interval(n / den)),
                    "undefined_draws": 0,
                }
            )
        h, a = [grids[arm, lead, k] * 2 for k in ("held", "new_a")]
        ci, missed = ratio(h, a)
        summary.append(
            {
                **line("metric", lead, arm, "retention"),
                "count": int(h.sum()),
                "den": int(a.sum()),
                **estimate(ci),
                "undefined_draws": missed,
            }
        )
    for arm, lead in product(ARMS, LEADS):
        if arm == "full" and lead == 3400:
            continue
        if arm != "full" and lead != 3400:
            continue
        for k in DEN:
            delta = grids["full", 3400, k] - grids[arm, lead, k]
            effects.append({**line("metric", lead, arm, k), **estimate(interval(delta))})
    cuts = grids["full", 3400, "control"] - grids["full", 3400, "paired"]
    for row in summary:
        if row["arm"] == "full" and row["lead_us"] == 3400 and row["metric"] == "retention":
            retention = row["rate"]

    def beats(arm, lead, key, threshold):
        v, low, _ = interval(grids["full", 3400, key] - grids[arm, lead, key])
        return v >= threshold and low > 0

    criteria = {
        "access": beats("full", 1400, "access", 0.15),
        "activity": all(
            abs((grids["full", 3400, k] - grids["full", 1400, k]).mean()) <= 0.05
            for k in ("silent", "saturated")
        ),
        "acquisition": all(grids["full", 3400, k].mean() >= 0.5 for k in ("new_a", "new_b")),
        "retention": None if retention is None else retention >= 0.75,
        **{"over_" + a: beats(a, 3400, "new_a", 0.10) for a in ("swap", "frozen")},
    }
    gate = {
        "criteria": criteria,
        "passed": all(criteria.values()),
        "control_minus_paired_access": estimate(interval(cuts)),
    }
    return summary, effects, gate


def analyze(folder, out):
    out.mkdir(exist_ok=True, parents=True)
    records = {k: [] for k in ("runs", "trials", "images", "summary", "effects")}
    manifests, gates = {}, {}
    for cohort in SAMPLES:
        source = folder / cohort
        m = load(source / "manifest.json")
        if m["specs"] != design(cohort) or load(source / "failures.json"):
            raise ValueError("incomplete cohort")
        manifests[cohort] = m
        runs = []
        for spec in m["specs"]:
            record = load(source / (spec["id"] + ".json.gz"))
            if record["spec"] != spec or record["cost"].get("exit") != 0:
                raise ValueError("invalid record")
            run, trials, images = score(record)
            runs.append({"cohort": cohort, **run})
            records["trials"].extend(trials)
            records["images"].extend(images)
        for key, by in (("init", "seed"), ("stimuli_sha", "family")):
            if len({(r[by], r[key]) for r in runs}) != len({r[by] for r in runs}):
                raise ValueError("unpaired design")
        summary, effects, gates[cohort] = evaluate(cohort, runs)
        records["summary"].extend(summary)
        records["effects"].extend(effects)
        records["runs"].extend(runs)
        print(cohort, gates[cohort], flush=True)
    for k, data in records.items():
        csv_write(out / (k + ".csv" + ("" if k in ("summary", "effects") else ".gz")), data)
    save(out / "gates.json", gates)
    save(out / "manifest.json.gz", manifests)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("out", type=Path)
    a = p.parse_args()
    analyze(a.folder, a.out)
