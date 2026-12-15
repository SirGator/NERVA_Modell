"""External diagnostics of recall forks. No data are returned to Rust."""

import argparse
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from aesm_paths.analyze import table
from neural_scaling import runner as lab
from neural_scaling.fit_models import crossed, indices
from separation.analysis import identities, mask, overlap, require

from .study import design

SECOND = [f"b{i}" for i in range(1, 16)] + ["post"]
STAGES = ["pre", "early", "rest", *SECOND, "quiet", "interference", "omit"]
TIMES = [0, 16, 18, *range(19, 35), 42, 50, 50]


def survival(rows, key, initial, h, scope):
    """Classify each ID exactly once, at its first departure from A-only."""
    remaining, returned = initial, 0
    totals = Counter()
    for i, stage in enumerate(SECOND, 1):
        a, b = h[stage]
        lost = {
            "shared": remaining & a & b,
            "silent": remaining & ~(a | b),
            "opposite": remaining & b & ~a,
        }
        returned |= (initial & ~remaining) & a & ~b
        remaining &= a & ~b
        totals.update({k: v.bit_count() for k, v in lost.items()})
        rows.append(
            dict(
                **key,
                scope=scope,
                window=i,
                initial=hex(initial),
                **{k: hex(v) for k, v in lost.items()},
                remaining=hex(remaining),
                returned=hex(returned),
            )
        )
    require(initial.bit_count() == sum(totals.values()) + remaining.bit_count(), "loss accounting")
    return dict(**totals, remaining=remaining.bit_count(), returned=returned.bit_count()), remaining


def acute(a, b):
    x, y = overlap(*a), overlap(*b)
    added = [v & ~u for u, v in zip(a, b)]
    lost = [u & ~v for u, v in zip(a, b)]
    subset = not any(added)
    valid = bool(x["valid"] and y["valid"])
    du, di = (x[k] - y[k] for k in ("union", "intersection"))
    balance = di * x["union"] - du * x["intersection"]
    if valid and subset:
        require(balance == y["exclusive"] * x["union"] - x["exclusive"] * y["union"], "balance")
    return {
        "added_a": added[0].bit_count(),
        "added_b": added[1].bit_count(),
        "lost_a": lost[0].bit_count(),
        "lost_b": lost[1].bit_count(),
        "valid": int(valid),
        "subset": int(subset),
        "di": di,
        "du": du,
        "balance": balance,
        "delta_s": y["separation"] - x["separation"],
    }


def check_graph(x, job):
    original, final = x["start"], x["end"]
    require(original["sites"] == final["sites"] and len(original["sites"]) == 256, "sites")
    inhib = {i for i, *_, neg in original["sites"] if neg}
    chosen = set(x["selected"])
    require(
        len(chosen) == len(x["selected"]) > 0 and len(original["contacts"]) == 2048, "contact count"
    )
    local = set()
    for edge, e in zip(original["contacts"], final["contacts"], strict=True):
        i, p, q, w, _, dist = edge
        require(edge[:3] + edge[4:] == e[:3] + e[4:], "anatomy")
        if i in chosen:
            require(p in inhib, "polarity")
        if p in inhib:
            target = 0.84 if i in chosen and job["boosted"] else 0.48
            require(abs(w - target) < 1e-6 and w == e[3], "inhibitory weight")
            if p not in job["ports"] and q not in job["ports"] and dist <= 0.9:
                local.add(i)
    require(len(chosen) == len(local) and len(local & chosen) == x["local_overlap"], "local count")
    require(job["random_order"] or chosen == local, "local selection")
    require(job["plastic"] or original == final, "frozen")


def sessions(folder, tables):
    manifest = lab.load(folder / "manifest.json.gz")
    require(not lab.load(folder / "failures.json") and manifest["jobs"] == dict(design()), "design")
    baseline = {}
    prefixes = {}
    for name, job in design():
        r = lab.load(folder / (name + ".json.gz"))
        x = r["result"]
        require(job == r["job"] and lab.digest(x) == r["output_sha"], "record")
        check_graph(x, job)
        series, seed, family, control, train = name.split("-")
        base = {
            "series": series,
            "seed": int(seed),
            "family": int(family),
            "control": control,
            "train": int(train),
        }
        ports = set(job["ports"])
        tables["resources"].append(dict(**base, **r["cost"]))
        require(len(x["train"]) == 50, "timeline")
        for i, e in enumerate(x["train"], 1):
            require(job["plastic"] or e["changes"] == 0, "frozen events")
            tables["windows"].append(
                dict(
                    **base,
                    window=i,
                    spikes=len(e["spikes"]),
                    changes=e["changes"],
                    arrivals=e["arrivals"],
                )
            )
        history = [{}, {}]
        for stage, t, probe in zip(STAGES, TIMES, x["probes"], strict=True):
            require(probe["at"] == 32000 * t and len(probe["groups"]) == 2, "probe time")
            for j, pair in enumerate(probe["groups"]):
                require(len(pair) == 2 and not any(e["changes"] for e in pair), "probe edits")
                m = tuple(mask(k for _, k in e["spikes"] if k not in ports) for e in pair)
                history[j][stage] = m
                tables["probes"].append(
                    dict(
                        **base,
                        recall=j,
                        stage=stage,
                        at=probe["at"],
                        pending_edges=probe["pending_edges"],
                        **overlap(*m),
                        spikes_a=len(pair[0]["spikes"]),
                        spikes_b=len(pair[1]["spikes"]),
                    )
                )
            tables["acute"].append(
                dict(**base, stage=stage, **acute(history[0][stage], history[1][stage]))
            )
        if control in ("ab", "aa"):
            prefix = lab.digest([x["start"], x["train"][:18], x["probes"][:3]])
            if control == "ab":
                prefixes[seed, family, train] = prefix
            else:
                require(prefixes[seed, family, train] == prefix, "A/A pre-B state observations")
        if train == "0" and control in ("ab", "random"):
            digest = lab.digest(
                [x["start"], x["end"], x["train"], [p["groups"][0] for p in x["probes"]]]
            )
            if control == "ab":
                baseline[seed, family] = digest
            else:
                require(baseline[seed, family] == digest, "random 00 identity")
        ids = list(map(identities, history))
        common = ids[0]["new_a"] & ids[1]["new_a"]
        for j, (h, selected) in enumerate(zip(history, ids)):
            key = dict(**base, recall=j)
            loss, survivors = survival(tables["losses"], key, selected["new_a"], h, "own")
            matched, _ = survival(tables["losses"], key, common, h, "common")
            continuous = survivors & selected["robust_a"]
            stable = selected["robust_b"]
            first = None
            for i, stage in reversed(list(enumerate(SECOND, 1))):
                a, b = h[stage]
                stable &= b & ~a
                if continuous and stable:
                    first = i
            scores = [
                overlap(*h[k])["separation"]
                for k in ("pre", "rest", "post", "interference", "omit")
            ]
            tables["identities"].append(
                dict(
                    **key,
                    **{k: hex(v) for k, v in selected.items()},
                    common=hex(common),
                    continuous=hex(continuous),
                )
            )
            counts = {k: v.bit_count() for k, v in selected.items()}
            tables["runs"].append(
                dict(
                    **key,
                    selected=len(x["selected"]),
                    local_overlap=x["local_overlap"],
                    **counts,
                    **loss,
                    common=common.bit_count(),
                    **{"common_" + k: v for k, v in matched.items()},
                    continuous=continuous.bit_count(),
                    robust_joint=int(bool(counts["robust_a"] and counts["robust_b"])),
                    first=first,
                    **{f"by{i}": int(first is not None and first <= i) for i in (4, 8, 12, 16)},
                    pre_s=scores[0],
                    rest_s=scores[1],
                    post_s=scores[2],
                    s=scores[3],
                    omit_s=scores[4],
                    gain=scores[3] - scores[0],
                    output_sha=r["output_sha"],
                )
            )


def estimate(rows):
    a, b = indices((8, 4), 4000, 80129)
    values = {}
    for k in (
        "pre_s",
        "rest_s",
        "post_s",
        "s",
        "omit_s",
        "gain",
        "new_a",
        "robust_a",
        "new_b",
        "robust_b",
        "robust_joint",
        "continuous",
        "by4",
        "by8",
        "by12",
        "by16",
    ):
        m = crossed(rows, lambda r, name=k: r[name])
        require(m.shape == (8, 4), "cross")
        values[k] = np.r_[m.mean(), m[a[:, :, None], b[:, None, :]].mean(axis=(1, 2))]
    den = values["new_a"]
    values["retention"] = np.divide(
        values["robust_a"], den, where=den > 0, out=np.full_like(den, np.nan)
    )
    return values


def summarize(rows, dest):
    groups = defaultdict(list)
    for r in rows:
        groups[r["series"], r["control"] + str(r["train"]) + str(r["recall"])].append(r)
    estimates, summary, effects = {}, {}, []
    for key, group in groups.items():
        series, arm = key
        val = estimates[key] = estimate(group)
        totals = {
            k: sum(r[k] for r in group)
            for k in group[0]
            if k not in ("seed", "family", "train", "recall")
            and isinstance(group[0][k], int)
            and k != "first"
        }
        summary[key] = dict(
            series=series,
            arm=arm,
            n=len(group),
            **totals,
            **{k: v[0] for k, v in val.items() if k not in totals},
        )
    for series in ("one", "two"):
        for terms in (
            ("ab01", "ab00"),
            ("ab10", "ab00"),
            ("ab11", "ab10"),
            ("ab11", "ab01"),
            ("ab11", "ab10", "ab01", "ab00"),
            ("ab01", "aa01"),
            ("ab01", "random01"),
            ("ab01", "frozen01"),
        ):
            pairs = [estimates[series, t] for t in terms]
            for metric in pairs[0]:
                z = sum(coef * p[metric] for coef, p in zip([1, -1, -1, 1], pairs))
                valid = z[1:][np.isfinite(z[1:])]
                lo, hi = np.quantile(valid, [0.025, 0.975]) if valid.size else (None, None)
                effects.append(
                    {
                        "series": series,
                        "contrast": "interaction" if len(terms) > 2 else "-".join(terms),
                        "metric": metric,
                        "estimate": z[0],
                        "low": lo,
                        "high": hi,
                        "undefined": 4000 - valid.size,
                    }
                )
    table(dest / "summary.csv", list(summary.values()))
    table(dest / "effects.csv", effects)
    checks = []
    for series in ("one", "two"):
        result = {(r["contrast"], r["metric"]): r for r in effects if r["series"] == series}
        primary = "ab01-ab00"
        score = result[primary, "s"]
        criteria = dict(
            separation=score["estimate"] >= 0.03 and score["low"] > 0,
            gain=result[primary, "gain"]["low"] > 0,
            retention=result[primary, "retention"]["low"] >= -0.05,
            joint=result[primary, "robust_joint"]["estimate"] >= 0,
            **{
                arm: result["ab01-" + arm + "01", "robust_joint"]["low"] > 0
                for arm in ("aa", "random", "frozen")
            },
        )
        checks.append(dict(series=series, **criteria, passed=all(criteria.values())))
    table(dest / "gates.csv", checks)


def diagnose(tables, dest):
    """Descriptive counts. An ID is unique only within its trajectory."""
    counts = defaultdict(Counter)
    for r in tables["acute"]:
        if r["stage"] != "interference":
            continue
        key = (r["series"], r["control"], r["train"])
        row = counts[key]
        row.update(
            {
                k: r[k]
                for k in ("added_a", "added_b", "lost_a", "lost_b", "valid", "subset", "di", "du")
            }
        )
        row.update(
            sessions=1,
            better=int(r["delta_s"] > 0),
            worse=int(r["delta_s"] < 0),
            subset_better=int(r["subset"] and r["delta_s"] > 0),
            subset_worse=int(r["subset"] and r["delta_s"] < 0),
        )
    table(
        dest / "switch.csv",
        [dict(series=s, control=c, train=t, **v) for (s, c, t), v in counts.items()],
    )

    loss = defaultdict(Counter)
    for r in tables["losses"]:
        key = (r["series"], r["control"], r["train"], r["recall"], r["scope"], r["window"])
        loss[key].update(
            {
                k: int(r[k], 16).bit_count()
                for k in ("initial", "shared", "silent", "opposite", "remaining", "returned")
            }
        )
    table(
        dest / "course.csv",
        [
            dict(series=s, control=c, train=t, recall=j, scope=k, window=i, **v)
            for (s, c, t, j, k, i), v in loss.items()
        ],
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("raw", type=Path)
    p.add_argument("results", type=Path)
    args = p.parse_args()
    args.results.mkdir(parents=True, exist_ok=True)
    tables = defaultdict(list)
    sessions(args.raw, tables)
    for name, rows in tables.items():
        table(args.results / (name + ".csv.gz"), rows)
    summarize(tables["runs"], args.results)
    diagnose(tables, args.results)
    print({name: len(rows) for name, rows in tables.items()})
