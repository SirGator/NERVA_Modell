"""Frozen sensory contrasts on isolated forks with exact replay of the preceding trajectory."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time

from . import journal

BINARY = Path(os.environ.get("NERVA_INTERVENE_BINARY",
                             Path(__file__).resolve().parents[1] / "target/release/examples/intervene"))


def contrasts(probe, field):
    sequences = [[r[field] for r in rows] for rows in probe["responses"]]
    return [a != b for a, b in combinations(sequences, 2)]


def score(panel, field, regions=True):
    base = panel["intact"]
    if base != panel["sham"]:
        raise ValueError("sham diverged")
    before = contrasts(base, field)
    after = contrasts(panel["no_vision"], field)
    result = dict(visible=sum(before), cut=sum(after), pairs=len(before))
    if not regions:
        return result
    groups = []
    for i in range(1, 9):
        group = panel[f"group{i}"]
        a, b = [group[k]["ids"] for k in ("paired", "other")]
        if len(set(a)) != len(a) or len(set(b)) != len(b) or len(a) != len(b) or set(a) & set(b):
            raise ValueError("invalid edge pairs")
        if not set(a) <= set(group["full"]["ids"]) or set(b) & set(group["full"]["ids"]):
            raise ValueError("wrong control region")
        full, paired, other = (contrasts(group[k], field) for k in ("full", "paired", "other"))
        row = dict(region=i, edges=len(group["full"]["ids"]), matched=len(a))
        for name, response in zip(("full", "paired", "other"), (full, paired, other)):
            row[name + "_lost"] = sum(x and not y for x, y in zip(before, response))
            row[name + "_gained"] = sum(not x and y for x, y in zip(before, response))
        row["only_paired"] = sum(x and not y and z for x, y, z in zip(before, paired, other))
        row["only_other"] = sum(x and y and not z for x, y, z in zip(before, paired, other))
        groups.append(row)
    result["groups"] = groups
    return result


def read(folder):
    meta = journal.validated(folder)
    rows = list(journal.entries(folder))
    if meta["parent"] or len(rows) != meta["observations"]:
        raise ValueError("expected complete initial recording")
    return meta, rows


def frame(root, source, record):
    dest = root / (record["image"] + ".ppm")
    if not dest.exists():
        journal.restore_frame(source, record["image"], dest)
    return str(dest)


def prepare(root, folder, novel):
    meta, rows = read(folder)
    second, new = read(novel)
    middle = meta["steps"] // 2
    probes = [(folder, rows[middle]), (folder, rows[meta["steps"] + middle]),
              (novel, new[second["steps"] // 2])]
    if len({r["image"] for _, r in probes}) < len(probes):
        raise ValueError("identical probe frames")

    history = [journal.observation(frame(root, folder, r), r["executed"], r.get("blocked_feedback"))
               for r in rows]
    request = dict(history=history, checkpoints=list(range(0, len(rows)+1, meta["steps"])),
                   horizon=4, stimuli=[frame(root, source, row) for source, row in probes])
    return request, rows, meta


def trial(target, tag, plan, rows, reference=False, *, binary=BINARY):
    started = time.monotonic()
    process = subprocess.run([binary], input=journal.compact(plan), text=True, check=True,
                             stdout=subprocess.PIPE)
    results = [json.loads(line) for line in process.stdout.splitlines()]
    if [r["n"] for r in results] != list(plan["checkpoints"]):
        raise ValueError("missing checkpoint")
    trajectory = [r for result in results for r in result["prefix"]]
    if len(trajectory) != len(plan["history"]):
        raise ValueError("incomplete replay")
    if reference and any(r[key] != source[key] for r, source in zip(trajectory, rows)
                         for key in ("motor", "keys")):
        raise ValueError("measured actions or motor counts diverged from the reference")
    summary = []
    for point in results:
        p = point["panel"]
        summary.append(dict(n=point["n"], synapses=p["synapses"],
                            motor=score(p, "motor", plan["regions"]), keys=score(p, "keys", plan["regions"])))
    journal.store(target / (tag + ".json.gz"), results)
    return dict(summary=summary, settings=plan["settings"], reference=reference,
                wall_seconds=time.monotonic() - started)


def run(folder, novel, target, jobs=3):
    os.umask(0o077)
    target.mkdir()
    with tempfile.TemporaryDirectory() as temp:
        req, rows, meta = prepare(Path(temp), folder, novel)
        cfg = meta["config"]
        report = dict(binary=journal.fingerprint(BINARY), journal=meta["journal_sha256"],
                      stimuli=[Path(p).stem for p in req["stimuli"]], horizon=req["horizon"], seeds={})

        def one(seed):
            plan = dict(req, settings=dict(cfg, seed=seed, verify=False), regions=True)
            return seed, trial(target, f"seed{seed}", plan, rows, reference=seed == cfg["seed"])

        with ThreadPoolExecutor(max_workers=jobs) as pool:
            for seed, result in pool.map(one, range(cfg["seed"], cfg["seed"]+3)):
                report["seeds"][seed] = result
                journal.store(target / "report.json", report)
                print(seed, [(p["motor"]["visible"], p["keys"]["visible"],
                              p["motor"]["cut"]) for p in result["summary"]], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("novel", type=Path)
    parser.add_argument("target", type=Path)
    parser.add_argument("--jobs", type=int, default=3)
    args = parser.parse_args()
    run(args.folder, args.novel, args.target, args.jobs)
