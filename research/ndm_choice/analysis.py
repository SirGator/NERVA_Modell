"""Recompute the preregistered LR-0086 gates from native, completed histories."""

import argparse
from collections import defaultdict
from pathlib import Path
from statistics import median

import numpy as np

from ndm0.endpoints import motor
from neural_scaling import runner
from neural_scaling.fit_models import crossed, indices
from selectivity.tables import write

from .study import ARMS, HERE, design


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def effect_at(step, action, family):
    offset = (action - family) % 7
    if (201 <= step <= 400 and offset < 2) or (401 <= step <= 600 and 2 <= offset < 4):
        return -1
    return action


def validate(record):
    r, job = record["result"], record["job"]
    check(
        record["cost"]["exit"] == 0 and runner.digest(r) == record["sha"],
        "failed trial or hash",
    )
    check(job == r["job"] and len(r["steps"]) == 600, "configuration")
    check([p["sec"] for p in r["probes"]] == [0, 20, 40, 60], "probe clock")
    check(
        len(r["ports"]) == 7
        and all(len(p) == 16 for p in r["ports"])
        and len(set().union(*r["ports"])) == 112,
        "not seven disjoint effects",
    )
    previous, state = -1, 0
    for step, row in enumerate(r["steps"], 1):
        (
            action,
            effect,
            bits,
            pixels,
            active,
            spikes,
            changes,
            growth,
            _,
            missing,
            novel,
            _,
        ) = row
        check(
            action in range(-1, 7)
            and effect == effect_at(step, previous, job["family"]),
            "lag",
        )
        if effect >= 0:
            state ^= 1 << effect
        check(state == bits and pixels == (16 if effect >= 0 else 0), "physical effect")
        check(
            0 <= active <= min(256, spikes) and changes >= 0 and growth >= 0, "activity"
        )
        check(0 <= missing <= 242 and 0 <= novel <= 242, "contact sums")
        if job["arm"] in ("frozen", "random"):
            check(not (changes or growth or missing), "frozen change")
        previous = action
    return r


def memory(r):
    ports = list(map(set, r["ports"]))
    acquired = retained = 0
    for i in range(7):

        def hit(p, i=i):
            return (
                motor(set(p["motor"][i]), ports, i)[2]
                and not motor(set(p["cut"][i]), ports, i)[2]
            )

        before, first, second, last = map(hit, r["probes"])
        early = not before and first and any(row[1] == i for row in r["steps"][:200])
        acquired += int(early)
        retained += int(early and second and last)
    return acquired, retained


def recovery(executed, effects):
    """Stop at a change of environment. A wait or the same command is not recovery."""
    lags, censored = [], 0
    for start in range(200, 600, 200):
        for i in range(start, start + 200):
            if executed[i] < 0 or effects[i] >= 0:
                continue
            for j in range(i + 1, start + 200):
                if effects[j] >= 0 and effects[j] != executed[i]:
                    lags.append(j - i)
                    break
            else:
                censored += 1
    return lags, censored


def session(r):
    rows, job = r["steps"], r["job"]
    executed = [-1] + [t[0] for t in rows[:-1]]
    effects = [t[1] for t in rows]
    active = sum(x >= 0 for x in executed[200:])
    lags, censored = recovery(executed, effects)
    blocked = active - sum(x >= 0 for x in effects[200:])
    check(len(lags) + censored == blocked, "recovery denominator")
    acquired, kept = memory(r)
    counts = [len({t[2] for t in rows[i : i + 200]}) for i in (0, 200, 400)]
    return dict(
        **job,
        issued=active,
        blocked=blocked,
        per_tick=blocked / 400,
        per_action=blocked / active if active else None,
        recovered=len(lags),
        recovery_ticks=sum(lags),
        censored=censored,
        observed_median=median(lags) if lags else None,
        repeated=sum(
            a >= 0 and a == b for a, b in zip(executed[200:], executed[199:-1])
        ),
        reopened=len(
            {e for e in effects[400:] if e >= 0 and (e - job["family"]) % 7 < 2}
        ),
        free_states=counts[0],
        first_states=counts[1],
        second_states=counts[2],
        acquired=acquired,
        retained=kept,
        silent=sum(t[4] == 0 for t in rows),
        saturated=sum(t[4] * 10 >= 9 * 256 for t in rows),
        growth=sum(t[7] for t in rows),
        changes=sum(t[6] for t in rows),
    )


def forks(r):
    expected = [n for n in range(100, 600, 10) if r["steps"][n - 1][0] >= 0]
    check([f["at"] for f in r["interventions"]] == expected, "missing forks")
    cases = []
    for f in r["interventions"]:
        step = f["at"]
        previous = f["previous"]
        check(
            previous == r["steps"][step - 1][0] and len(f["replies"]) == 9,
            "fork boundary",
        )
        cases.append({})
        for index, (tag, effect) in enumerate(
            zip(("same", "absent", "other"), (previous, -1, (previous + 1) % 7))
        ):
            values = f["replies"][3 * index : 3 * index + 3]
            check(
                [v["gate"] for v in values] == ["intact", "zero", "rotate"],
                "intervention",
            )
            check(all(v["effect"] == effect for v in values), "feedback")
            a, z, p = [v["choice"] for v in values]
            if effect == r["steps"][step][1]:
                check(
                    a == r["steps"][step][0]
                    and values[0]["hash"] == r["steps"][step][8],
                    "intact fork differs from real continuation",
                )
            cases[-1][tag] = (
                int(a == previous),
                int(z == previous),
                int(p == previous),
                int(a != z),
                int(a != p),
                int(a < 0),
                a,
            )
    for tag in ("same", "absent", "other"):
        yield dict(
            **r["job"],
            feedback=tag,
            trials=len(cases),
            **{
                key: sum(v[tag][i] for v in cases)
                for i, key in enumerate(
                    (
                        "repeat",
                        "repeat_zero",
                        "repeat_rotate",
                        "diff_zero",
                        "diff_rotate",
                        "wait",
                    )
                )
            },
            diff_expected=sum(v[tag][-1] != v["same"][-1] for v in cases),
        )


def interval(matrix):
    i, j = indices(matrix.shape, 10000, seed=8606)
    resampled = matrix[i[:, :, None], j[:, None, :]].mean(axis=(1, 2))
    return {
        "mean": float(matrix.mean()),
        "low": float(np.quantile(resampled, 0.025)),
        "high": float(np.quantile(resampled, 0.975)),
    }


def analyze(root):
    manifest = runner.load(root / "manifest.json.gz")
    records = runner.load(root / "trials.json.gz")
    check(
        manifest["jobs"] == [r["job"] for r in records] == list(design()),
        "unbalanced protocol",
    )
    matrices = defaultdict(list)
    sessions, summary, comparisons, interventions, gates = [], [], [], [], []
    for record in records:
        r = validate(record)
        row = session(r)
        s = row["seed"] // 100 % 10
        matrices[s, row["arm"]].append(row)
        sessions.append(dict(series=s, **row))
        if row["arm"] == "joint":
            interventions.extend(dict(series=s, **f) for f in forks(r))
    for s in [1, 2]:
        means = {}
        for arm in ARMS:
            rows = matrices[s, arm]
            totals = {
                k: sum(r[k] for r in rows)
                for k in (
                    "blocked",
                    "issued",
                    "repeated",
                    "recovered",
                    "recovery_ticks",
                    "censored",
                    "reopened",
                    "acquired",
                    "retained",
                    "free_states",
                    "first_states",
                    "second_states",
                    "silent",
                    "saturated",
                    "growth",
                    "changes",
                )
            }
            summary.append(
                dict(series=s, arm=arm, n=len(rows), ticks=len(rows) * 400, **totals)
            )
            means[arm] = totals
        a, b = means["joint"], means["adapt"]
        memory_ok = (
            a["acquired"]
            and b["acquired"]
            and (a["retained"] / a["acquired"] >= b["retained"] / b["acquired"] - 0.05)
        )
        activity_ok = min(r["issued"] for r in matrices[s, "joint"]) >= 360
        passed = True
        for other in ARMS[1:]:
            for measure in ("per_tick", "per_action", "free_states"):
                vals = [
                    crossed(matrices[s, k], lambda r, measure=measure: r[measure])
                    for k in ("joint", other)
                ]
                estimate = interval(vals[0] - vals[1])
                comparisons.append(
                    dict(series=s, control=other, metric=measure, **estimate)
                )
                if other in ("adapt", "frozen", "random") and measure != "free_states":
                    passed &= (
                        estimate["mean"] < 0
                        if measure == "per_action"
                        else estimate["mean"] <= -0.03 and estimate["high"] < 0
                    )
        gates.append(
            {
                "series": s,
                "blockade": passed,
                "activity": activity_ok,
                "retention": bool(memory_ok)
                if a["acquired"] and b["acquired"]
                else None,
                "passed": bool(passed and activity_ok and memory_ok),
            }
        )
    return {
        "sessions": sessions,
        "summary": summary,
        "effects": comparisons,
        "forks": interventions,
        "gates": gates,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path, nargs="?", default=HERE / "results")
    parser.add_argument("--record", action="store_true")
    parser.add_argument("--repeat", type=Path)
    args = parser.parse_args()
    tables = analyze(args.folder)
    if args.repeat:
        check(analyze(args.repeat) == tables, "summary replay")
        for a, b in zip(
            *(runner.load(p / "trials.json.gz") for p in [args.folder, args.repeat]),
            strict=True,
        ):
            check(a["result"] == b["result"], "native replay")
    from tempfile import TemporaryDirectory

    with TemporaryDirectory() as work:
        for name, rows in tables.items():
            dest = args.folder / (name + ".csv")
            temp = Path(work) / dest.name
            write(temp, rows)
            if args.record:
                dest.write_bytes(temp.read_bytes())
            check(dest.read_bytes() == temp.read_bytes(), name)
    print("Validated", len(tables["sessions"]), "histories", tables["gates"])


if __name__ == "__main__":
    main()
