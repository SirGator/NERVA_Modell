"""External counterfactual diagnosis. All extra pulses go to nonlearning copies."""

import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from random import Random

from dense_transfer.reentry import unmask
from link_learning.analysis import check, path
from link_learning.schedule import assignments, choice
from neural_scaling import runner as lab
from neural_scaling.fit_models import crossed
from selectivity.tables import write

from .effects import estimate
from .study import BIN, design, manifest, request, task

REPEATS = 8


def within(actual, target):
    return abs(actual - target) <= 0.05 * target


def draw(rng, extra, available, pools, degree, weights, match):
    """Sample by polarity without using postsynaptic IDs or response scores."""
    sample = set()
    for pool in pools:
        observed = extra & pool
        options = sorted(available & pool)
        d = sum(degree[j] for j in observed)
        w = sum(weights[j] for j in observed)
        for _ in range(512 if match else 1):
            attempt = rng.sample(options, len(observed))
            if not match or (
                within(sum(degree[j] for j in attempt), d)
                and within(sum(weights[j] for j in attempt), w)
            ):
                sample.update(attempt)
                break
        else:
            return None
    return sample


def run(folder, raw, s):
    data = lab.load(raw / s["group"] / (s["id"] + ".json.gz"))
    net = data["result"]
    groups, maps, _ = assignments(s["family"], 4)
    inh = set(net["inh"])
    pools = [set(range(256)) - inh, inh]
    degree = [0] * 256
    weights = [0.0] * 256
    changed = dict(net["changed"])
    allocation = [defaultdict(float) for _ in range(256)]
    for i, pre in enumerate(net["src"]):
        post = i // 128
        degree[pre] += 1
        w = changed.get(i, net["initial"][post])
        weights[pre] += w
        allocation[pre][post] += w
    source_rows = [
        {"id": s["id"], "cell": j, "inh": int(j in inh), "degree": degree[j], "magnitude": weights[j]}
        for j in range(256)
    ]
    extra_labels = []
    labels = []
    params = task(s)
    train = params["job"]
    _, tags = request(s)
    original = len(tags)
    check(
        data["input"] == lab.digest(params) and data["output_sha"] == lab.digest(net), "seed or record"
    )
    for cue in range(4):
        target = path(maps, cue, "learn")
        pulse = net["events"][tags.index((4, 0, cue, "clean"))]["spikes"]
        wave = {j for us, j in pulse if us == 2500}
        ideal = set(groups[1][target[1]])
        extra = wave - ideal
        kept = wave & ideal
        available = set(range(256)) - ideal
        variants = [("wave", 0, extra), ("kept", 0, set())]
        for mode in ("random", "matched"):
            for rep in range(REPEATS):
                rng = Random(f"8409-{s['id']}-{cue}-{mode}-{rep}")
                variants.append(
                    (mode, rep, draw(rng, extra, available, pools, degree, weights, mode == "matched"))
                )
        for mode, rep, added in variants:
            row = {
                "id": s["id"],
                "group": s["group"],
                "seed": s["seed"],
                "family": s["family"],
                "cue": cue,
                "mode": mode,
                "rep": rep,
                "original": len(extra),
                "kept": len(kept),
                "valid": int(added is not None),
            }
            if added is None:
                extra_labels.append(row)
                continue
            if mode != "kept":
                check(len(extra) == len(added) and len(extra & inh) == len(added & inh), "polarity")
            cells = kept | added
            row.update(reused=len(extra & added), pulse=hex(sum(1 << j for j in cells)))
            for p, pool in enumerate(pools):
                chosen = added & pool
                for field, values in (("degree", degree), ("weight", weights)):
                    value = sum(values[j] for j in sorted(chosen))
                    expected = sum(values[j] for j in sorted(extra & pool))
                    if mode == "matched":
                        check(within(value, expected), "mismatch")
                    row[f"{field}_{p}"] = value
                    row[f"original_{field}_{p}"] = expected
                # Only after all draws, measure which private Z groups receive the magnitude.
                terms = [
                    sum(allocation[j].get(k, 0.0) for j in sorted(chosen) for k in g[:12])
                    for g in groups[2]
                ]
                right = terms.pop(target[2])
                row[f"to_right_{p}"] = right
                row[f"to_rival_{p}"] = max(terms)
            train["frames"].append(
                {"probe": True, "cut": [], "pulses": [(2500, j) for j in sorted(cells)]}
            )
            labels.append((row, target))
    out, cost = lab.execute(params)
    if cost.get("reason"):
        lab.save(folder / (s["id"] + "-failure.json"), cost)
        raise RuntimeError(cost)
    history = out["native"]
    check(
        lab.digest(dict(history, events=history["events"][:original])) == data["output_sha"]
        and not out["budget"],
        "changed history",
    )
    for (row, target), e in zip(labels, history["events"][original:], strict=True):
        check(e["changes"] == 0 and e["at"] == history["sim_us"], "probe learning")
        for d in (1, 2, 3):
            active = {j for us, j in e["spikes"] if us == 1000 + 1500 * d}
            if d == 1:
                check(active == unmask(row["pulse"]), "stimulation")
            else:
                counts = [len(active.intersection(p[:12])) for p in groups[d]]
                row[f"at{d}"] = hex(sum(1 << j for j in active))
                row[f"correct{d}"] = int(choice(counts) == target[d])
        extra_labels.append(row)
    result = {
        "id": s["id"],
        "request": lab.digest(params),
        "output": lab.digest(out),
        "original_output": data["output_sha"],
    }
    return source_rows, extra_labels, result, dict(id=s["id"], **cost)


def valid_mean(rows):
    # First average the actual draws for each cue, then give each cue equal weight.
    means = []
    for i in range(4):
        draws = [r["correct2"] for r in rows if r["cue"] == i and r["valid"]]
        check(draws, "undefined effect without valid draws for every cue")
        means.append(sum(draws) / len(draws))
    return sum(means) / 4


def summarize(rows, folder):
    summary, contrasts = [], []
    passed = {}
    for group in ("one", "two"):
        passed[group] = True
        for mode in ("wave", "kept", "random", "matched"):
            obs = [r for r in rows if r["group"] == group and r["mode"] == mode]
            valid = [r for r in obs if r["valid"]]
            repeats = REPEATS if mode in ("random", "matched") else 1
            by_run = defaultdict(list)
            for r in obs:
                by_run[r["id"]].append(r)
            check(len(by_run) == 24 and all(len(rs) == 4 * repeats for rs in by_run.values()), "sample")
            matrix = crossed(
                [v[0] for v in by_run.values()],
                lambda r, t=by_run, n=repeats: sum(a.get("correct2", 0) for a in t[r["id"]]) / (4 * n),
            )
            if mode == "wave":
                wave = matrix
            else:
                stats = estimate(matrix - wave)
                contrasts.append(dict(group=group, mode=mode, **stats))
                if mode == "matched":
                    observed = crossed(
                        [v[0] for v in by_run.values()],
                        lambda r, t=by_run: valid_mean(t[r["id"]]),
                    )
                    available = estimate(observed - wave)
                    contrasts.append(dict(group=group, mode="matched_valid", **available))
                    passed[group] = all(
                        result["mean"] >= 0.1 and result["lo"] > 0 for result in (stats, available)
                    )
            summary.append(
                dict(
                    group=group,
                    mode=mode,
                    planned=len(obs),
                    valid=len(valid),
                    complete_cases=sum(
                        all(r["valid"] for r in rs if r["cue"] == i)
                        for rs in by_run.values()
                        for i in range(4)
                    ),
                    **{
                        k: sum(r[k] for r in valid)
                        for k in (
                            "correct2",
                            "correct3",
                            "reused",
                            "original",
                            "to_right_0",
                            "to_rival_0",
                            "to_right_1",
                            "to_rival_1",
                        )
                    },
                )
            )
    write(folder / "summary.csv", summary)
    write(folder / "effects.csv", contrasts)
    lab.save(folder / "gates.json", passed)


def main(raw, folder, workers):
    folder.mkdir(parents=True)
    jobs = [
        s
        for g in ("one", "two")
        for s in design(g, lab.load(folder.parent / "calibration/selection.json"))
        if s["model"] == "base" and s["overlap"] == 4
    ]
    lab.BIN = BIN
    lab.save(folder / "manifest.json.gz", manifest(jobs, workers))
    with ThreadPoolExecutor(workers) as pool:
        output = list(pool.map(lambda s: run(folder, raw, s), jobs))
    rows = [r for _, obs, _, _ in output for r in obs]
    write(folder / "cases.csv.gz", rows)
    write(folder / "sources.csv.gz", [r for cells, _, _, _ in output for r in cells])
    write(folder / "runs.csv.gz", [r for _, _, r, _ in output])
    write(folder / "resources.csv.gz", [r for _, _, _, r in output])
    summarize(rows, folder)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("raw", type=Path)
    p.add_argument("folder", type=Path)
    p.add_argument("--workers", type=int, default=5)
    a = p.parse_args()
    main(a.raw, a.folder, a.workers)
