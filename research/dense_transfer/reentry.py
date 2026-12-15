"""Stimulate diagnostic forks with the measured Y wave. No labels cross the Rust boundary."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from random import Random

from link_learning.analysis import check, path
from link_learning.effects import grid
from link_learning.schedule import assignments, choice
from link_stress.analysis import estimate
from neural_scaling import runner as lab
from selectivity.tables import write
from temporal_access.study import checksum

from .effects import rows
from .study import BIN, HERE, design, request


def unmask(value):
    mask = int(value, 16)
    return {i for i in range(256) if mask & 1 << i}


def run(s, donors, expected):
    job, _ = request(s)
    anatomy, cost = lab.execute(dict(job, frames=[]))
    check(not cost.get("reason"), cost)
    inh = set(anatomy["inh"])
    groups, maps, _ = assignments(s["family"], 4)
    check(expected["request"] == lab.digest(job), "stimulus drift")
    original = len(job["frames"])
    labels = []
    for i in range(4):
        target = path(maps, i, "learn")
        ideal = set(groups[1][target[1]])
        wave = donors[s["id"], i][0]
        kept = wave & ideal
        outside = set(range(256)) - ideal
        extra = wave - ideal
        rng = Random(s["id"] + "-" + str(i))
        random_sites = set(kept)
        for pool in (inh, set(range(256)) - inh):
            random_sites.update(rng.sample(sorted(outside & pool), len(extra & pool)))
        check(
            len(random_sites) == len(wave) and len(random_sites & inh) == len(wave & inh),
            "count and sign",
        )
        for arm, cells in (("ideal", ideal), ("wave", wave), ("kept", kept), ("random", random_sites)):
            job["frames"].append(
                {"probe": True, "cut": [], "pulses": [(2500, j) for j in sorted(cells)]}
            )
            labels.append((i, target, arm, cells))
    out, cost = lab.execute(job)
    check(not cost.get("reason"), cost)
    check(
        lab.digest(dict(out, events=out["events"][:original])) == expected["output"], "history changed"
    )
    observations = []

    def observe(i, target, arm, masks):
        row = dict(**s, cue=i, intervention=arm, inputs=len(masks[0]), inh=len(masks[0] & inh))
        for d, cells in enumerate(masks, 1):
            row[f"at{d}"] = hex(sum(1 << j for j in cells))
            if d >= 2:
                counts = [len(cells.intersection(g[:12])) for g in groups[d]]
                row[f"correct{d}"] = int(choice(counts) == target[d])
                row[f"right{d}"] = counts[target[d]]
                row[f"rival{d}"] = max(x for idx, x in enumerate(counts) if idx != target[d])
        observations.append(row)

    for (i, target, arm, cells), event in zip(labels, out["events"][original:], strict=True):
        masks = [{j for t, j in event["spikes"] if t == at} for at in (2500, 4000, 5500)]
        check(masks[0] == cells and not event["changes"] and event["at"] == out["sim_us"], "fork")
        observe(i, target, arm, masks)
        if arm == "wave":
            observe(i, target, "ongoing", donors[s["id"], i])
    return (
        observations,
        dict(**s, request=lab.digest(job), output=lab.digest(out), original_output=expected["output"]),
        dict(id=s["id"], **cost),
    )


def main(source, folder, workers):
    folder.mkdir(parents=True)
    jobs = [
        s for s in design() if s["model"] == "candidate" and s["overlap"] == 4 and s["arm"] == "learn"
    ]
    donors = {
        (r["id"], int(r["cue"])): [unmask(r[f"at{i}"]) for i in (1, 2, 3)]
        for r in rows(source, "probes")
        if (r["step"], r["start"], r["view"]) == ("4", "0", "clean")
    }
    expected = {r["id"]: r for r in rows(source, "runs")}
    lab.BIN = BIN
    lab.save(
        folder / "manifest.json.gz",
        {
            "jobs": jobs,
            "workers": workers,
            "binary": checksum(BIN),
            "source": checksum(Path(__file__)),
            "plan": checksum(HERE / "REENTRY.md"),
            "parent": lab.load(source / "manifest.json.gz"),
        },
    )
    with ThreadPoolExecutor(workers) as pool:
        output = list(pool.map(lambda s: run(s, donors, expected[s["id"]]), jobs))
    data = [r for obs, _, _ in output for r in obs]
    check(len(data) == 240, "count")
    write(folder / "cases.csv.gz", data)
    write(folder / "runs.csv.gz", [r for _, r, _ in output])
    write(folder / "resources.csv.gz", [r for _, _, r in output])
    summary = []
    for group in ("one", "two"):

        def arm(name, g=group):
            return [r for r in data if r["intervention"] == name and r["group"] == g]

        for name in ("ideal", "kept", "wave", "random", "ongoing"):
            records = arm(name)
            stats = estimate(grid(records, "correct2") - grid(arm("wave"), "correct2"))
            summary.append(
                dict(
                    group=group,
                    intervention=name,
                    cases=len(records),
                    **{
                        k: sum(r[k] for r in records)
                        for k in (
                            "inputs",
                            "inh",
                            "correct2",
                            "correct3",
                            "right2",
                            "rival2",
                            "right3",
                            "rival3",
                        )
                    },
                    **stats,
                )
            )
    write(folder / "summary.csv", summary)
    lab.save(
        folder / "gates.json",
        {r["group"]: r["mean"] >= 0.25 and r["lo"] > 0 for r in summary if r["intervention"] == "kept"},
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("source", type=Path)
    p.add_argument("folder", type=Path)
    p.add_argument("--workers", type=int, default=4)
    a = p.parse_args()
    main(a.source, a.folder, a.workers)
