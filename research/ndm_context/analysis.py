"""Reconstruct the physical raster from the actuator history, outside the agent."""

import argparse
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

from ndm_choice.analysis import check, interval
from neural_scaling import runner
from neural_scaling.fit_models import crossed
from selectivity.tables import write
from temporal_access.study import checksum

from .study import ARMS, HERE, LAB, design

PRIMARY = ("frozen", "random", "blind")
RESULTS = HERE / "results"


def validate(record):
    r, job = record["result"], record["job"]
    check(
        record["cost"]["exit"] == 0 and runner.digest(r) == record["sha"],
        "history hash or exit",
    )
    check(job == r["job"] and len(r["steps"]) == 720, "trial length or assignment")
    order = r["order"]
    check(sorted(order) == list(range(7)), "actuator permutation")
    sites = r["sites"]
    check(
        len(sites) == len(set(sites)) == 199 and all(i in range(256) for i in sites),
        "receptor layout",
    )
    gates = (order[:3], order[3:], order[2:5])
    effects = []
    bits = 0
    arm = job["arm"]
    for t, row in enumerate(r["steps"]):
        c, a, after, pixels, active, spikes, changes, growth, _, missing, novel, _ = row
        block = t // 20
        check(c == (1 if block % 2 else 2 if 12 <= block < 24 else 0), "cue order")
        check(a in range(-1, 7) and (arm != "random" or a >= 0), "motor")
        expected = 64 if not t else (128 if t % 20 == 0 else 0) + effects[-1]
        check(pixels == expected, "feedback latency")
        ok = int(a in gates[c])
        if ok:
            bits ^= 1 << a
        check(after == bits, "physical state")
        effects.append(ok)
        check(0 <= active <= min(256, spikes) and min(changes, growth) >= 0, "body")
        check(0 <= missing <= 1 and 0 <= novel <= 1 and not missing * novel, "residual")
        if arm in ("frozen", "random", "fixed"):
            check(not (changes or growth), "body changed")
        if arm in ("frozen", "random"):
            check(not (missing or novel), "frozen dendrite")
    check([x["at"] for x in r["snapshots"]] == [240, 480, 720], "snapshot clock")
    for x in r["snapshots"]:
        check(len(x["fields"]) == 7, "motor count")
        for pole in x["fields"]:
            maximum = 0 if arm in ("frozen", "random") else 1 if arm == "blind" else 16
            check(len(pole) <= maximum, "field limit")
            for _, f, l in pole:
                check(
                    0 <= f <= 1 and 0 <= l <= 1 and (arm != "fast" or not l),
                    "trace bounds",
                )
    expected = list(range(480, 720, 20)) if arm == "joint" else []
    check([x[0] for x in r["forks"]] == expected, "intervention set")
    return effects, gates


def measure(record):
    effects, gates = validate(record)
    r = record["result"]
    steps = r["steps"]
    late = steps[480:]
    issued = sum(row[1] >= 0 for row in late)
    check(issued > 0, "undefined per-command fraction")
    hits = sum(effects[480:])
    row = {
        **record["job"],
        "issued": issued,
        "hits": hits,
        "per_tick": hits / 240,
        "per_command": hits / issued,
        "early": sum(effects[:240]),
        "middle": sum(effects[240:480]),
        "hits_a": sum(effects[t] for t in range(480, 720) if steps[t][0] == 0),
        "hits_b": sum(effects[t] for t in range(480, 720) if steps[t][0] == 1),
        "initial4": sum(effects[:4]),
        "return4": sum(effects[480:484]),
        "return1": effects[480],
        "switches": sum(effects[480::20]),
        "repeated_ineffective": sum(
            steps[t][1] >= 0
            and steps[t][1] == steps[t - 1][1]
            and not effects[t - 1]
            and not effects[t]
            for t in range(481, 720)
        ),
        "pairs": len({(c, a) for c, a, *_ in late if a in gates[c]}),
        "states": len({(c, bits) for c, _, bits, *_ in late}),
        "silent": sum(x[4] == 0 for x in steps),
        "saturated": sum(x[4] * 10 >= 2304 for x in steps),
        "changes": sum(x[6] for x in steps),
        "growth": sum(x[7] for x in steps),
        "fields": sum(map(len, r["snapshots"][-1]["fields"])),
    }
    forks = []
    for t, state, other, spike_hash in r["forks"]:
        c, a = steps[t][:2]
        check(other in range(-1, 7), "invalid fork")
        forks.append(
            {
                **record["job"],
                "tick": t + 1,
                "cue": c,
                "initial_hash": state,
                "observed": a,
                "alternate": other,
                "changed": int(a != other),
                "intact_hit": effects[t],
                "alternate_hit": int(other in gates[c]),
                "different_spikes": int(steps[t][8] != spike_hash),
            }
        )
    if forks:
        row["switch_gain"] = sum(
            x["intact_hit"] - x["alternate_hit"] for x in forks
        ) / len(forks)
    return row, forks


def analyze(root):
    meta = runner.load(root / "manifest.json.gz")
    records = runner.load(root / "trials.json.gz")
    check(
        meta["jobs"] == [x["job"] for x in records] == list(design()),
        "unbalanced trials",
    )
    for key, sha in meta["source"].items():
        check(checksum(LAB.parents[1] / key) == sha, "source differs: " + key)
    groups = defaultdict(list)
    sessions, summary, comparisons, interventions, gates = [], [], [], [], []
    layouts = {}
    for record in records:
        session, forks = measure(record)
        r = record["result"]
        layout = (r["sites"], r["order"])
        check(
            layouts.setdefault(session["family"], layout) == layout, "layout mismatch"
        )
        series = session["seed"] // 100 % 10
        groups[series, session["arm"]].append(session)
        sessions.append({"series": series, **session, **record["cost"]})
        interventions.extend({"series": series, **item} for item in forks)
    check(len(set(map(str, layouts.values()))) == 6, "duplicate layout")
    for s in (1, 2):
        for arm in ARMS:
            rows = groups[s, arm]
            totals = {
                k: sum(r[k] for r in rows)
                for k in rows[0]
                if k
                not in (
                    "seed",
                    "family",
                    "arm",
                    "per_tick",
                    "per_command",
                    "switch_gain",
                )
            }
            summary.append(
                {
                    "series": s,
                    "arm": arm,
                    "n": len(rows),
                    "ticks": 240 * len(rows),
                    **totals,
                }
            )
        joint = groups[s, "joint"]
        activity = min(x["issued"] for x in joint) >= 228
        passed = True
        for arm in ARMS[1:]:
            for metric in (
                "per_tick",
                "per_command",
                "hits_a",
                "hits_b",
                "return4",
                "states",
                "pairs",
                "repeated_ineffective",
            ):
                scale = {"hits_a": 120, "hits_b": 120, "return4": 4}.get(metric, 1)
                a, b = (
                    crossed(groups[s, k], lambda x, m=metric, d=scale: x[m] / d)
                    for k in ("joint", arm)
                )
                ci = interval(a - b)
                comparisons.append(
                    {"series": s, "control": arm, "metric": metric, **ci}
                )
                if arm in PRIMARY:
                    if metric in ("per_tick", "per_command"):
                        passed &= ci["mean"] >= 0.05 and ci["low"] > 0
                    if metric in ("hits_a", "hits_b"):
                        passed &= ci["mean"] > 0
        comparisons.append(
            {
                "series": s,
                "control": "swap",
                "metric": "switch_gain",
                **interval(crossed(joint, lambda x: x["switch_gain"])),
            }
        )
        gates.append(
            {
                "series": s,
                "activity": activity,
                "selection": passed,
                "passed": activity and passed,
            }
        )
    return {
        "sessions": sessions,
        "summary": summary,
        "effects": comparisons,
        "interventions": interventions,
        "gates": gates,
    }


def verify(root, publish=False):
    data = analyze(root)
    with TemporaryDirectory() as tmp:
        for name, rows in data.items():
            dest = root / (name + ".csv")
            if publish:
                check(not dest.exists(), "refusing overwrite")
                write(dest, rows)
            scratch = Path(tmp) / dest.name
            write(scratch, rows)
            check(scratch.read_bytes() == dest.read_bytes(), "table differs: " + name)
    print(
        len(data["sessions"]),
        "histories",
        len(data["interventions"]),
        "interventions",
        data["gates"],
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--publish", action="store_true")
    p.add_argument("--repeat", type=Path)
    args = p.parse_args()
    verify(RESULTS, args.publish)
    if args.repeat:
        analyze(args.repeat)
        first, second = [
            runner.load(root / "trials.json.gz") for root in (RESULTS, args.repeat)
        ]
        check(
            all(x["result"] == y["result"] for x, y in zip(first, second, strict=True)),
            "native replay",
        )
        print(
            len(first),
            "identical native histories including all spike and state hashes",
        )
