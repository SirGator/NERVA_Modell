"""Paired physical-table replay of the native separate early release."""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import nullcontext
from itertools import product
from pathlib import Path
from random import Random
import traceback

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from ..recency_replay import study as common

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
ARCHIVE = RESULTS / "observations.json.gz"
SEEDS = tuple(range(95831, 95837))
ARMS = ("intact", "cut", "frozen", "uniform")
CASES = tuple(product(common.bank.ORDERS, SEEDS, ARMS))
NATIVE_PLAN = "b6792837667e2812396a01bf5d495a7203e3c0b2ec1b2af08870b3cfc03687bf"


def sources():
    files = (HERE / "PLAN.md", Path(__file__), HERE / "analysis.py")
    lab = common.bank.plane.viewport.LAB
    return common.sources() | {str(p.relative_to(lab)): fingerprint(p) for p in files}


def initial(seed, arm):
    return common.initial(seed, arm) | {"recency_release": True}


def requested_inventory(cells, contacts):
    return common.INVENTORY | {"cells": cells, "contacts": contacts}


def run(binary, table, samples, seed, arm, inventory):
    random = Random(seed ^ 0xD17E)
    init, prior, practice, history = None, None, [], []
    pose, before = common.bank.CENTER, table.initial
    live = common.live

    with (nullcontext() if arm == "uniform" else live.live.engine.host(binary)) as request:
        if request:
            init = request(initial(seed, arm))
            require(init == inventory, f"changed release inventory: {init}")
            for step, payload in enumerate(samples * 2, 1):
                prior = request(payload)
                live.live.audit.verify_receipt(payload, prior, step, arm == "frozen")
                common.check_credit(arm, None, prior, exposed=True)
                practice.append(prior)
        for n in range(1, common.STEPS + 1):
            tonic = table.coarse[before]
            probes, proposal = [], None
            if request:
                if arm == "intact" and n in common.PROBES:
                    probes = [request({"op": "probe", "tonic": tonic, "cut_recency": cut})
                              for cut in (False, True)]
                proposal = request({"op": "propose", "tonic": tonic})
                if probes:
                    common.fork_integrity(probes, proposal)
                key = live.chosen(proposal, prior, n + 16)
            else:
                key = random.choice(common.KEYS)
            index, actual, target, after, pulses = table.edges[pose, key]
            require(table.coarse[actual] == tonic, "inconsistent edge")
            if request:
                payload = live.feedback(key, pulses)
                previous = prior
                prior = request(payload)
                live.live.audit.verify_receipt(payload, prior, n + 16, arm == "frozen")
                common.check_credit(arm, previous, prior)
            history.append({"step": n, "key": key, "source_step": index, "before": before,
                            "edge_before": actual, "after": after, "proposal": proposal,
                            "receipt": prior, "probes": probes})
            pose, before = target, after
    return {"seed": seed, "order": table.order, "arm": arm, "init": init, "practice": practice, "rows": history}


def measure(binary, signature, folder, jobs, pinned, inventory):
    require(fingerprint(binary) == signature and len(signature) == 64, "different binary")
    require(1 <= jobs <= 6, "worker limit")
    tables, samples, _ = common.inputs()
    folder.mkdir(mode=0o700, parents=True)
    metadata = {"binary": signature, "inventory": inventory, "sources": sources(), "native_plan": NATIVE_PLAN}
    runner.save(folder / "manifest.json", metadata)

    def one(case):
        order, seed, arm = case
        name = f"{order}-{seed}-{arm}"
        try:
            session = run(binary, tables[order], samples, seed, arm, inventory)
            runner.save(folder / (name + ".json.gz"), session)
            if pinned is not None:
                require(runner.encode(pinned[case]) == runner.encode(session), f"non-exact replay {name}")
            print(name, runner.digest(session)[:12], flush=True)
            return session
        except Exception:
            (folder / (name + ".error")).write_text(traceback.format_exc())
            raise

    completed = {}
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        futures = {pool.submit(one, case): case for case in CASES}
        for job in as_completed(futures):
            try:
                completed[futures[job]] = job.result()
            except Exception:
                for pending in futures:
                    pending.cancel()
                raise
    require(sources() == metadata["sources"] and fingerprint(binary) == signature, "modified during measurement")
    return metadata | {"sessions": [completed[case] for case in CASES]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("record", "verify"))
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--cells", type=int, required=True)
    parser.add_argument("--contacts", type=int, required=True)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--jobs", type=int, default=6)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    args = parser.parse_args()
    pinned = None
    if args.command == "record":
        require(not args.archive.exists(), "preserve previous measurement")
    else:
        stored = runner.load(args.archive)
        pinned = dict(zip(CASES, stored["sessions"], strict=True))
    data = measure(args.binary.resolve(), args.sha256, args.work.resolve(), args.jobs, pinned,
                   requested_inventory(args.cells, args.contacts))
    if args.command == "record":
        args.archive.parent.mkdir(exist_ok=True)
        runner.save(args.archive, data)
    require(runner.encode(runner.load(args.archive)) == runner.encode(data), "different replay")
    print("verified", len(data["sessions"]), "release sessions")


if __name__ == "__main__":
    main()
