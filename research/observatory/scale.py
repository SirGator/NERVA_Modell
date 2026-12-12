"""Check reproducibility of sensory distinctions under a small change of each stimulus."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import gzip
from itertools import product
import json
import os
from pathlib import Path
import tempfile

from . import journal, probes


def distance(a, b, field):
    if field == "keys":
        return sum(x[field] != y[field] for x, y in zip(a, b, strict=True))
    return sum(abs(u-v) for x, y in zip(a, b, strict=True)
               for u, v in zip(x[field], y[field], strict=True))


def margins(branch, field):
    first, second = branch["responses"][:3], branch["responses"][3:]
    if len(first) != len(second) or len(first) != 3:
        raise ValueError("expected three matched probes")
    values = []
    for group, other in [(first, second), (second, first)]:
        for i, example in enumerate(group):
            d = [distance(example, x, field) for x in other]
            values.append(min(x for j, x in enumerate(d) if i != j) - d[i])
    return values


def configurations():
    for cells, size in product([64, 256, 1024], [8, 16]):
        yield cells, size, 4, "cortical"
    yield 256, 16, 16, "cortical"
    yield 256, 16, 8, "cortical"
    yield 256, 16, 4, "hippocampal"


def paired_inputs(temp, folder, novel):
    req, rows, meta = probes.prepare(Path(temp), folder, novel)
    second, new = probes.read(novel)
    middle = meta["steps"] // 2
    for source, row in [(folder, rows[middle+25]), (folder, rows[meta["steps"]+middle+25]),
                        (novel, new[second["steps"]//2+25])]:
        file = Path(temp) / (row["image"] + ".ppm")
        journal.restore_frame(source, row["image"], file)
        req["stimuli"].append(str(file))
    if len(set(req["stimuli"])) != 6:
        raise ValueError("duplicate stimulus")
    return req, rows, meta


def run(folder, novel, target, jobs, matched_rule=False):
    os.umask(0o077)
    target.mkdir()
    with tempfile.TemporaryDirectory() as temp:
        req, rows, meta = paired_inputs(temp, folder, novel)
        cfg = meta["config"]
        report = dict(binary=journal.fingerprint(probes.BINARY), journal=meta["journal_sha256"],
                      stimuli=[Path(p).stem for p in req["stimuli"]], horizon=req["horizon"], runs={})
        journal.store(target / "report.json", report)

        def one(shape, seed, plastic):
            cells, size, fanout, arch = shape
            tag = f"{cells}-{size}-{fanout}-{arch}-{seed}-{int(plastic)}"
            settings = dict(cfg, cells=cells, resolution=size, seed=seed, plastic=plastic,
                            fanout=fanout, architecture=arch, verify=False)
            if matched_rule:
                settings["pair_stdp"] = True
            plan = dict(req, settings=settings, regions=False)
            result = probes.trial(target, tag, plan, rows, reference=settings == dict(cfg, verify=False))
            with gzip.open(target / (tag + ".json.gz")) as file:
                records = json.load(file)
            for point, record in zip(result["summary"], records, strict=True):
                panel = record["panel"]
                for field in ("motor", "keys"):
                    m = margins(panel["intact"], field)
                    point[field]["margins"] = m
                    point[field]["separated"] = sum(x > 0 for x in m)
                    if point[field]["cut"] or any(margins(panel["no_vision"], field)):
                        raise ValueError("visual difference survived complete sensory block")
                point["decisions"] = sum(bool(r["keys"]) for r in record["prefix"])
            return tag, result

        with ThreadPoolExecutor(max_workers=jobs) as pool:
            shapes = [s for s in configurations() if not matched_rule or s[:3] == (256, 16, 4)]
            futures = [pool.submit(one, *params) for params in product(
                shapes, range(cfg["seed"], cfg["seed"]+3), [True, False])]
            for future in as_completed(futures):
                tag, item = future.result()
                report["runs"][tag] = item
                journal.store(target / "report.json", report)
                print(len(report["runs"]), tag, [p["keys"]["separated"] for p in item["summary"]], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("novel", type=Path)
    parser.add_argument("target", type=Path)
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument("--matched-rule", action="store_true", help="compare both profiles at fixed pair STDP")
    args = parser.parse_args()
    run(args.folder, args.novel, args.target, args.jobs, args.matched_rule)
