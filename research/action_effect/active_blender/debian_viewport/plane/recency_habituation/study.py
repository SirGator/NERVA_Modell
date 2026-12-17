"""Replay physical Blender transitions with native contact-local habituation."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
from itertools import product
from pathlib import Path
from random import Random

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from ..recency_replay import study as common
from ..recency_release import study as release
from ..transition_transfer import capture as transfer, verify as optics

SEEDS = tuple(range(95841, 95847))
ARMS = ("standard", "habituating", "attenuated", "frozen", "random")
SCENES = ("original", "mirror")
CASES = tuple(product(SCENES, SEEDS, ARMS))
PROBES = (1, 8, 24, 64)
INVENTORY = release.requested_inventory(13107, 1221984)
MIRROR = "01f9c8cdf772153e8f7320a2a3f96a619b2f5fa575c4b019c5831295dddf538d"


def inputs():
    original, practice, _ = common.inputs()
    require(fingerprint(transfer.ARCHIVE) == MIRROR, "changed mirror observations")
    mirror = runner.load(transfer.ARCHIVE)
    _, stats = optics.evaluate(mirror)
    require(stats["optical_gate"] and stats["phasic_gate"], "unverified mirror")
    forward = next(session for session in mirror["sessions"] if session["order"] == "forward")
    tables = {"original": original["forward"], "mirror": common.Table(mirror, forward)}
    original_start = tables["original"].coarse[tables["original"].initial]
    mirror_start = tables["mirror"].coarse[tables["mirror"].initial]
    require(original_start == practice[0]["tonic"] and mirror_start != original_start,
            "changed original control or missing held-out start")
    return tables, practice


def run(binary, table, practice, scene, seed, arm):
    path = common.live
    pose, before = common.bank.CENTER, table.initial
    random = Random(seed ^ 0xD17E)
    native = arm != "random"
    learning = arm != "frozen"
    probe_arm = native and learning
    credit = "standard" if not learning else arm
    initial = None
    warm, history = [], []
    with (path.live.engine.host(binary) if native else nullcontext()) as request:
        if native:
            initial = request(release.initial(seed, "intact" if learning else "frozen") |
                              {"recency_credit": credit})
            require(initial == INVENTORY, "changed cells, contacts or protocol time")
            for n, exposure in enumerate(practice * 2, 1):
                receipt = request(exposure)
                path.live.audit.verify_receipt(exposure, receipt, n, not learning)
                common.check_credit(arm, None, receipt, exposed=True)
                warm.append(receipt)
        previous = warm[-1] if native else None
        for n in range(1, common.STEPS + 1):
            tonic = table.coarse[before]
            probes, proposal, receipt = [], None, None
            if native:
                if probe_arm and n in PROBES:
                    probes = [request({"op": "probe", "tonic": tonic, "cut_recency": cut})
                              for cut in (False, True)]
                proposal = request({"op": "propose", "tonic": tonic})
                if probes:
                    common.fork_integrity(probes, proposal)
                key = path.chosen(proposal, previous, n + len(warm))
            else:
                key = random.choice(common.KEYS)
            index, observed_before, target, after, pulses = table.edges[pose, key]
            require(table.coarse[observed_before] == tonic, "inconsistent physical edge")
            if native:
                payload = path.feedback(key, pulses)
                receipt = request(payload)
                path.live.audit.verify_receipt(payload, receipt, n + len(warm), not learning)
                common.check_credit(arm, previous, receipt)
                previous = receipt
            history.append({"step": n, "key": key, "source_step": index, "pose": pose,
                            "target": target, "before": before, "edge_before": observed_before,
                            "after": after, "proposal": proposal, "receipt": receipt,
                            "probes": probes})
            pose, before = target, after
    return {"scene": scene, "seed": seed, "arm": arm, "init": initial,
            "practice": warm, "rows": history}


def early(proposal, port):
    quorum, prepared = proposal["quorum_us"][port], proposal["prepared_us"][port]
    return quorum is not None and prepared is not None and quorum - prepared < 20_000


def quantify(session, table):
    seen, visited = set(), {common.bank.CENTER}
    counts = Counter(dict.fromkeys(("movements", "waits", "ineffective", "eligible_new",
                                    "early_new", "eligible_known", "delayed_known",
                                    "cut_new", "cut_known"), 0))
    for row in session["rows"]:
        position, target, key = tuple(row["pose"]), tuple(row["target"]), row["key"]
        proposal = row["proposal"]
        if proposal:
            for port, direction in enumerate(common.KEYS):
                edge = table.edges[position, direction]
                if edge[2] == position or not edge[4]:
                    continue
                known = (position, direction) in seen
                available = early(proposal, port)
                counts["eligible_known" if known else "eligible_new"] += 1
                counts["delayed_known" if known else "early_new"] += (
                    proposal["quorum_us"][port] is not None and not available if known else available)
                if row["probes"] and not available and early(row["probes"][1], port):
                    counts["cut_known" if known else "cut_new"] += 1
        if key == "wait":
            counts["waits"] += 1
        elif position == target:
            counts["ineffective"] += 1
        else:
            counts["movements"] += 1
            seen.add((position, key))
            visited.add(target)
    return {"scene": session["scene"], "seed": session["seed"], "arm": session["arm"],
            "positions": len(visited), "transitions": len(seen), **counts}


def greater_rate(a, b, count, total, strict):
    if not (a[total] and b[total]):
        return False
    left, right = a[count] * b[total], b[count] * a[total]
    return left > right if strict else left >= right


def summary(sessions, tables):
    rows = [quantify(session, tables[session["scene"]]) for session in sessions]
    by_case = {(row["scene"], row["seed"], row["arm"]): row for row in rows}
    gates = {}
    for scene in SCENES:
        gates[scene] = {"specificity": 0, "exploration": 0}
        for seed in SEEDS:
            get = lambda arm: by_case[scene, seed, arm]
            a = get("habituating")
            gates[scene]["specificity"] += all(
                greater_rate(a, get(arm), "early_new", "eligible_new", True) and
                greater_rate(a, get(arm), "delayed_known", "eligible_known", False)
                for arm in ("standard", "attenuated"))
            gates[scene]["exploration"] += (
                all(a["positions"] > get(arm)["positions"] and
                    a["transitions"] > get(arm)["transitions"] for arm in ARMS if arm != "habituating")
                and a["movements"] >= get("random")["movements"])
    return {"sessions": rows, "gates_ge_4_of_6": gates}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--verify-against", type=Path)
    parser.add_argument("--jobs", type=int, default=6, choices=range(1, 9))
    args = parser.parse_args()
    binary = args.binary.resolve()
    require(len(args.sha256) == 64 and fingerprint(binary) == args.sha256, "different binary")
    tables, practice = inputs()
    args.output.mkdir(mode=0o700, parents=True)
    saved = runner.load(args.verify_against / "manifest.json") if args.verify_against else None
    manifest = {"binary": args.sha256, "code": fingerprint(Path(__file__)), "original": common.BANK,
                "mirror": MIRROR, "practice": common.WARM, "cases": CASES, "inventory": INVENTORY}
    runner.save(args.output / "manifest.json", manifest)
    if saved is not None:
        require(runner.encode(saved) == runner.encode(manifest), "different replay manifest")

    def one(case):
        name = "-".join(map(str, case)) + ".json.gz"
        scene, seed, arm = case
        session = run(binary, tables[scene], practice, scene, seed, arm)
        runner.save(args.output / name, session)
        if args.verify_against:
            require(runner.encode(runner.load(args.verify_against / name)) == runner.encode(session),
                    f"different replay {name}")
        print(name, runner.digest(session)[:12], flush=True)
        return session

    with ThreadPoolExecutor(args.jobs) as executor:
        sessions = list(executor.map(one, CASES))
    report = summary(sessions, tables) | {"manifest": manifest,
                                        "observations_sha256": runner.digest(sessions)}
    runner.save(args.output / "summary.json", report)
    print(report["gates_ge_4_of_6"], flush=True)


if __name__ == "__main__":
    main()
