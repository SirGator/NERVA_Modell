"""Exact native motor decisions over two distinct complete physical observation tables."""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import nullcontext
from itertools import product
from pathlib import Path
from random import Random
from time import monotonic
import traceback

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from ..live_choice import capture as live, replay as pilot
from ..transition_bank import capture as bank, export, verify as optics

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
ARCHIVE = RESULTS / "observations.json.gz"
SEEDS = tuple(range(95801, 95807))
ARMS = ("intact", "cut", "motor_only", "frozen", "uniform")
KEYS = ("left", "right", "down", "up")
PROBES = (1, 2, 8, 16, 32, 64)
STEPS = 64
CASES = tuple(product(bank.ORDERS, SEEDS, ARMS))
INVENTORY = live.INVENTORY | {"cells": 13135, "contacts": 1222040}
BANK = "f22f33338cd356a5d12e5c04a11ed5d25316b4261c65dbfb1e9f51509a141ddc"
WARM = "982f9c96de0dbd3c97a055be024ba48a18841bd3405058fb5f1026e0ba0c4c0a"
PLAN = "03e9df42fa92e11df0a0ee35eda11ea7f09e15d2ba8ffc1d69a4a4fb9c6f2f69"


def sources():
    files = (Path(__file__), HERE / "PLAN.md", Path(live.__file__), Path(pilot.__file__),
             Path(live.live.__file__), Path(live.live.audit.__file__), Path(live.live.engine.__file__),
             bank.ARCHIVE, live.ARCHIVE, Path(optics.__file__))
    return {str(p.relative_to(bank.plane.viewport.LAB)): fingerprint(p) for p in files}


class Table:
    def __init__(self, dataset, session):
        self.order = session["order"]
        self.first = export.audit(session)
        self.initial = self.first[bank.CENTER]
        self.coarse = dataset["coarse"]
        self.edges = {}
        pairs = {tuple(p["pair"]): p["pulse"] for p in dataset["phasic"]}
        for row in export.history(session):
            before, after = row["before"], row["after"]
            pose, target = tuple(row["before_pose"]), tuple(row["after_pose"])
            require(self.coarse[self.first[pose]] == self.coarse[before] and
                    self.coarse[self.first[target]] == self.coarse[after], "history-dependent tonic input")
            self.edges[pose, row["key"]] = (row["step"], before, target, after, pairs[before, after])


def inputs():
    require(fingerprint(bank.ARCHIVE) == BANK and fingerprint(live.ARCHIVE) == WARM and KEYS == live.KEYS,
            "changed physical inputs")
    data = runner.load(bank.ARCHIVE)
    _, stats = optics.evaluate(data)
    require(stats["phasic_gate"] and stats["optical_gate"], "unverified physical sources")
    samples = runner.load(live.ARCHIVE)["samples"]
    trained = pilot.validate_exposure(samples)
    tables = {s["order"]: Table(data, s) for s in data["sessions"]}
    require(all(t.coarse[t.initial] == samples[0]["tonic"] for t in tables.values()), "different start code")
    return tables, samples, trained


def initial(seed, arm):
    require(arm in ARMS[:-1], "not a native control")
    return live.initial("frozen" if arm == "frozen" else "intact") | {
        "seed": seed, "recency": "intact" if arm == "frozen" else arm}


def fork_integrity(probes, continuous):
    normal, cut = probes
    require(normal == continuous | {"op": "probe"}, "probe diverges from original state")
    require(normal["recency"]["features"] == cut["recency"]["features"] and
            not any(cut["recency"]["inhibition"]), "incorrect fork intervention")
    upstream = ("op", "opportunity", "prepared_us", "forecast", "ready_us", "opponent_us",
                "matches", "trace_copy", "trace_latches", "outcome", "changes")
    require(all(normal[k] == cut[k] for k in upstream), "changed upstream pathway")
    live.live.audit.action(cut)


def check_credit(arm, previous, response, exposed=False):
    """External failure interlock, never sent to the organism or used to select an action."""
    current = response["recency"]
    mass, changes = current["weight"], current["changes"]
    require(len(mass) == len(changes) == len(KEYS) and all(0 <= w <= 1536 * 0.0054 for w in mass),
            "invalid inhibitory mass")
    if exposed or arm in ("frozen", "cut"):
        require(not any(mass) and not any(changes), "unexpected acquisition before free choice or in controls")
        return
    old = previous["recency"]["weight"]
    eligible = response["motor"] if response["copy"] and response["sensory"] else None
    if not any(old):
        expected = set() if eligible is None else {eligible}
        require({i for i, w in enumerate(mass) if w} == expected and
                {i for i, n in enumerate(changes) if n} == expected,
                "credit outside the first confirmed motor channel")
    # The Rust host accumulates hundreds of f32 weights. Compare their decay up to summation error.
    require(all(i == eligible or abs(w - 0.92 * old[i]) <= 0.00005 for i, w in enumerate(mass)),
            "ineligible motor channel failed the local decay check")


def run(binary, table, samples, seed, arm):
    random = Random(seed ^ 0xD17E)
    init, prior, practice, history = None, None, [], []
    pose, before = bank.CENTER, table.initial
    with (nullcontext() if arm == "uniform" else live.live.engine.host(binary)) as request:
        if request:
            init = request(initial(seed, arm))
            require(init == INVENTORY, f"changed inventory: {init}")
            for step, payload in enumerate(samples * 2, 1):
                prior = request(payload)
                live.live.audit.verify_receipt(payload, prior, step, arm == "frozen")
                check_credit(arm, None, prior, exposed=True)
                practice.append(prior)
        for n in range(1, STEPS + 1):
            tonic = table.coarse[before]
            probes, proposal = [], None
            if request:
                if arm == "intact" and n in PROBES:
                    probes = [request({"op": "probe", "tonic": tonic, "cut_recency": cut}) for cut in (False, True)]
                proposal = request({"op": "propose", "tonic": tonic})
                if probes:
                    fork_integrity(probes, proposal)
                key = live.chosen(proposal, prior, n + 16)
            else:
                key = random.choice(KEYS)
            index, actual, target, after, pulses = table.edges[pose, key]
            require(table.coarse[actual] == tonic, "inconsistent edge")
            if request:
                payload = live.feedback(key, pulses)
                previous = prior
                prior = request(payload)
                live.live.audit.verify_receipt(payload, prior, n + 16, arm == "frozen")
                check_credit(arm, previous, prior)
            history.append({"step": n, "key": key, "source_step": index, "before": before,
                            "edge_before": actual, "after": after, "proposal": proposal,
                            "receipt": prior, "probes": probes})
            pose, before = target, after
    return {"seed": seed, "order": table.order, "arm": arm, "init": init, "practice": practice, "rows": history}


def measure(binary, signature, folder, jobs, pinned):
    require(fingerprint(binary) == signature and len(signature) == 64, "different binary")
    require(1 <= jobs <= 12, "worker limit")
    tables, samples, _ = inputs()
    folder.mkdir(mode=0o700, parents=True)
    metadata = {"binary": signature, "sources": sources(), "plan": PLAN}
    runner.save(folder / "manifest.json", metadata)

    def one(case):
        order, seed, arm = case
        name = f"{order}-{seed}-{arm}"
        started = monotonic()
        try:
            session = run(binary, tables[order], samples, seed, arm)
            runner.save(folder / (name + ".json.gz"), session)
            if pinned is not None:
                require(runner.encode(pinned[case]) == runner.encode(session), f"non-exact replay {name}")
            print(name, round(monotonic() - started, 2), runner.digest(session)[:12], flush=True)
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


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("record", "verify"))
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--sha256", required=True)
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
    data = measure(args.binary.resolve(), args.sha256, args.work.resolve(), args.jobs, pinned)
    if args.command == "record":
        args.archive.parent.mkdir(exist_ok=True)
        runner.save(args.archive, data)
    require(runner.encode(runner.load(args.archive)) == runner.encode(data), "different replay")
    print("verified", len(data["sessions"]), "sessions")
