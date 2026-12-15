"""Anatomical availability masks independent of the stimulus and target identities."""

import argparse
import platform
import subprocess
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path

from density_links.analysis import parse
from density_links.study import BIN, CORE, LAB, request
from link_learning.analysis import check
from link_learning.effects import grid
from link_stress.analysis import estimate
from neural_scaling import runner as lab
from selectivity.tables import write
from temporal_access.study import checksum

HERE = Path(__file__).resolve().parent
ENGINE = BIN.with_name("contact_loss")
ORIGINAL = BIN.with_name("link_learning")


def design():
    for series, ds in [("A", 60), ("B", 70)]:
        for i, j, mode in product(
            range(1, 4), range(1, 3), ("full", "permanent", "redraw", "frozen", "scramble")
        ):
            seed = 83000 + ds + i
            yield {
                "id": f"{series}-{i}-{j}-{mode}",
                "group": series,
                "seed": seed,
                "family": 8300 + ds + j,
                "n": 256,
                "m": 16384,
                "norm": 0,
                "width": 16,
                "arm": mode if mode in ("frozen", "scramble") else "learn",
                "roles": mode,
            }


def task(s):
    mode = s["roles"] if s["arm"] == "learn" else "redraw"
    return {"job": request(s)[0], "mask_seed": s["seed"] ^ 0x617661696C, "mode": mode}


def run(folder, s):
    data = task(s)
    r = {"spec": s, "input": lab.digest(data), "request_sha": lab.digest(data["job"])}
    try:
        out, cost = lab.execute(data)
        if not cost.get("reason"):
            r.update(
                result=out["native"],
                keys=out["keys"],
                transitions=out["transitions"],
                output=lab.digest(out),
                output_sha=lab.digest(out["native"]),
            )
    except (OSError, ValueError, TypeError, RuntimeError) as err:
        cost = {"reason": "host", "error": repr(err)}
    lab.save(folder / (s["id"] + ".json.gz"), dict(**r, cost=cost))
    return s["id"], cost


def stage(folder, workers):
    folder.mkdir(parents=True)
    jobs = list(design())
    files = [
        HERE / "PLAN.md",
        HERE / "study.py",
        LAB / "density_links/study.py",
        LAB / "density_links/analysis.py",
        LAB / "examples/density_links.rs",
        LAB / "examples/contact_loss.rs",
        LAB / "examples/link_learning.rs",
        LAB / "link_learning/schedule.py",
        LAB / "link_learning/analysis.py",
        LAB / "link_learning/effects.py",
        LAB / "neural_scaling/runner.py",
        LAB / "temporal_access/study.py",
        LAB / "link_stress/analysis.py",
        LAB / "Cargo.toml",
        LAB / "Cargo.lock",
        CORE / "Cargo.toml",
        *(CORE / "src").rglob("*.rs"),
    ]
    manifest = {
        "jobs": jobs,
        "commits": {
            r: subprocess.check_output(
                ["git", "-C", CORE.parent / r, "rev-parse", "HEAD"], text=True
            ).strip()
            for r in lab.REPOS
        },
        "binary": checksum(ENGINE),
        "original": checksum(ORIGINAL),
        "source": {str(x.relative_to(CORE.parent)): checksum(x) for x in files},
        "backend": "CPU",
        "workers": workers,
        "python": platform.python_version(),
        "machine": platform.machine(),
        "rustc": subprocess.check_output(["rustc", "-V"], text=True).strip(),
        "build": "cargo build --offline --locked --release --example contact_loss --example link_learning",
        "address_limit_mib": 2048,
        "wall_limit_s": 90,
    }
    lab.save(folder / "manifest.json.gz", manifest)
    lab.BIN = ENGINE
    with ThreadPoolExecutor(workers) as pool:
        costs = dict(pool.map(lambda s: run(folder, s), jobs))
    failed = {k: v for k, v in costs.items() if v.get("reason")}
    lab.save(folder / "failures.json", failed)
    print(len(costs), "runs", len(failed), "failures", flush=True)
    check(
        not failed and len(costs) == len(jobs) == 60 and checksum(ENGINE) == manifest["binary"],
        "invalid series",
    )


def compare(cases, folder):
    summary = []
    passed = {}
    for group in ("A", "B"):
        sets = defaultdict(list)
        for r in cases:
            if r["group"] == group:
                sets[r["roles"]].append(r)
        ref = sets["full"]
        success = grid(ref, "strict_prior")
        okay = []
        for name, rows in sets.items():
            score = grid(rows, "strict_prior")
            check(score.shape == (3, 2) and len(rows) == 24, "design")
            held = 0
            for a, b in zip(ref, rows, strict=True):
                check(all(a[k] == b[k] for k in ("seed", "family", "cue", "y", "z", "w")), "unpaired")
                held += a["strict_prior"] * b["strict_prior"]
            base = sum(x["strict_prior"] for x in ref)
            if name in ("redraw", "permanent"):
                okay.append(
                    bool(
                        base > 0
                        and held * 2 >= base
                        and all(
                            score.mean() > grid(sets[control], "strict_prior").mean()
                            for control in ("frozen", "scramble")
                        )
                    )
                )
            summary.append(
                dict(
                    group=group,
                    mode=name,
                    cases=len(rows),
                    reference=base,
                    held=held,
                    lost=base - held,
                    gained=sum(x["strict_prior"] for x in rows) - held,
                    **{
                        k: sum(r[k] for r in rows)
                        for k in ("strict_prior", "strict", "clean4", "omit4", "sham", "cut")
                    },
                    **estimate(score - success),
                )
            )
        passed[group] = len(okay) == 2 and all(okay)
    write(folder / "summary.csv", summary)
    lab.save(folder / "gates.json", passed)


def analyze(raw, folder):
    folder.mkdir(parents=True)
    jobs = list(design())
    manifest = lab.load(raw / "manifest.json.gz")
    check(manifest["jobs"] == jobs and not lab.load(raw / "failures.json"), "invalid design")
    tables = defaultdict(list)
    graphs, starts = {}, {}
    lab.BIN = ORIGINAL
    for s in jobs:
        r = lab.load(raw / (s["id"] + ".json.gz"))
        inp = task(s)
        native = r["result"]
        check(
            lab.digest(inp) == r["input"]
            and lab.digest({"native": native, "keys": r["keys"], "transitions": r["transitions"]})
            == r["output"],
            "hash",
        )
        check(len(r["keys"]) == {"full": 0, "permanent": 1, "redraw": 207}[inp["mode"]], "mask count")
        check(not r["keys"] or r["keys"][0] == inp["mask_seed"], "initial outage mask")
        if s["roles"] == "full":
            orig, cost = lab.execute(
                {k: v for k, v in inp["job"].items() if k not in ("contacts", "normalized", "n")}
            )
            check(
                not cost.get("reason")
                and orig == {k: v for k, v in native.items() if k not in ("initial", "degree")},
                "LR-0080",
            )
        t = parse(s, r, graphs)
        row = t["runs"][0]
        if s["roles"] != "full":
            a = starts.setdefault((s["seed"], s["family"]), row["prefix"])
            check(a == row["prefix"], "unpaired initial masks")
        row.update(
            physical_input=r["input"],
            physical_output=r["output"],
            transitions=r["transitions"],
            masks=len(r["keys"]),
            mask_hash=lab.digest(r["keys"]),
        )
        for key, data in t.items():
            tables[key].extend(data)
    for k, data in tables.items():
        write(folder / (k + ".csv.gz"), data)
    lab.save(folder / "manifest.json.gz", manifest)
    compare(tables["cases"], folder)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("results", type=Path)
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--analyze-only", action="store_true")
    args = p.parse_args()
    if not args.analyze_only:
        stage(args.folder, args.workers)
    analyze(args.folder, args.results)
