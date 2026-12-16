"""Paired Debian capture replay for LR-0090-E."""

import argparse
import itertools
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory

import numpy as np

from lateral_inhibition.study import load_desktop
from ndm0 import host
from ndm_choice.analysis import check, interval
from neural_scaling import runner
from neural_scaling.fit_models import crossed
from selectivity.tables import write
from temporal_access.study import checksum

from .analysis import MODES, STAGES, measures, verify_trace
from .stimuli import transduce
from .study import BIN, HERE, LAB, LIMIT, material, metadata

RESULTS = HERE / "desktop_results"
SEEDS = (90251, 90252)
CAPTURES = (90091, 90092, 90093, 90094)
MASS = 210
CASES = {
    "coarse": ("A", "C"),
    "copy": ("D",),
    "fine": ("D", "E"),
    "stream": ("F", "G"),
}
PAIRS = {
    "mass_coarse": (("coarse", "C"), ("coarse", "A")),
    "copies": (("copy", "D"), ("coarse", "C")),
    "real_subcells": (("fine", "D"), ("copy", "D")),
    "resolution": (("fine", "D"), ("coarse", "C")),
    "local_layout": (("fine", "E"), ("fine", "D")),
    "stream": (("stream", "F"), ("fine", "E")),
    "mass_stream": (("stream", "G"), ("stream", "F")),
}


def pool(rgb, source_size, width):
    x, y = source_size
    check(x % width == y % 8 == 0, "uneven RGB blocks")
    block_x, block_y = x // width, y // 8
    block_area = block_x * block_y
    check(len(rgb) == x * y * 3, "invalid image size")
    matrix = np.frombuffer(rgb, dtype=np.uint8).reshape(8, block_y, width, block_x, 3)
    totals = matrix.sum(axis=(1, 3), dtype=np.uint32)
    return ((totals + block_area // 2) // block_area).astype(np.uint8)


def prepare(captures):
    assets = {}
    for family in CAPTURES:
        dims, files, manifest = load_desktop(captures, family)
        grids = defaultdict(list)
        for path in files:
            rgb = path.read_bytes()
            coarse = pool(rgb, dims, 8)
            fine = pool(rgb, dims, 16)
            for name, grid in (
                ("coarse", coarse),
                ("copy", coarse.repeat(2, axis=1)),
                ("fine", fine),
            ):
                drive = transduce(grid.tobytes(), grid.shape[1], pulses_per_address=2)
                grids[name].append([drive] * 4)
        checksums = [checksum(f) for f in files]
        for name, shapes in CASES.items():
            episodes = grids["fine" if name == "stream" else name]
            payload = material(name, family + 40_000)
            payload.update(
                references=episodes[:6],
                probes=episodes[6:],
                mass_tenths=MASS,
                shapes=tuple(s for s in payload["shapes"] if s["name"] in shapes),
            )
            assets[name, family] = payload, checksums
        check(manifest["seed"] == family, "wrong capture family")
    return assets


def measure(case, assets):
    name, seed, family = case
    payload, images = assets[name, family]
    native, cost = host.execute({**payload, "seed": seed}, LIMIT, BIN)
    check(native is not None, f"Native failure for {case}: {cost}")
    label = {"name": name, "seed": seed, "family": family}
    dim = 6 * payload["width"] * 8
    check(
        (
            native["width"],
            native["input_frames"],
            native["mass_tenths"],
            native["training_period"],
        )
        == (payload["width"], 64, MASS, payload["training_period"]),
        "wrong protocol",
    )
    front = native["frontend"]
    episodes = payload["references"] + payload["probes"]
    check(
        front["probe_lengths"] == [30_000] * 6
        and front["input_spikes"] == [sum(map(len, e)) for e in episodes]
        and front["input_charge"]
        == [sum(v[2] for f in e for v in f) for e in episodes],
        "changed receptor drive",
    )
    for half in ("references", "probes"):
        check(len(front[half]) == 6, "wrong frontend probe count")
        for reply in front[half]:
            check(len(reply) == len(STAGES), "lost signal stage")
            for trace in reply:
                verify_trace(trace, dim, 30_000)
    rows, inventories = [], []
    for i, stage in enumerate(STAGES):
        tags = {**label, "stage": stage, "shape": "front", "arm": "frozen"}
        r, p = ([e[i] for e in front[h]] for h in ("references", "probes"))
        rows.extend(measures(r, p, dim, tags))
    check(
        [cfg["shape"] for cfg in native["configurations"]] == list(payload["shapes"]),
        "wrong configurations",
    )
    for cfg in native["configurations"]:
        s = cfg["shape"]
        n, degree = s["cells"], s["coarse_degree"] * (payload["width"] // 8)
        arms = cfg["arms"]
        check([a["name"] for a in arms] == ["frozen", "plastic"], "wrong controls")
        for arm in arms:
            inv = arm["inventory"]
            check(
                (
                    inv["cells"],
                    inv["contacts"],
                    inv["projection"],
                    inv["stimulated_degree"],
                    inv["wiring"],
                )
                == (
                    dim + n + n // 6,
                    n * (degree + 5),
                    n * degree,
                    degree,
                    arms[0]["inventory"]["wiring"],
                ),
                "matched architecture changed",
            )
            if arm["name"] == "frozen":
                check(arm["changed_weights"] == 0, "frozen arm learned")
                check(
                    all(abs(x - MASS / 10) < 0.0001 for x in inv["projected_mass"]),
                    "initial incoming mass mismatch",
                )
            for response in (arm["references"], arm["probes"]):
                check(len(response) == 6, "wrong cortex probe count")
                for trace in response:
                    verify_trace(trace, n, 30_000)
            tags = {**label, "stage": "cortex", "shape": s["name"], "arm": arm["name"]}
            rows.extend(measures(arm["references"], arm["probes"], n, tags))
            inventories.append({**tags, **inv, "changed": arm["changed_weights"]})
    print(*case, "ok", cost["cpu_us"], flush=True)
    return {
        **label,
        "images": images,
        "inputs": runner.digest(payload),
        "native_hash": runner.digest(native),
        "input_spikes": front["input_spikes"],
        "nominal_charge": front["input_charge"],
        "train_spikes": front["train_spikes"],
        "cost": cost,
        "metrics": rows,
        "inventory": inventories,
    }


def assignments():
    return itertools.product(CASES, SEEDS, CAPTURES)


def results(data):
    for rel, sha in data["manifest"]["source"].items():
        check(checksum(LAB.parents[1] / rel) == sha, "study source changed: " + rel)
    check(
        [tuple(row[k] for k in ("name", "seed", "family")) for row in data["records"]]
        == list(assignments()),
        "incomplete pairs",
    )
    cohorts = defaultdict(list)
    inventories = []
    inputs = []
    for r in data["records"]:
        key = {k: r[k] for k in ("name", "seed", "family")}
        inputs.append(
            {
                **key,
                **{k: r[k] for k in ("input_spikes", "nominal_charge", "train_spikes")},
            }
        )
        for m in r["metrics"]:
            cohorts[m["name"], m["shape"], m["arm"], m["stage"], m["mode"]].append(m)
        inventories.extend({k: v for k, v in sorted(x.items())} for x in r["inventory"])
    groups = []
    for (name, shape, arm, where, mode), rows in sorted(cohorts.items()):
        group = {"name": name, "shape": shape, "arm": arm, "stage": where, "mode": mode}
        group.update(
            {
                k: sum(x[k] for x in rows)
                for k in ("probes", "assigned", "clear", "active")
            }
        )
        group.update(
            {
                k: mean(x[k] for x in rows)
                for k in (
                    "reference_codes",
                    "probe_codes",
                    "recruitment",
                    "mean_spikes",
                )
            }
        )
        groups.append(group)
    effects = []
    compares = []
    for tag, (a, b) in PAIRS.items():
        compares.extend((tag, (*a, arm), (*b, arm)) for arm in ("frozen", "plastic"))
    for name, shapes in CASES.items():
        for shape in shapes:
            compares.append(
                (
                    f"learning_{name}_{shape}",
                    (name, shape, "plastic"),
                    (name, shape, "frozen"),
                )
            )
    for tag, a, b in compares:
        for mode, metric in itertools.product(
            MODES, ("assigned", "clear", "active", "probe_codes")
        ):
            x, y = (cohorts[*k, "cortex", mode] for k in (a, b))
            proportion = metric != "probe_codes"

            def value(r, k=metric, p=proportion):
                return r[k] / r["probes"] if p else r[k]

            change = interval(crossed(x, value) - crossed(y, value))
            effects.append(
                {
                    "contrast": tag,
                    "arm": a[-1],
                    "mode": mode,
                    "metric": metric,
                    **change,
                }
            )
    return {
        "groups": groups,
        "effects": effects,
        "inputs": inputs,
        "inventory": inventories,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures", type=Path)
    parser.add_argument("--output", type=Path, default=RESULTS)
    parser.add_argument("--replay", type=Path)
    parser.add_argument("--workers", type=int, choices=range(1, 9), default=4)
    args = parser.parse_args()
    output = args.output
    archive = output / "observations.json.gz"
    if args.captures:
        assets = prepare(args.captures)
        meta = metadata("desktop", args.workers)
        for path in (Path(__file__), HERE / "DESKTOP_PLAN.md", HERE / "analysis.py"):
            meta["source"][str(path.relative_to(LAB.parents[1]))] = checksum(path)
        with ThreadPoolExecutor(args.workers) as pool:
            rows = list(pool.map(lambda c: measure(c, assets), assignments()))
        check(meta["binary"] == checksum(BIN), "binary changed during experiment")
        data = {"manifest": meta, "records": rows}
        summaries = results(data)
        output.mkdir(parents=True, exist_ok=False)
        runner.save(archive, data)
        for k, table in summaries.items():
            write(output / (k + ".csv"), table)
    data = runner.load(archive)
    with TemporaryDirectory() as tmp:
        for k, table in results(data).items():
            file = Path(tmp) / (k + ".csv")
            write(file, table)
            check(
                file.read_bytes() == (output / file.name).read_bytes(), "changed table"
            )
    if args.replay:

        def comparable(d):
            return [{k: v for k, v in r.items() if k != "cost"} for r in d["records"]]

        check(
            comparable(data) == comparable(runner.load(args.replay)),
            "native replay changed",
        )
    print("Debian transfer verified:", len(data["records"]), "pairs")


if __name__ == "__main__":
    main()
