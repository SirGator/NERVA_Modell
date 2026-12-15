"""Evaluate strictly after the session. Matched branches share one 30 s prefix."""

import argparse
from collections import defaultdict
from pathlib import Path

import numpy as np

from ndm0.endpoints import motor
from neural_scaling import runner as lab
from neural_scaling.fit_models import crossed, indices
from selectivity.tables import write

from .study import ACTIONS, WORLDS, allowed, design, wiring


def require(test, reason):
    if not test:
        raise ValueError(reason)


def assess(s, world, history, tables):
    combined = [history[world]] if world == "frozen" else [history["shared"], history[world]]
    frames = [r for part in combined for r in part["frames"]]
    probes = [r for part in combined for r in part["probes"]]
    sites, late = wiring(s["family"])
    require([p["at"] for p in probes] == [i * 15000000 for i in range(5)], "clock")
    require(
        len(frames) == 600 and all(p["plastic"] == (world != "frozen") for p in probes),
        "missing frames",
    )
    prev = None
    for i, frame in enumerate(frames):
        expected = prev if prev is not None and allowed(world, i, prev in late) else None
        require(frame["step"] == i + 1 and frame["effect"] == expected, "causality")
        prev = ACTIONS.index(frame["action"]) if frame["action"] != "wait" else None
    ports = list(map(set, sites))
    row = {**s, "world": world}
    counts = {
        "acquired": 0,
        "retained": 0,
        "available": 0,
        "new": 0,
        "apparent": 0,
        "cut": 0,
        "sham": 0,
    }
    for i in range(7):
        responses = {
            key: [motor(set(p[key][i]), ports, i)[2] for p in probes]
            for key in ("motor", "cut", "sham")
        }
        flags = [int(m and not c) for m, c in zip(responses["motor"], responses["cut"], strict=True)]
        exposures = [f["step"] for f in frames if f["effect"] == i]
        first_effect = min(exposures, default=0)
        first_hit = next((k * 150 for k, hit in enumerate(flags) if hit), None)
        consistent = first_hit is not None and 0 < first_effect <= first_hit
        first = sum(f["effect"] == i for f in frames[:300])
        after = sum(f["effect"] == i for f in frames[301:])
        old = i not in late and first > 0 and not flags[0] and flags[2]
        kept = bool(old and flags[3] and flags[4])
        apparent = i in late and not any(flags[:3]) and flags[4]
        fresh = bool(apparent and after > 0)
        counts["acquired"] += int(old)
        counts["retained"] += int(kept)
        counts["available"] += int(i in late and after > 0)
        counts["new"] += int(fresh)
        counts["apparent"] += int(apparent)
        counts["cut"] += responses["cut"][-1]
        counts["sham"] += responses["sham"][-1]
        tables["actions"].append(
            {
                **row,
                "channel": i,
                "late": int(i in late),
                "early_effects": first,
                "first_effect": first_effect,
                "first_hit": first_hit,
                "observed_before_hit": int(consistent),
                "at_boundary": int(frames[300]["effect"] == i),
                "sham_final": responses["sham"][-1],
                "cut_final": responses["cut"][-1],
                "late_effects": after,
                "before": flags[0],
                "at15": flags[1],
                "at30": flags[2],
                "at45": flags[3],
                "at60": flags[4],
                "old": int(old),
                "kept": int(kept),
                "new": int(fresh),
                "apparent": int(apparent),
            }
        )
    # A sham acquisition during continuing blockade counts against the open arm.
    result = int(counts["retained"] >= 2 and counts["apparent" if world == "blocked" else "new"] >= 1)
    row.update(counts, passed=result, at30=probes[2]["sha256"], end=probes[4]["sha256"])
    return row


def estimate(x):
    require(x.shape == (4, 3), "unpaired arms")
    a, b = indices(x.shape, 4000, 8540)
    lo, hi = np.quantile(x[a[:, :, None], b[:, None, :]].mean(axis=(1, 2)), [0.025, 0.975])
    return {"difference": float(x.mean()), "lo": float(lo), "hi": float(hi)}


def summarize(tables):
    gates = {}
    for group in ("one", "two"):
        passed = {}
        retained = {}
        for world in WORLDS:
            rs = [r for r in tables["cases"] if r["world"] == world and r["group"] == group]
            require(len(rs) == 12, "missing sessions")
            passed[world] = crossed(rs, lambda r: r["passed"])
            retained[world] = crossed(rs, lambda r: r["retained"] / 5)
            totals = {
                k: sum(r[k] for r in rs)
                for k in (
                    "acquired",
                    "retained",
                    "available",
                    "new",
                    "apparent",
                    "cut",
                    "sham",
                    "passed",
                )
            }
            tables["summary"].append(
                {
                    "group": group,
                    "world": world,
                    "sessions": len(rs),
                    "old_n": 60,
                    "late_n": 24,
                    **totals,
                }
            )
        accepted = passed["open"].mean() >= 0.5
        for arm in ("blocked", "frozen"):
            stats = estimate(passed["open"] - passed[arm])
            tables["effects"].append({"group": group, "target": "passed", "reference": arm, **stats})
            accepted = accepted and stats["difference"] >= 0.25 and stats["lo"] > 0
        tables["effects"].append(
            {
                "group": group,
                "target": "retained",
                "reference": "replace",
                **estimate(retained["open"] - retained["replace"]),
            }
        )
        gates[group] = bool(accepted)
    return gates


def analyze(raw, folder, repeat=None):
    tables = defaultdict(list)
    meta = lab.load(raw / "manifest.json")
    require(meta["jobs"] == list(design()), "design")
    costs = lab.load(raw / "resources.json")
    require(len(costs) == 24, "missing cost rows")
    if repeat:
        require(lab.load(repeat / "manifest.json")["jobs"] == meta["jobs"], "replica")
    for s in design():
        key = s["id"] + ".json.gz"
        archive = lab.load(raw / key)
        if repeat:
            require(archive == lab.load(repeat / key), "replay mismatch")
        require(s == archive["spec"], "wrong condition")
        history = archive["records"]
        for name, part in history.items():
            tables["runs"].append({**s, "segment": name, "digest": lab.digest(part)})
            for p in part["probes"]:
                tables["probes"].append({"id": s["id"], "segment": name, **p})
            for t in part["frames"]:
                tables["frames"].append({"id": s["id"], "segment": name, **t})
        cases = [assess(s, w, history, tables) for w in WORLDS]
        require(len({c["at30"] for c in cases[:3]}) == 1, "different pre-intervention states")
        tables["cases"].extend(cases)
    gates = summarize(tables)
    folder.mkdir(parents=True, exist_ok=True)
    for key, rs in tables.items():
        if key == "probes":
            lab.save(folder / "probes.json.gz", rs)
        else:
            write(folder / (key + (".csv.gz" if key in ("frames", "actions") else ".csv")), rs)
    lab.save(folder / "gates.json", gates)
    lab.save(folder / "manifest.json.gz", meta)
    write(folder / "resources.csv", costs)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("raw", type=Path)
    p.add_argument("folder", type=Path)
    p.add_argument("--repeat", type=Path)
    args = p.parse_args()
    analyze(args.raw, args.folder, args.repeat)
