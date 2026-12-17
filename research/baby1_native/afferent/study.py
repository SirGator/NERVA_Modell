"""Replay historical frames on a live branch and four discarded measurement forks."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

from baby0.state import fingerprint
from baby0.vm import require
from baby1_native.competition.study import HISTORY, LAB
from context_desktop_loop import study as desktop
from ndm_desktop import model
from neural_scaling import runner
from selectivity.tables import write

from .metrics import PROBES, analyze, check_packets

HERE = Path(__file__).resolve().parent
PILOT = HERE.parent / "competition/results/screen/observations.json.gz"
BINARY = LAB / "target/release/examples/baby1_afferent"


def design(second):
    old = runner.load(HISTORY)["records"]
    if second:
        return list(product(range(91021, 91025), [r for r in old if r["arm"] == "random"]))
    return [(r["seed"], r) for r in old if r["arm"] == "joint"]


def family(r):
    return desktop.name(r["seed"], r["context"], r["arm"])


def measure(seed, source, root):
    frames = root / family(source) / "frames"
    record = {
        "seed": seed, "family": family(source), "action_seed": source["seed"],
        "context": source["context"], "path": [], "probes": [],
    }
    with TemporaryDirectory() as work:
        rgb = Path(work) / "frame.rgb"
        with model.connected(Path(work), [str(seed)]) as host:
            for i, row in enumerate(source["rows"], 1):
                rgb.write_bytes(desktop.read_rgb(frames, row["before"]))
                value = model.exchange(host.proc, str(rgb))
                live = value.pop("live")
                require(live["step"] == i and live["mode"] == "joint", "lost main step")
                record["path"].append([live["action"], live["quorum_us"]])
                if i == 1:
                    record["delays"] = value.pop("delays")
                if i in PROBES:
                    record["probes"].append(value)
                else:
                    require(not value, "extra probe")
    return record


def validate(records, second):
    old = {r["family"]: r["arms"]["short-early"]["steps"]
           for r in runner.load(PILOT)["records"]}
    jobs = design(second)
    require(len(records) == len(jobs), "missing sessions")
    layouts = {}
    for r, (seed, source) in zip(records, jobs, strict=True):
        require((r["seed"], r["family"], r["action_seed"], r["context"]) ==
                (seed, family(source), source["seed"], source["context"]), "wrong history")
        require(layouts.setdefault(seed, r["delays"]) == r["delays"], "changed dispersion")
        require(len(r["path"]) == desktop.STEPS, "incomplete path")
        if not second:
            require(r["path"] == [x[:2] for x in old[r["family"]]], "historical path mismatch")
        for i, probe in zip(PROBES, r["probes"], strict=True):
            check_packets(probe, i, r["delays"])


def references():
    return {"plan": fingerprint(HERE / "PLAN.md"), "history": fingerprint(HISTORY),
            "competition": fingerprint(PILOT)}


def tables(root, records, second, check=False):
    validate(records, second)
    output = analyze(records, second)
    with TemporaryDirectory() as tmp:
        for name, rows in output.items():
            dest = root / f"{name}.csv"
            new = Path(tmp) / dest.name if check else dest
            write(new, rows)
            if check:
                require(new.read_bytes() == dest.read_bytes(), f"changed {name}")
    print(root.name, output["effects"][-1])


def audit(root):
    bundle = runner.load(root / "observations.json.gz")
    require(bundle["inputs"] == references(), "plan or source changed")
    tables(root, bundle["records"], bundle["second"], check=True)
    return bundle


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--private", type=Path)
    parser.add_argument("--after-pilot", type=Path)
    parser.add_argument("--workers", type=int, choices=range(1, 5), default=3)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    if args.verify:
        audit(args.output)
        return
    if not args.private:
        parser.error("--private requires the original G guest-runs directory")
    second = bool(args.after_pilot)
    if second:
        pilot = audit(args.after_pilot)
        require(not pilot["second"], "expected technical pilot")
    model.BIN = BINARY.resolve(strict=True)
    binary = fingerprint(model.BIN)
    args.output.mkdir(parents=True)
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        jobs = [pool.submit(measure, s, r, args.private) for s, r in design(second)]
        records = [task.result() for task in jobs]
    require(binary == fingerprint(model.BIN), "executable changed during replay")
    tables(args.output, records, second)
    runner.save(args.output / "observations.json.gz", {
        "binary": binary, "inputs": references(), "records": records, "second": second,
    })


if __name__ == "__main__":
    main()
