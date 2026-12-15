"""Exploratory C control and independent test of interrupted exposure."""

import argparse
from collections import defaultdict
from pathlib import Path

from neural_scaling import runner as lab
from neural_scaling.fit_models import crossed, indices
from selectivity.tables import write

from .analysis import read, require
from .effects import B, interval, paired_grid, resample, summarize
from .study import request


def c_effect(rows, key):
    matrix = crossed(rows, lambda r: float(r[key]))
    a, b = indices(matrix.shape, B, 7909)
    import numpy as np

    return np.r_[matrix.mean(), matrix[a[:, :, None], b[:, None, :]].mean(axis=(1, 2))]


def equal_past(raw, abc, aba):
    def prefix(row):
        data = lab.load(raw / row["group"] / (row["id"] + ".json.gz"))
        job, labels = request(data["spec"])
        end = labels.index(("learn_c", "train"))
        return lab.digest([job["setup"], job["frames"][:end], data["result"]["events"][:end]])

    for a, b in zip(abc, aba, strict=True):
        require(
            (a["seed"], a["family"]) == (b["seed"], b["family"]) and prefix(a) == prefix(b),
            "C control prehistory differs",
        )


def evaluate(raw, results):
    folder = results / "checks"
    effects, summary, gates, strict = [], [], {}, []
    for i, main in enumerate(("one", "two"), 1):
        previous = paired_grid(results, main)
        empty = defaultdict(set)
        for probe in read(results / main / "probes.csv.gz"):
            if probe["stage"] not in ("before_c", "after_c", "after_ab") and probe["valid"] == "0":
                empty[probe["id"]].add(probe["stage"])
        for key, rows in previous.items():
            n, k, arm = key
            strict.append(
                dict(
                    series=main,
                    n=n,
                    common=k,
                    arm=arm,
                    all_valid=sum(r["id"] not in empty for r in rows),
                    strict_joint=sum(int(r["robust_joint"]) for r in rows if r["id"] not in empty),
                    **interval(resample(rows)["gain"]),
                )
            )
        group = "aba" + str(i)
        for key, rows in paired_grid(folder, group).items():
            summary.append(summarize(group, key, rows))
            source = "fixed" if key[2] == "aba" else "lateral"
            abc = previous[256, 0, source]
            equal_past(raw, abc, rows)
            for metric in (
                "new_c",
                "distinct_c",
                "joint_new_c",
                "joint_distinct_c",
                "after_a",
                "after_b",
            ):
                effects.append(
                    dict(
                        series=group,
                        arm=source,
                        control=key[2],
                        metric=metric,
                        **interval(c_effect(abc, metric) - c_effect(rows, metric)),
                    )
                )

        group = "lag" + str(i)
        grid = paired_grid(folder, group)
        data = {}
        for key, rows in grid.items():
            summary.append(summarize(group, key, rows))
            data[key[2]] = resample(rows)
        for prefix in ("", "gap_"):
            arm = prefix + "guard16"
            for other in ("fixed", "guard16_again", "frozen"):
                for metric in data[arm]:
                    effects.append(
                        dict(
                            series=group,
                            arm=arm,
                            control=prefix + other,
                            metric=metric,
                            **interval(data[arm][metric] - data[prefix + other][metric]),
                        )
                    )

            def estimate(metric, control="fixed"):
                return interval(data[arm][metric] - data[prefix + control][metric])

            sep = estimate("separation")
            retention = estimate("retention")
            gates[group + "_" + arm] = dict(
                separation=bool(sep["delta"] >= 0.03 and sep["lo"] > 0),
                retention=bool(retention["lo"] is not None and retention["lo"] > -0.05),
                **{
                    c: bool(estimate("robust_joint", c)["lo"] > 0)
                    for c in ("fixed", "guard16_again", "frozen")
                },
            )
        for metric in data["fixed"]:
            interaction = (
                data["gap_guard16"][metric]
                - data["gap_fixed"][metric]
                - data["guard16"][metric]
                + data["fixed"][metric]
            )
            effects.append(
                dict(
                    series=group,
                    arm="gap_x_guard",
                    control="factorial",
                    metric=metric,
                    **interval(interaction),
                )
            )
    gates["passed"] = all(all(v.values()) for v in gates.values())
    write(folder / "strict.csv", strict)
    write(folder / "effects.csv", effects)
    write(folder / "summary.csv", summary)
    lab.save(folder / "gates.json", gates)
    print(gates)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("raw", type=Path)
    parser.add_argument("results", type=Path)
    args = parser.parse_args()
    evaluate(args.raw, args.results)
