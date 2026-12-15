"""Recompute all eligibility and prediction outcomes from uncued Rust probes."""

import argparse
from collections import defaultdict
from pathlib import Path

from fixed_vision.analysis import require, separate
from fixed_vision.effects import interval
from neural_scaling import runner as lab
from neural_scaling.fit_models import crossed
from selectivity.tables import write

from .design import designs
from .study import sessions

VIEWS = ("base", "shift", "two")


def readout(spec, result):
    n = spec["n"]
    boundary = 128 + spec["integration"]
    sites = result["anatomy"]["sites"]
    contacts = result["anatomy"]["edges"]
    require(len(sites) == n and len(contacts) == 8 * n and len(result["rows"]) == 6, "dimensions")
    seen = set()
    for index, (pre, post, delay) in enumerate(contacts):
        require(
            post == index // 8 and 0 <= pre < n and pre != post and (pre, post) not in seen,
            "invalid topology",
        )
        seen.add((pre, post))
        if post < 64 or index % 8 >= 6:
            continue
        if post < 128:
            require(
                (128 <= pre < boundary if index % 8 < 3 else boundary <= pre < n), "comparison bias"
            )
        elif post < boundary or index % 8 < 2:
            require(pre < 64, "drive bias")
        else:
            require(128 <= pre < boundary, "secondary bias")
    records = []
    codes = []
    for index, row in enumerate(result["rows"]):
        spikes = row["spikes"]
        stats = row["stats"]
        require(
            stats["spikes"] == len(spikes)
            and not any(
                stats[k]
                for k in (
                    "weight_changes",
                    "born",
                    "removed",
                    "formed",
                    "pruned",
                    "moved",
                    "delay_changes",
                )
            ),
            "unexpected change",
        )
        require(all(1000 <= t <= 32000 and 0 <= i < n for t, i in spikes), "clock")
        record = {
            "id": spec["id"],
            "view": VIEWS[index // 2],
            "side": index % 2,
            "spikes": len(spikes),
            "arrivals": stats["arrivals"],
            "demand": stats["demand"],
        }
        for layer, lo, hi in (
            ("S", 0, 64),
            ("C", 64, 128),
            ("I", 128, boundary),
            ("T", boundary, n),
        ):
            events = [(t, i - lo) for t, i in spikes if lo <= i < hi]
            active = len({i for t, i in events})
            code = 0
            for t, i in events:
                code |= 1 << (min(7, t // 4000) * (hi - lo) + i)
            if layer == "C":
                codes.append(code)
            record[layer + "_code"] = format(code, "x")
            record[layer + "_active"] = active
            record[layer + "_first"] = min((t for t, i in events), default=None)
            record[layer + "_over"] = int(active * 10 >= 9 * (hi - lo))
        records.append(record)
    counts = {}
    for layer in ("C", "T"):
        counts[layer + "_received"] = sum(int(x[layer + "_active"] > 0) for x in records[:2])
        counts[layer + "_saturated"] = sum(x[layer + "_over"] for x in records[4:])
    for i, view in enumerate(VIEWS):
        measured = separate(codes[:2], codes[i * 2 : i * 2 + 2])
        counts[view] = measured["passed"]
        counts[view + "_collision"] = measured["collision"]
    return counts, records


def tabulate(grouped):
    summary, effects, gates = [], [], []
    for shape in designs():
        n, t = shape["n"], shape["relay"]
        block = grouped[n, t]
        require(len(block) == 36, "missing sessions")
        total = {
            k: sum(r[k] for r in block)
            for k in (
                "C_received",
                "T_received",
                "C_saturated",
                "T_saturated",
                "base",
                "shift",
                "two",
                "base_collision",
                "shift_collision",
                "two_collision",
            )
        }
        received = all(
            total[p + "_received"] >= 36 and total[p + "_saturated"] <= 7 for p in ("C", "T")
        )
        functional = received and total["base"] >= 18 and total["two"] >= 4
        summary.append(
            dict(
                **shape,
                contacts=8 * n,
                pairs=36,
                images=72,
                **total,
                received=int(received),
                function=int(functional),
            )
        )
        for key in (
            "C_received",
            "T_received",
            "C_saturated",
            "T_saturated",
            "base",
            "shift",
            "two",
        ):
            den = 2 if key[0] in "CT" else 1

            def values(rows, key=key, den=den):
                return crossed(rows, lambda trial: trial[key] / den)

            effects.append(
                dict(
                    n=n,
                    relay=t,
                    metric=key,
                    control=32,
                    **interval(values(block) - values(grouped[n, 32])),
                )
            )
    for alpha in (0.0, 0.5, 1.0, 1.5):
        cases = [r for r in summary if str(alpha) in r["exponent"].split("|")]
        require(len(cases) == 3, "incomplete predictions")
        gates.append(
            {
                "alpha": alpha,
                "anchor": cases[0]["relay"],
                "middle": cases[1]["relay"],
                "larger": cases[2]["relay"],
                "receiving_sizes": sum(x["received"] for x in cases),
                "functional_sizes": sum(x["function"] for x in cases),
                "all_receiving": int(all(x["received"] for x in cases)),
                "all_functional": int(all(x["function"] for x in cases)),
            }
        )
    return summary, effects, gates


def analyze(folder, out):
    out.mkdir(exist_ok=True, parents=True)
    require(not lab.load(folder / "failures.json"), "failed trial")
    grouped = defaultdict(list)
    cases, windows, costs = [], [], []
    positions, graphs, currents = {}, {}, {}
    for spec in sessions():
        item = lab.load(folder / (spec["id"] + ".json.gz"))
        result = item["result"]
        require(
            item["spec"] == spec and lab.digest(result) == item["output_sha"], "unmatched result"
        )
        scores, records = readout(spec, result)
        key = spec["n"], spec["seed"]
        sites = lab.digest(result["anatomy"]["sites"])
        graph = lab.digest(result["anatomy"])
        source = item["current_sha"]
        require(
            sites == positions.setdefault(key, sites)
            and graph == graphs.setdefault((*key, spec["relay"]), graph)
            and source == currents.setdefault((spec["seed"], spec["family"]), source),
            "uncoupled",
        )
        row = dict(
            **spec,
            **scores,
            graph=graph,
            sites=sites,
            current=source,
            request_sha=item["request_sha"],
            output_sha=item["output_sha"],
        )
        grouped[spec["n"], spec["relay"]].append(row)
        cases.append(row)
        windows.extend(records)
        costs.append(dict(id=spec["id"], **item["cost"]))
    summary, effects, gates = tabulate(grouped)
    for name, rows in (
        ("runs.csv.gz", cases),
        ("windows.csv.gz", windows),
        ("costs.csv.gz", costs),
        ("summary.csv", summary),
        ("effects.csv", effects),
        ("gates.csv", gates),
    ):
        write(out / name, rows)
    lab.save(out / "manifest.json.gz", lab.load(folder / "manifest.json.gz"))
    print(len(cases), "sessions", len(windows), "observations", len(summary), "shapes")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("output", type=Path)
    opts = p.parse_args()
    analyze(opts.folder, opts.output)
