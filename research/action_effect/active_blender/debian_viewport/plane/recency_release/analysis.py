"""Observer-only scoring of the separate release and its paired forks."""

import argparse
from itertools import product
from pathlib import Path
from random import Random

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner
from selectivity.tables import write

from ..recency_replay import analysis as old
from . import study as s

RAMP_SUMMARY = "e8c96eb3e4d59c4f995da2a973c4e881e86c25148398c40bef5a46a6beabb6c1"
FALLBACK_US = 20_000
EARLY_US = 4_000


def contrast(probes, continuous, case):
    s.common.fork_integrity(probes, continuous)
    normal, cut = probes
    intact_clock = old.competition(normal)
    cut_clock = old.competition(cut)
    record = case | {
        "changed_action": int(normal["action"] != cut["action"]),
        "changed_quorum": int(normal["quorum_us"] != cut["quorum_us"]),
        "intact_action": normal["action"],
        "cut_action": cut["action"],
        "near_created": int(intact_clock["near"] and not cut_clock["near"]),
        "near_removed": int(cut_clock["near"] and not intact_clock["near"]),
        "wait_created": int(normal["action"] == "wait" and cut["action"] != "wait"),
        "wait_removed": int(cut["action"] == "wait" and normal["action"] != "wait"),
        "late_ports": 0,
    }
    for i, key in enumerate(s.common.KEYS):
        a, b = normal["quorum_us"][i], cut["quorum_us"][i]
        prep = normal["prepared_us"][i]
        late = a is not None and b is not None and prep is not None and (
            a - prep == FALLBACK_US and b - prep == EARLY_US
        )
        record |= {key + "_prepared_us": prep, key + "_intact_us": a, key + "_cut_us": b,
                   key + "_late": int(late)}
        record["late_ports"] += late
    return record


def trace(session, table, samples, trained, inventory):
    common = s.common
    native = session["arm"] != "uniform"
    arm = session["arm"]
    require(session["init"] == (inventory if native else None)
            and len(session["rows"]) == common.STEPS, "different inventory or session duration")
    require(native or not session["practice"], "random controller trained")
    previous = None
    if native:
        for i, (payload, response) in enumerate(zip(samples * 2, session["practice"], strict=True), 1):
            common.live.live.audit.verify_receipt(payload, response, i, arm == "frozen")
            common.check_credit(arm, None, response, exposed=True)
            previous = response

    rng = Random(session["seed"] ^ 0xD17E)
    ids = {k: session[k] for k in ("order", "seed", "arm")}
    before, pose = table.initial, common.bank.CENTER
    known, edges, records, probes = {pose}, set(), [], []
    for n, row in enumerate(session["rows"], 1):
        case = ids | {"free": n}
        key = row["key"]
        step, actual, target, after, pulses = table.edges[pose, key]
        require(row["step"] == n and row["before"] == before and row["source_step"] == step
                and row["edge_before"] == actual and row["after"] == after
                and table.coarse[actual] == table.coarse[before], "source transition mismatch")
        proposal, receipt, forks = row["proposal"], row["receipt"], row["probes"]
        require(len(forks) == (2 if arm == "intact" and n in common.PROBES else 0), "unpaired probe")
        if native:
            require(common.live.chosen(proposal, previous, n + 16) == key, "changed native decision")
            if forks:
                probes.append(contrast(forks, proposal, case))
            payload = common.live.feedback(key, pulses)
            common.live.live.audit.verify_receipt(payload, receipt, n + 16, arm == "frozen")
            common.check_credit(arm, previous, receipt)
            if arm in ("cut", "frozen"):
                require(not any(proposal["recency"]["inhibition"]), "control inhibition")
            previous = receipt
        else:
            require(proposal is None and receipt is None and rng.choice(common.KEYS) == key,
                    "random sequence changed")
        prior = records[-1] if records else None
        moved = pose != target
        blocked = not moved and key != "wait"
        record = case | {
            "source_step": step, "key": key, "x": pose[0], "y": pose[1],
            "x_after": target[0], "y_after": target[1], "pixels_spliced": int(before != actual),
            "pulses": len(pulses), "moved": int(moved), "wait": int(key == "wait"),
            "blocked": int(blocked),
            "repeated": int(bool(blocked and prior and prior["blocked"] and prior["key"] == key)),
            "repeated_key": int(bool(prior and prior["key"] == key and key != "wait")),
            "returns": int(bool(moved and prior and (prior["x"], prior["y"]) == target)),
            "new_view": int(target not in known), "new_edge": int(moved and (pose, target) not in trained | edges),
        }
        if native:
            record.update(old.timing(proposal, receipt))
        records.append(record)
        known.add(target)
        if moved:
            edges.add((pose, target))
        pose, before = target, after
    return records, probes


def gates_by_start(scores):
    index = {(r["order"], r["seed"], r["arm"]): r for r in scores}
    gates = []
    for order, seed in product(s.common.bank.ORDERS, s.SEEDS):
        intact, *controls = [index[order, seed, a] for a in s.ARMS]
        views = all(intact["views"] > c["views"] for c in controls)
        paths = all(intact["new_edges"] > c["new_edges"] for c in controls)
        moves = intact["moves"] >= controls[-1]["moves"]
        gates.append({"order": order, "seed": seed, "more_views": int(views), "more_paths": int(paths),
                      "not_fewer_moves": int(moves), "joint": int(views and paths and moves)})
    return gates


def evaluate(bundle, ramp):
    require(fingerprint(ramp) == RAMP_SUMMARY, "changed ramp comparison")
    baseline = runner.load(ramp)
    sessions = bundle["sessions"]
    require(bundle["sources"] == s.sources() and bundle["native_plan"] == s.NATIVE_PLAN,
            "changed measurement or release plan")
    require(tuple((r["order"], r["seed"], r["arm"]) for r in sessions) == s.CASES, "missing or duplicated arm")
    tables, samples, trained = s.common.inputs()
    scores, steps, probes = [], [], []
    for session in sessions:
        records, contrasts = trace(session, tables[session["order"]], samples, trained, bundle["inventory"])
        scores.append(old.window(records, slice(None)))
        probes.extend(contrasts)
        steps.extend(records)
    gates = gates_by_start(scores)
    totals = {}
    for order in s.common.bank.ORDERS:
        selected = [r for r in gates if r["order"] == order]
        paired = [r for r in probes if r["order"] == order]
        require(len(selected) == 6 and len(paired) == 36, "missing matched contexts")
        joint = sum(r["joint"] for r in selected)
        totals[order] = {"joint": joint, "pass": joint >= 4, "fork_pairs": len(paired), "arms": {}}
        totals[order].update({k: sum(p[k] for p in paired) for k in
                              ("changed_action", "changed_quorum", "near_created", "near_removed",
                               "wait_created", "wait_removed", "late_ports")})
        witnesses = [p for p in paired if p["changed_action"] and p["late_ports"]]
        totals[order]["late_choice_cases"] = len(witnesses)
        for arm in s.ARMS:
            records = [r for r in scores if r["order"] == order and r["arm"] == arm]
            metrics = ("n", *old.MEASURES, "x_width", "y_width", "motor_diversity", "pixels_spliced")
            if arm != "uniform":
                metrics += ("near_tie", "no_quorum", "updates", "trace_updates")
            totals[order]["arms"][arm] = {k: sum(r[k] for r in records) for k in metrics}
        historical = baseline["by_order"][order]["arms"]["intact"]
        intact = totals[order]["arms"]["intact"]
        require(intact["n"] == historical["n"] == 384, "different ramp comparison denominator")
        totals[order]["ramp"] = {
            "n": historical["n"], "near_tie": historical["near_tie"], "wait": historical["wait"],
            "paired_new_near": baseline["by_order"][order]["new_near"],
            "near_delta": intact["near_tie"] - historical["near_tie"],
            "fewer_near": intact["near_tie"] < historical["near_tie"],
        }
    native = sum(r["arm"] != "uniform" for r in steps)
    practice = sum(len(r["practice"]) for r in sessions)
    require((len(sessions), len(steps), native, practice, len(probes)) == (48, 3072, 2304, 576, 72),
            "changed complete protocol totals")
    summary = {"sessions": len(sessions), "free": len(steps), "native_free": native, "practice": practice,
               "fork_pairs": len(probes), "binary": bundle["binary"], "scenes": 1,
               "source_trace_verified": True, "native_receipts_verified": True, "paired_upstream_verified": True,
               "ramp_is_different_seeds": True, "by_order": totals}
    return {"steps.csv.gz": steps, "sessions.csv": scores, "probes.csv": probes, "gates.csv": gates}, summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("write", "verify"))
    parser.add_argument("--archive", type=Path, default=s.ARCHIVE)
    parser.add_argument("--ramp", type=Path, default=s.common.RESULTS / "summary.json")
    args = parser.parse_args()
    outputs, summary = evaluate(runner.load(args.archive), args.ramp)
    mark = s.RESULTS / "summary.json"
    if args.command == "write":
        require(not mark.exists(), "preserve previous analysis")
        for name, rows in outputs.items():
            write(s.RESULTS / name, rows)
        runner.save(mark, summary)
    require(runner.load(mark) == summary, "changed aggregate counts")
    if args.command == "verify":
        from tempfile import TemporaryDirectory
        with TemporaryDirectory(prefix="recency-release-analysis-") as work:
            for name, rows in outputs.items():
                target = Path(work) / name
                write(target, rows)
                require(target.read_bytes() == (s.RESULTS / name).read_bytes(), "changed analysis output")
    print(summary)


if __name__ == "__main__":
    main()
