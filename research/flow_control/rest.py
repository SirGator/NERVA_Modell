"""Cell-local re-entry and paired, dose-identical address permutation."""

import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from random import Random

from link_learning.analysis import check, judge, path
from link_learning.schedule import assignments, choice, response
from neural_scaling import runner as lab
from selectivity.tables import write
from temporal_access.study import checksum

from .study import CORE, LAB, manifest, request, spec

BINARY = LAB / "target/release/examples/trace_reentry"
ARMS = ("quiet", "fast", "fast_shuffle", "slow", "slow_shuffle")


def bundle(raw, s):
    previous = {}
    for mode in ARMS:
        job, _ = request(s)
        retention = {"fast": 0.5, "slow": 127 / 128}.get(mode, 1.0)
        params = {
            "job": job,
            "start": 199,
            "windows": 7,
            "seed": s["seed"] + 1000000,
            "retention": retention,
        }
        if mode.endswith("_shuffle"):
            perm = Random(s["family"]).sample(range(256), 256)
            batches = previous[mode.split("_")[0]]
            for f, sites in zip(
                [f for f in job["frames"] if not f["probe"]][-7:], batches, strict=True
            ):
                check(not f["pulses"], "unexpected stimulus")
                f["pulses"] = [(1000, perm[j]) for j in sites]
        out, cost = lab.execute(params)
        lab.save(
            raw / (s["id"] + "-" + mode + ".json.gz"),
            {"input": lab.digest(params), "cost": cost, "out": out},
        )
        check(not cost.get("reason"), cost)
        previous[mode] = out[1]
    return s["id"]


def read(raw, s, tables):
    groups, maps, _ = assignments(s["family"], 4)
    private = [[g[:12] for g in layer] for layer in groups]
    _, tags = request(s)
    baseline = None
    shots = {}
    for mode in ARMS:
        run = s["id"] + "-" + mode
        r = lab.load(raw / (run + ".json.gz"))
        native, drive = r["out"]
        check(native["sim_us"] == 206 * 32000 and len(drive) == 7, "clock")
        history = lab.digest([e for e in native["events"] if e["at"] < 199 * 32000])
        if baseline is None:
            baseline = history
        check(history == baseline, "unequal prior history")
        shots[mode] = drive
        if mode.endswith("_shuffle"):
            check(not any(drive), "extra drive in control")
            perm = Random(s["family"]).sample(range(256), 256)
            drive = [[perm[j] for j in a] for a in shots[mode.split("_")[0]]]
        answers = {}
        repeats = changes = count = starts = 0
        for tag, e in zip(tags, native["events"], strict=True):
            spikes = e["spikes"]
            if tag:
                check(not e["changes"], "learning probe")
                answers[tag] = (
                    [choice(v) for v in response(private, spikes, tag[1])],
                    [
                        choice([len(mask.intersection(g)) for layer in private for g in layer])
                        for mask in [{j for us, j in spikes if us == t} for t in (2500, 4000, 5500)]
                    ],
                    {j for t, j in spikes if t == 2500},
                )
                continue
            idx = e["at"] // 32000 - 199
            if idx < 0:
                continue
            masks = [{j for t, j in spikes if t == 1000 + 1500 * d} for d in range(4)]
            ids = [
                choice([len(mask.intersection(sites)) for sites in layer])
                for mask, layer in zip(masks, private, strict=True)
            ]
            replay = ids[0] >= 0 and ids == path(maps, ids[0], "learn")
            starts += int(ids[0] >= 0)
            repeats += int(replay)
            changes += e["changes"]
            count += len(spikes)
            tables["windows"].append(
                {
                    "id": run,
                    "window": idx,
                    "impulses": len(drive[idx]),
                    "sources": hex(sum(1 << j for j in drive[idx])),
                    "activity": " ".join(hex(sum(1 << j for j in mask)) for mask in masks),
                    "choices": " ".join(map(str, ids)),
                    "replay": int(replay),
                    "spikes": len(spikes),
                    "changes": e["changes"],
                }
            )
        strict = 0
        for i in range(4):
            result = judge(s, maps, answers, i)
            strict += result["strict_prior"]
            tables["cases"].append(
                {
                    "id": run,
                    "cue": i,
                    "strict_prior": result["strict_prior"],
                    "after": result["clean4"],
                    "omit": result["omit4"],
                }
            )
        tables["runs"].append(
            {
                "id": run,
                "mode": mode,
                "seed": s["seed"],
                "family": s["family"],
                "group": s["group"],
                "strict": strict,
                "starts": starts,
                "sequences": repeats,
                "impulses": sum(map(len, drive)),
                "spikes": count,
                "changes": changes,
                "history": history,
                "input": r["input"],
                "output": lab.digest(r["out"]),
            }
        )
        tables["resources"].append({"id": run, **r["cost"]})


def launch(raw, folder, workers):
    jobs = [
        spec(group, 84400 + off + i, 8440 + off + j, 4, "out", 3.0, 0, 6, "learn")
        for (group, off), i, j in product((("one", 0), ("two", 10)), range(1, 4), range(1, 3))
    ]
    raw.mkdir(parents=True)
    lab.BIN = BINARY
    meta = manifest(jobs, workers)
    host = LAB / "examples/trace_reentry.rs"
    meta["source"][str(host.relative_to(CORE.parent))] = checksum(host)
    meta.update(
        binary=checksum(BINARY),
        build="cargo build --offline --locked --release --example trace_reentry",
        modes=ARMS,
    )
    lab.save(raw / "manifest.json.gz", meta)
    with ThreadPoolExecutor(workers) as pool:
        for name in pool.map(lambda s: bundle(raw, s), jobs):
            print(name, flush=True)
    check(meta["binary"] == checksum(BINARY), "changed host")
    tables = defaultdict(list)
    for s in jobs:
        read(raw, s, tables)
    for group, mode in product(("one", "two"), ARMS):
        rs = [x for x in tables["runs"] if x["group"] == group and x["mode"] == mode]
        check(len(rs) == 6, "missing bundle")
        fields = ("impulses", "spikes", "changes", "starts", "sequences", "strict")
        tables["summary"].append(
            {
                "group": group,
                "mode": mode,
                "windows": 42,
                "cases": 24,
                **{k: sum(r[k] for r in rs) for k in fields},
            }
        )
    folder.mkdir(parents=True, exist_ok=True)
    for key, rs in tables.items():
        write(folder / (key + (".csv" if key == "summary" else ".csv.gz")), rs)
    lab.save(folder / "manifest.json.gz", meta)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("raw", type=Path)
    p.add_argument("folder", type=Path)
    p.add_argument("--workers", type=int, default=5)
    a = p.parse_args()
    launch(a.raw, a.folder, a.workers)
