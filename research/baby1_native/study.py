"""Pair and audit a native Baby-1 tissue in isolated physical desktop loops."""

import argparse
import subprocess
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from multiprocessing import get_context
from pathlib import Path
from tempfile import TemporaryDirectory

from baby0.state import environment, fingerprint, organism
from baby0.vm import ACTIONS, FUNCTIONS, motion, require
from context_desktop_loop import study as desktop
from neural_scaling import runner
from selectivity.tables import write

HERE = Path(__file__).resolve().parent
SEEDS = (90601, 90602)
ARMS = desktop.ARMS
CONTEXTS = tuple(desktop.CONTEXTS)
STAGES = ("sensor", "relay", "receiver", "inhibition", "association", "motor")


def cases():
    return product(SEEDS, CONTEXTS, ARMS)


def readout(result):
    q = result["quorum_us"]
    first = min((t for t in q if t is not None), default=None)
    if first is None or q.count(first) != 1:
        return "wait"
    return ("left", "right", "up", "down", "click", "a", "b")[q.index(first)]


def campaign(root, workers):
    root = root.resolve()
    root.mkdir(mode=0o700)
    sources = (
        "baby1_native/PLAN.md",
        "baby1_native/study.py",
        "examples/baby1_native.rs",
        "context_desktop_loop/study.py",
        "baby0/state.py",
        "baby0/vm.py",
        "relay_transfer/circuit.rs",
        "activity_regulation/circuit.rs",
        "sensor_adaptation/receptors.rs",
    )
    manifest = {
        "commits": {
            key: subprocess.check_output(
                ["git", "-C", str(HERE.parents[2] / key), "rev-parse", "HEAD"],
                text=True,
            ).strip()
            for key in ("NERVA", "NERVA_Modell")
        },
        "environment": environment(),
        "sources": {s: fingerprint(HERE.parent / s) for s in sources},
        "seeds": SEEDS,
        "arms": ARMS,
        "contexts": CONTEXTS,
        "ticks": desktop.STEPS,
        "restart": desktop.RESTART,
        "sim_step_us": 24_000,
    }
    runner.save(root / "manifest.json", manifest)
    with ProcessPoolExecutor(
        max_workers=workers, mp_context=get_context("spawn")
    ) as pool:
        jobs = [
            pool.submit(desktop.collect, root / desktop.name(s, c, a), s, c, a)
            for s, c, a in cases()
        ]
        for job in jobs:
            job.result()


def summarize(records):
    require(len(records) == len(SEEDS) * len(CONTEXTS) * len(ARMS), "campaign size")
    require(
        [(r["seed"], r["context"], r["arm"]) for r in records] == list(cases()),
        "incomplete design",
    )
    require(len({r["cold"] for r in records}) == 1, "cold-boot RGB differs")
    paired = {}
    initial = {}
    initial_sensor = {}
    stats = []
    for r in records:
        seed, context, arm = (r[k] for k in ("seed", "context", "arm"))
        start = r["initial"]
        require(
            initial.setdefault(context, start) == start != r["cold"], "initial frame"
        )
        require(len(r["rows"]) == desktop.STEPS, "ticks")
        current, xy = start, desktop.ORIGIN
        prior = None
        first_changed = None
        events = Counter()
        totals = Counter()
        seen_tiles = set()
        seen_actions = set()
        active = Counter()
        for i, row in enumerate(r["rows"], 1):
            step = row["result"]
            require(
                row["before"] == current and step["step"] == i and step["mode"] == arm,
                "chain",
            )
            act = step["action"]
            require(
                act in ACTIONS and step["native"] == readout(step), "physical readout"
            )
            require(arm == "random" or step["native"] == act, "mixed action choice")
            nodes = tuple(step[k] for k in ("cells", "edges", "topology"))
            require(paired.setdefault(seed, nodes) == nodes, "changed inventory")
            if i == 1:
                prefix = tuple(step["hashes"][:3])
                require(
                    initial_sensor.setdefault((seed, context), prefix) == prefix,
                    "initial sensors",
                )
            require(arm == "joint" or not step["changes"], "frozen weights changed")
            xy, clipped, blocked = motion(xy, act)
            require(
                (list(xy), clipped, blocked)
                == (row["xy"], row["clipped"], row["blocked"]),
                "pointer discrepancy",
            )
            e = row["event"]
            if act == "click":
                require(
                    set(e) == {"click", "used"} and e["click"] in FUNCTIONS,
                    "missing click",
                )
                require(type(e["used"]) is bool, "click outcome")
                if e["used"]:
                    seen_tiles.add(e["click"])
            elif act in {"a", "b"}:
                require(e == {"key": act}, "missing key")
            else:
                require(not e, "unexpected guest event")
            changed = row["after"] != row["before"]
            if first_changed is None and i >= 12 and changed and act != "wait":
                first_changed = i
            if act != "wait":
                seen_actions.add(act)
            events["visible"] += changed
            events["delivered"] += bool(e)
            events["tile_uses"] += e.get("used", False)
            events["effect"] += changed and (act in {"a", "b"} or e.get("used", False))
            events["wait"] += act == "wait"
            events["blocked"] += blocked
            events["weight_changes"] += step["changes"]
            events["ineffective_repeat"] += (
                not changed and act != "wait" and prior == act
            )
            for stage, spikes in zip(STAGES, step["spikes"], strict=True):
                active[stage] += spikes > 0
                totals[stage] += spikes
            prior = act
            current = row["after"]
        branch = r["branch"]
        require(
            (branch and branch["step"]) == first_changed, "stale-image probe selection"
        )
        if branch and branch["step"] < desktop.STEPS:
            require(
                branch["live"] == r["rows"][branch["step"]]["result"],
                "fork live branch",
            )
        table = {
            "seed": seed,
            "context": context,
            "arm": arm,
            "ticks": desktop.STEPS,
            **events,
            "types": len(seen_actions),
            "distinct_tiles": len(seen_tiles),
            **{f"active_{s}": active[s] for s in STAGES},
            **{f"spikes_{s}": totals[s] for s in STAGES},
            "intervention": first_changed,
            **{
                f"fork_{s}": None
                if branch is None
                else branch["live"]["hashes"][k] != branch["previous"]["hashes"][k]
                for k, s in enumerate(STAGES)
            },
            "fork_action": None
            if branch is None
            else branch["live"]["action"] != branch["previous"]["action"],
        }
        stats.append(table)
    require(len(set(initial.values())) == len(CONTEXTS), "changed context missing")
    require(len(set(paired.values())) == len(SEEDS), "network seeds are copies")
    return stats


def export(private, out):
    manifest = runner.load(private / "manifest.json")
    require(manifest["environment"] == environment(), "model or guest changed")
    for path, digest in manifest["sources"].items():
        require(fingerprint(HERE.parent / path) == digest, f"source changed: {path}")
    runs = [
        runner.load(private / desktop.name(s, c, a) / "evidence.json.gz")
        for s, c, a in cases()
    ]
    out.mkdir(exist_ok=False, parents=True)
    runner.save(out / "observations.json.gz", {"manifest": manifest, "records": runs})
    write(out / "sessions.csv", summarize(runs))


def verify(out, private):
    bundle = runner.load(out / "observations.json.gz")
    table = summarize(bundle["records"])
    with TemporaryDirectory() as name:
        tmp = Path(name)
        write(tmp / "sessions.csv", table)
        require(
            (tmp / "sessions.csv").read_bytes() == (out / "sessions.csv").read_bytes(),
            "table",
        )
        if private:
            require(
                bundle["manifest"]["environment"] == environment(),
                "model or guest changed",
            )
            for r in bundle["records"]:
                ident = desktop.name(r["seed"], r["context"], r["arm"])
                folder = tmp / ident
                folder.mkdir()
                frames = private / ident / "frames"
                config = desktop.model_config(r["seed"], r["arm"])
                with organism(folder, config, None) as model:
                    for i, row in enumerate(r["rows"], 1):
                        require(
                            model.step(desktop.read_rgb(frames, row["before"]))
                            == row["result"],
                            "native replay changed",
                        )
                        if i == desktop.RESTART:
                            require(
                                model.save(folder / "mid.ndm") == r["restart"],
                                "checkpoint",
                            )
                        if r["branch"] and i == r["branch"]["step"]:
                            require(
                                model.save(folder / "fork.ndm") == r["branch"]["state"],
                                "fork",
                            )
                    require(model.save(folder / "final.ndm") == r["final"], "end state")
                if r["branch"]:
                    row = r["rows"][r["branch"]["step"] - 1]
                    for k, image in (("live", "after"), ("previous", "before")):
                        branch = folder / k
                        branch.mkdir()
                        with organism(branch, config, folder / "fork.ndm") as model:
                            require(
                                model.step(desktop.read_rgb(frames, row[image]))
                                == r["branch"][k],
                                "image fork changed",
                            )
    print(
        len(table),
        "sessions verified",
        "with exact native replay" if private else "from archive",
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    subs = p.add_subparsers(dest="cmd", required=True)
    run = subs.add_parser("run")
    run.add_argument("root", type=Path)
    run.add_argument("--workers", type=int, choices=range(1, 4), default=3)
    publish = subs.add_parser("export")
    publish.add_argument("private", type=Path)
    publish.add_argument("out", type=Path)
    audit = subs.add_parser("verify")
    audit.add_argument("out", type=Path)
    audit.add_argument("--private", type=Path)
    o = p.parse_args()
    if o.cmd == "run":
        campaign(o.root, o.workers)
    elif o.cmd == "export":
        export(o.private, o.out)
    else:
        verify(o.out, o.private)


if __name__ == "__main__":
    main()
