"""Observer-only scoring, timeline diagnostics and paired intervention checks."""

import argparse
from itertools import product
from pathlib import Path
from random import Random
from statistics import median
from tempfile import TemporaryDirectory

from baby0.vm import require
from neural_scaling import runner
from selectivity.tables import write

from . import study as s


BINARY = "0e543e0aa51b33ad4fc73c004cf7218316ca954e7c736af67601761c01ff906c"
PORTS = tuple(enumerate(s.KEYS))
MEASURES = ("views", "new_edges", "moves", "wait", "blocked", "repeated", "returns")


def competition(proposal):
    """Classify by measured latency relative to each port's own preparation, without re-voting."""
    ranked = sorted((t, p) for p, t in enumerate(proposal["quorum_us"]) if t is not None)
    gap = ranked[1][0] - ranked[0][0] if len(ranked) >= 2 else None
    small = gap is not None and gap < 50
    result = {"gap_us": gap, "near": int(small), "silent": int(not ranked)}
    for index, label in enumerate(("leader", "second")):
        name, time, offset, slot = None, None, None, None
        if index < len(ranked):
            time, port = ranked[index]
            name = s.KEYS[port]
            offset = time - proposal["prepared_us"][port] - 4000
            if offset in range(100, 821, 90):
                slot = 1 + (offset - 100) // 90
        result.update({label: name, label + "_us": time, label + "_offset_us": offset, label + "_ramp": slot})
    result["near_ramp"] = int(small and any(result[k] for k in ("leader_ramp", "second_ramp")))
    require((proposal["action"] == "wait") == (small or not ranked), "unexpected choice threshold")
    return result


def timing(proposal, receipt):
    local = proposal["recency"]
    report = receipt["recency"]
    require(0 <= local["features"] <= 1536 and len(local["inhibition"]) == 4 and
            all(x >= 0 for x in local["inhibition"]), "invalid recency inputs")
    values = {"features": local["features"], "updates": receipt["changes"],
              "trace_updates": sum(report["changes"]), "brakes": len(proposal["outcome"]["brake"])}
    require(values["trace_updates"] <= values["updates"], "inconsistent synaptic totals")
    for port, key in PORTS:
        values.update({key + "_prepared_us": proposal["prepared_us"][port],
                       key + "_ready_us": proposal["ready_us"][port],
                       key + "_quorum_us": proposal["quorum_us"][port],
                       key + "_inhibition": local["inhibition"][port],
                       key + "_weight": report["weight"][port],
                       key + "_updates": report["changes"][port]})
    return values | competition(proposal)


def contrast(probes, continuous, case):
    s.fork_integrity(probes, continuous)
    normal, cut = probes
    key = lambda a: "wait" if a == "wait" else s.KEYS[a]
    result = case | {"intact": key(normal["action"]), "cut": key(cut["action"]),
                     "changed_action": int(normal["action"] != cut["action"]),
                     "changed_time": int(normal["quorum_us"] != cut["quorum_us"]),
                     "features": normal["recency"]["features"],
                     "inhibition": sum(normal["recency"]["inhibition"])}
    for port, name in PORTS:
        result[name + "_us"] = normal["quorum_us"][port]
        result[name + "_cut_us"] = cut["quorum_us"][port]
    result.update(competition(normal))
    result.update({"cut_" + field: value for field, value in competition(cut).items()})
    result["new_near"] = int(result["near"] and cut["action"] != "wait")
    result["new_near_ramp"] = int(result["new_near"] and result["near_ramp"])
    return result


def trace(session, table, samples, trained):
    order, arm, seed = session["order"], session["arm"], session["seed"]
    native = arm != "uniform"
    require(session["init"] == (s.INVENTORY if native else None) and len(session["rows"]) == s.STEPS,
            "different inventory or session duration")
    require(native or not session["practice"], "random controller trained")
    previous = None
    if native:
        for i, (payload, receipt) in enumerate(zip(samples * 2, session["practice"], strict=True), 1):
            s.live.live.audit.verify_receipt(payload, receipt, i, arm == "frozen")
            s.check_credit(arm, None, receipt, exposed=True)
            previous = receipt

    random = Random(seed ^ 0xD17E)
    identifiers = {"order": order, "seed": seed, "arm": arm}
    before, pose = table.initial, s.bank.CENTER
    known, edges, records, comparisons = {pose}, set(), [], []
    for n, row in enumerate(session["rows"], 1):
        case = identifiers | {"free": n}
        key = row["key"]
        step, actual, target, after, pulses = table.edges[pose, key]
        require(row["step"] == n and row["before"] == before and row["source_step"] == step and
                row["edge_before"] == actual and row["after"] == after and
                table.coarse[actual] == table.coarse[before], "source transition mismatch")
        proposal, receipt, forks = row["proposal"], row["receipt"], row["probes"]
        require(len(forks) == (2 if arm == "intact" and n in s.PROBES else 0), "unpaired probe")
        if native:
            require(s.live.chosen(proposal, previous, n + 16) == key, "changed native decision")
            if forks:
                comparisons.append(contrast(forks, proposal, case))
            payload = s.live.feedback(key, pulses)
            s.live.live.audit.verify_receipt(payload, receipt, n + 16, arm == "frozen")
            s.check_credit(arm, previous, receipt)
            if arm == "motor_only":
                require(proposal["recency"]["features"] == 112, "nonconstant control")
            if arm in ("cut", "frozen"):
                require(not any(proposal["recency"]["inhibition"]), "unexpected inhibition")
            previous = receipt
        else:
            require(proposal is None and receipt is None and random.choice(s.KEYS) == key, "random sequence changed")
        prior = records[-1] if records else None
        moved = pose != target
        blocked = not moved and key != "wait"
        record = case | {"source_step": step, "key": key, "x": pose[0], "y": pose[1],
                         "x_after": target[0], "y_after": target[1], "pixels_spliced": int(before != actual),
                         "pulses": len(pulses), "moved": int(moved), "wait": int(key == "wait"),
                         "blocked": int(blocked),
                         "repeated": int(bool(blocked and prior and prior["blocked"] and prior["key"] == key)),
                         "repeated_key": int(bool(prior and prior["key"] == key and key != "wait")),
                         "returns": int(bool(moved and prior and (prior["x"], prior["y"]) == target)),
                         "new_view": int(target not in known),
                         "new_edge": int(moved and (pose, target) not in trained | edges)}
        if native:
            record.update(timing(proposal, receipt))
        records.append(record)
        known.add(target)
        if moved:
            edges.add((pose, target))
        pose, before = target, after
    return records, comparisons


def window(records, extent):
    """The first appearance of a directed path always uses the complete prior history."""
    part = records[extent]
    first = part[0]
    views = {(first["x"], first["y"])} | {(r["x_after"], r["y_after"]) for r in part}
    edges = {(r["x"], r["y"], r["x_after"], r["y_after"]) for r in part if r["moved"]}
    count = lambda key: sum(r[key] for r in part)
    result = {k: first[k] for k in ("order", "seed", "arm")}
    result.update(first=first["free"], last=part[-1]["free"], n=len(part), views=len(views),
                  x_width=len({x for x, _ in views}), y_width=len({y for _, y in views}),
                  first_visits=count("new_view"), edges=len(edges), new_edges=count("new_edge"),
                  moves=count("moved"), motor_diversity=len({r["key"] for r in part} - {"wait"}))
    result.update({k: count(k) for k in ("blocked", "repeated", "repeated_key", "wait", "returns", "pixels_spliced")})
    result.update({k: sum(r["key"] == k for r in part) for k in s.KEYS})
    require(result["moves"] + result["wait"] + result["blocked"] == len(part) and
            sum(result[k] for k in s.KEYS) + result["wait"] == len(part), "wrong opportunity denominator")
    if result["arm"] != "uniform":
        times = [sorted(r[key + "_quorum_us"] for key in s.KEYS if r[key + "_quorum_us"] is not None)
                 for r in part]
        result.update(brakes=count("brakes"), updates=count("updates"), trace_updates=count("trace_updates"),
                      all_ports=sum(len(ts) == 4 for ts in times), no_quorum=sum(not ts for ts in times),
                      near_tie=sum(len(ts) >= 2 and ts[1] - ts[0] < 50 for ts in times),
                      median_features=median(r["features"] for r in part),
                      not_earliest_prepared=sum(r["key"] != min(s.KEYS, key=lambda k: r[k + "_prepared_us"])
                                                   for r in part if r["key"] != "wait"))
        result["narrow_with_ramp"] = count("near_ramp")
        require(result["no_quorum"] + result["near_tie"] == result["wait"] and
                result["near_tie"] == count("near") and result["no_quorum"] == count("silent"),
                "wrong wait classification")
    return result


def compare(scores):
    by_key = {(r["order"], r["seed"], r["arm"]): r for r in scores}
    gates = []
    for order, seed in product(s.bank.ORDERS, s.SEEDS):
        active, *controls = [by_key[order, seed, a] for a in s.ARMS]
        better_views = all(active["views"] > c["views"] for c in controls)
        better_paths = all(active["new_edges"] > c["new_edges"] for c in controls)
        enough_moves = active["moves"] >= controls[-1]["moves"]
        gates.append({"order": order, "seed": seed, "more_views": int(better_views),
                      "more_paths": int(better_paths), "not_fewer_moves": int(enough_moves),
                      "joint": int(better_views and better_paths and enough_moves)})
    return gates


def paired_interval(values):
    """Exact enumeration of the six-seed empirical paired bootstrap, conditional on this table."""
    from collections import Counter
    counts = Counter({0: 1})
    n = len(values)
    for _ in values:
        result = Counter()
        for value in values:
            for total, multiplicity in counts.items():
                result[total + value] += multiplicity
        counts = result
    require(counts.total() == n ** n, "incorrect bootstrap population")

    def quantile(percent):
        cumulative = 0
        for total, multiplicity in sorted(counts.items()):
            cumulative += multiplicity
            if cumulative * 1000 >= percent * n ** n:
                return round(total / n, 4)
        raise AssertionError("invalid bootstrap quantile")

    return quantile(25), quantile(975)


def differences(scores):
    results = []
    by_key = {(r["order"], r["seed"], r["arm"]): r for r in scores}
    for order, arm, metric in product(s.bank.ORDERS, s.ARMS[1:], MEASURES):
        delta = [by_key[order, seed, "intact"][metric] - by_key[order, seed, arm][metric] for seed in s.SEEDS]
        low, high = paired_interval(delta)
        results.append({"order": order, "control": arm, "metric": metric, "seeds": len(delta),
                        "mean_delta": round(sum(delta) / len(delta), 4), "median_delta": median(delta),
                        "min": min(delta), "max": max(delta), "p025": low, "p975": high,
                        "positive": sum(v > 0 for v in delta), "ties": delta.count(0)})
    return results


def cross_order(sessions, tables):
    """How much the second measurement of one and the same scene changed the replay."""
    indexed = {(r["order"], r["seed"], r["arm"]): r for r in sessions}
    comparisons = []
    for seed, arm in product(s.SEEDS, s.ARMS):
        forward, reverse = [indexed[k, seed, arm] for k in s.bank.ORDERS]
        require(forward["practice"] == reverse["practice"], "pre-exposure differed")
        pairs = list(zip(forward["rows"], reverse["rows"], strict=True))
        times = []
        different_actions = []
        for i, (a, b) in enumerate(pairs, 1):
            if a["key"] != b["key"]:
                different_actions.append(i)
            if arm != "uniform" and a["proposal"]["quorum_us"] != b["proposal"]["quorum_us"]:
                times.append(i)
        result = {"seed": seed, "arm": arm, "key_differences": len(different_actions),
                  "first_different_key": min(different_actions, default=None)}
        for order, lap in zip(s.bank.ORDERS, (forward, reverse), strict=True):
            table = tables[order]
            pose = s.bank.CENTER
            hits = 0
            for r in lap["rows"]:
                hits += int(pose == (-1, 0) and r["key"] == "left")
                pose = table.edges[pose, r["key"]][2]
            result[order + "_timing_edge"] = hits
        if arm != "uniform":
            result["changed_quorums"] = len(times)
            result["changed_weights"] = sum(a["receipt"]["recency"] != b["receipt"]["recency"] for a, b in pairs)
            result["changed_sensory"] = sum(a["receipt"]["sensory"] != b["receipt"]["sensory"] for a, b in pairs)
        comparisons.append(result)
    return comparisons


def split_waits(steps):
    result = []
    for order, arm in product(s.bank.ORDERS, s.ARMS[:-1]):
        rows = [r for r in steps if r["order"] == order and r["arm"] == arm]
        narrow = [r for r in rows if r["near"]]
        silent = sum(r["silent"] for r in rows)
        counts = {f"gap_{gap}_us": sum(r["gap_us"] == gap for r in narrow) for gap in (0, 10, 20, 30, 40)}
        require(len(narrow) + silent == sum(r["wait"] for r in rows), "wait not explained by quorum rule")
        result.append({"order": order, "arm": arm, "opportunities": len(rows),
                       "wait": len(narrow) + silent, "no_quorum": silent,
                       "under_50_us": len(narrow), "ramp_among_first_two": sum(r["near_ramp"] for r in narrow),
                       **counts, "other_gaps": len(narrow) - sum(counts.values())})
    return result


def evaluate(bundle):
    require(bundle["binary"] == BINARY and bundle["sources"] == s.sources() and bundle["plan"] == s.PLAN,
            "changed measurement or invalidated binary")
    sessions = bundle["sessions"]
    require(tuple((r["order"], r["seed"], r["arm"]) for r in sessions) == s.CASES, "missing or duplicated arm")
    tables, samples, trained = s.inputs()
    all_steps, scores, quarters, probes = [], [], [], []
    for lap in sessions:
        records, contrasts = trace(lap, tables[lap["order"]], samples, trained)
        scores.append(window(records, slice(None)))
        quarters.extend(window(records, slice(i, i + 16)) for i in range(0, s.STEPS, 16))
        all_steps.extend(records)
        probes.extend(contrasts)
    gates = compare(scores)
    paired = differences(scores)
    repeated = cross_order(sessions, tables)
    totals = {}
    for order in s.bank.ORDERS:
        gate = [r for r in gates if r["order"] == order]
        pairs = [p for p in probes if p["order"] == order]
        require(len(gate) == 6 and len(pairs) == 36, "missing matched contexts")
        joint = sum(r["joint"] for r in gate)
        totals[order] = {"joint": joint, "pass": joint >= 4, "seeds": len(gate),
                         "forks": len(pairs), "changed_quorum": sum(p["changed_time"] for p in pairs),
                         "changed_choice": sum(p["changed_action"] for p in pairs), "arms": {}}
        totals[order].update({k: sum(p[k] for p in pairs)
                              for k in ("near", "cut_near", "new_near", "new_near_ramp")})
        for arm in s.ARMS:
            rows = [r for r in scores if r["order"] == order and r["arm"] == arm]
            totals[order]["arms"][arm] = {k: sum(r[k] for r in rows) for k in
                                          ("n", *MEASURES, "x_width", "y_width", "motor_diversity")}
            if arm != "uniform":
                totals[order]["arms"][arm].update({k: sum(r[k] for r in rows) for k in
                                                   ("near_tie", "no_quorum", "narrow_with_ramp")})
    summary = {"sessions": len(sessions), "free": len(all_steps),
               "native_free": sum(r["arm"] != "uniform" for r in all_steps),
               "practice": sum(len(r["practice"]) for r in sessions),
               "by_order": totals, "different_choices": sum(r["key_differences"] for r in repeated)}
    return {"steps.csv.gz": all_steps, "sessions.csv": scores, "quarters.csv": quarters, "probes.csv": probes,
            "gates.csv": gates, "paired.csv": paired, "order_comparison.csv": repeated,
            "waiting.csv": split_waits(all_steps)}, summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("write", "verify"))
    args = parser.parse_args()
    outputs, summary = evaluate(runner.load(s.ARCHIVE))
    result = s.RESULTS / "summary.json"
    if args.command == "write":
        require(not result.exists(), "preserve prior results")
        runner.save(result, summary)
        for name, rows in outputs.items():
            write(s.RESULTS / name, rows)
    require(runner.load(result) == summary, "changed aggregate counts")
    with TemporaryDirectory() as work:
        for name, rows in outputs.items():
            output = Path(work) / name
            write(output, rows)
            require(output.read_bytes() == (s.RESULTS / name).read_bytes(), "changed analysis")
    print(summary)


if __name__ == "__main__":
    main()
