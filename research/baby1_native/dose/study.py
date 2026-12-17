"""Fresh RGB histories, with paired tests of dose and delay dispersion."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from math import isclose
from pathlib import Path
from statistics import mean, median
from tempfile import TemporaryDirectory

from baby0.state import fingerprint
from baby0.vm import require
from baby1_native.afferent.metrics import COMPETITORS, MOTOR, measure
from baby1_native.study import readout
from context_desktop_loop import study as desktop
from ndm_desktop import model
from neural_scaling import runner
from neural_scaling.fit_models import crossed, interval
from selectivity.tables import write

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
HISTORY = LAB / "baby1_action_copy/results/observations.json.gz"
SEEDS = range(91041, 91045)
PROBES = (1, 12, 24, 36, 48)
ARMS = tuple(f"{layout}_{gain}" for layout in ("flat", "spread") for gain in (1000, 875, 750))
PRIMARY = "spread_875"


def design():
    records = [r for r in runner.load(HISTORY)["records"] if r["arm"] == "baseline"]
    require({(r["seed"], r["context"]) for r in records} ==
            set(product(range(91001, 91004), ("shape", "color"))) and len(records) == 6,
            "wrong RGB histories")
    return list(product(SEEDS, records))


def identity(seed, source):
    return {"seed": seed, "family": source["seed"], "context": source["context"]}


def run(seed, source, root):
    rgb_source = root / desktop.name(source["seed"], source["context"], "baseline") / "frames"
    record = {**identity(seed, source), "path": [], "probes": []}
    with TemporaryDirectory() as work:
        rgb = Path(work) / "screen.rgb"
        with model.connected(Path(work), [str(seed)]) as host:
            for i, row in enumerate(source["rows"], 1):
                rgb.write_bytes(desktop.read_rgb(rgb_source, row["before"]))
                value = model.exchange(host.proc, str(rgb))
                live = value.pop("live")
                require(live["step"] == i and live["mode"] == "joint", "wrong live path")
                record["path"].append([live["action"], live["quorum_us"]])
                if i == 1:
                    record["delays"] = value.pop("delays")
                if i in PROBES:
                    record["probes"].append(value)
                else:
                    require(not value, "extra branches")
    return record


def inputs():
    return {"plan": fingerprint(HERE / "PLAN.md"), "history": fingerprint(HISTORY)}


def aligned(trial, delays, spread):
    # Compare delivered packets at reconstructed emission times. Motor
    # competition can change inhibitory interneuron spikes on each fork.
    signals = []
    for t, edge, src, dst, amplitude, free in trial["packets"]:
        require(MOTOR <= dst < COMPETITORS and type(free) is bool and 0 <= t <= 24000,
                "invalid motor packet")
        if src >= COMPETITORS:
            require(amplitude < 0 and src - COMPETITORS != (dst - MOTOR) // 4, "wrong inhibition")
            continue
        require(1248 <= src < MOTOR and (edge in delays) == (amplitude > 0),
                "projection polarity")
        delay = delays[edge] if spread and amplitude > 0 else 440
        signals.append((t - delay, edge, src, dst, amplitude))
    return sorted(signals)


def validate(probe, step, delays):
    arms = probe["arms"]
    require(set(arms) == set(ARMS) and type(probe["checkpoint"]) is int, "incomplete design")
    upstream = arms["flat_1000"]["reply"]["hashes"][:5]
    by_gain = {}
    for name in ARMS:
        trial = arms[name]
        reply = trial["reply"]
        require(reply["hashes"][:5] == upstream and reply["action"] == readout(reply),
                "changed upstream spikes or motor readout")
        require([reply[k] for k in ("cells", "edges", "step", "changes", "mode")] ==
                [1539, 26852, step, 0, "frozen"], "fork mismatch")
        layout, gain = name.split("_")
        signals = aligned(trial, delays, layout == "spread")
        require(by_gain.setdefault(gain, signals) == signals, "dispersion changed packets")
        for a, b in zip(by_gain["1000"], signals, strict=True):
            require(a[:4] == b[:4], "packet identity")
            if a[4] > 0:
                require(isclose(a[4] * (int(gain) / 1000), b[4], rel_tol=3e-7), "dose")
            else:
                require(a[4] == b[4], "changed inhibitory afferent")


def effects(later):
    rows = []
    for reference in ("flat_1000", "spread_1000"):
        for arm in ARMS:
            if arm == reference:
                continue
            cell_means = []
            for s, f in product(SEEDS, range(91001, 91004)):
                cells = [r for r in later if (r["seed"], r["family"]) == (s, f)]
                record = {"seed": s, "family": f}
                for key in ("isolated", "wait"):
                    avgs = [mean(r[key] for r in cells if r["arm"] == a) for a in (arm, reference)]
                    record[key] = avgs[0] - avgs[1]
                cell_means.append(record)
            row = {"arm": arm, "reference": reference}
            for key in ("isolated", "wait"):
                diff, low, high = interval(crossed(cell_means, lambda p: p[key]))
                row.update({key: diff, key + "_low": low, key + "_high": high})
            rows.append(row)
    return rows


def decision(comparisons):
    primary = {r["reference"]: r for r in comparisons if r["arm"] == PRIMARY}
    flat, spread = primary["flat_1000"], primary["spread_1000"]
    passed = (flat["isolated"] >= 0.20 and spread["isolated"] >= 0.10
              and spread["isolated_low"] > 0 and max(flat["wait"], spread["wait"]) <= 0.10)
    return {"candidate": PRIMARY, "passed": passed}


def analyze(records):
    trials, groups, layouts = [], [], {}
    for record, (seed, source) in zip(records, design(), strict=True):
        ids = identity(seed, source)
        require(all(record[k] == v for k, v in ids.items()) and len(record["path"]) == 48,
                "missing paired session")
        delays = dict(record["delays"])
        require(len(delays) == len(record["delays"]) and all(80 <= d <= 800 for d in delays.values())
                and layouts.setdefault(seed, delays) == delays, "changed layout")
        for step, probe in zip(PROBES, record["probes"], strict=True):
            validate(probe, step, delays)
            arms = probe["arms"]
            baseline = arms["flat_1000"]["reply"]["action"]
            for arm in ARMS:
                trials.append({**ids, "step": step, "state": probe["checkpoint"],
                               **measure(arm, arms[arm], baseline)})
    for phase, arm in product(("before", "later"), ARMS):
        rows = [t for t in trials if t["arm"] == arm and (t["step"] == 1) == (phase == "before")]
        gaps = [r["gap_us"] for r in rows if r["gap_us"] is not None]
        groups.append({
            "phase": phase, "arm": arm, "n": len(rows),
            **{key: sum(r[key] for r in rows)
               for key in ("isolated", "near", "no_quorum", "tie", "wait", "quorums", "changed",
                           "packets", "available", "positive", "available_positive")},
            "two_quorums": len(gaps), "median_gap": median(gaps) if gaps else None,
        })
    comparisons = effects([t for t in trials if t["step"] > 1])
    return {"probes": trials, "groups": groups, "effects": comparisons,
            "gate": [decision(comparisons)]}


def audit(root):
    bundle = runner.load(root / "observations.json.gz")
    require(bundle["inputs"] == inputs(), "changed plan or source recording")
    tables = analyze(bundle["records"])
    with TemporaryDirectory() as tmp:
        for name, rows in tables.items():
            f = Path(tmp) / (name + ".csv")
            write(f, rows)
            require(f.read_bytes() == (root / f.name).read_bytes(), f"changed {name}")
    print(tables["gate"][0])
    return bundle


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    parser.add_argument("--output", type=Path, default=HERE / "results")
    parser.add_argument("--workers", type=int, choices=range(1, 5), default=3)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    if args.verify:
        audit(args.output)
        return
    if not args.private:
        parser.error("--private requires the original H campaign folder")
    model.BIN = (LAB / "target/release/examples/baby1_dose").resolve(strict=True)
    binary = fingerprint(model.BIN)
    args.output.mkdir(parents=True)
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        jobs = [pool.submit(run, s, r, args.private) for s, r in design()]
        records = [job.result() for job in jobs]
    require(binary == fingerprint(model.BIN), "executable changed during replay")
    tables = analyze(records)
    runner.save(args.output / "observations.json.gz", {
        "inputs": inputs(), "binary": binary, "records": records,
    })
    for name, rows in tables.items():
        write(args.output / (name + ".csv"), rows)
    print(tables["gate"][0])


if __name__ == "__main__":
    main()
