"""Observer-only locality audit of archived native early-release trajectories."""

import argparse
from collections import Counter
from itertools import combinations
from pathlib import Path
from statistics import median

import numpy as np

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner
from selectivity.tables import write

from ..recency_release import analysis as release_analysis, study as release
from ..recency_replay import credit_audit as credit

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
REPLAY_SHA = "cb895ec82ea53389ec14413fd34bdf5e075b11a7f0c17733bdeb19bd35dc453b"
KEYS = release.common.KEYS
CENTER = release.common.bank.CENTER
N_FEATURES = len(credit.PATTERNS)
EARLY = 4_000
LATE = 20_000
ATOL = 0.000002

# The release cells are at (0, 0, 0.018) in the published source.
SITES = np.arange(N_FEATURES) // 24
X = (SITES % 8).astype(np.float32) * np.float32(0.003)
Y = (SITES // 8).astype(np.float32) * np.float32(0.003)
Z = np.float32(0.025) - np.float32(0.018)
ATTENUATION = np.exp(-np.sqrt(X * X + Y * Y + Z * Z) / np.float32(5.))


def measure_sets(sets):
    pairs = [len(a & b) / len(a | b) for a, b in combinations(sets, 2)]
    return {"minimum_active": min(map(len, sets)), "maximum_active": max(map(len, sets)),
            "common_all": len(set.intersection(*sets)), "union": len(set.union(*sets)),
            "jaccard_min": round(min(pairs), 6), "jaccard_median": round(median(pairs), 6),
            "jaccard_max": round(max(pairs), 6)}


def geometry(table):
    codes = {p: {address for _, address in table.coarse[d]} for p, d in table.first.items()}
    active = {p: set(credit.active(frozenset(code))) for p, code in codes.items()}
    shared = set.intersection(*active.values())
    fields = {p: np.array(sorted(ids), dtype=np.intp) for p, ids in active.items()}
    return fields, shared, {"addresses": measure_sets(list(codes.values())),
                            "features": measure_sets(list(active.values()))}


def masses(weights, addresses, attenuated=True):
    if not len(addresses):
        return np.zeros(4, dtype=np.float32)
    values = weights[:, addresses]
    if attenuated:
        values = values * ATTENUATION[addresses]
    return np.cumsum(values, axis=1, dtype=np.float32)[:, -1]


def verify_credit(weights, field, row, active):
    before = weights.copy()
    confirmed = credit.confirm(row)
    if active:
        weights *= credit.DECAY
        if confirmed is not None:
            weights[confirmed, field] = np.minimum(weights[confirmed, field] + credit.STEP, credit.BOUND)
    report = row["receipt"]["recency"]
    total = np.cumsum(weights, axis=1, dtype=np.float32)[:, -1]
    require(np.allclose(total, report["weight"], rtol=0., atol=ATOL), "contact mass diverged")
    require(np.count_nonzero(weights != before, axis=1).tolist() == report["changes"],
            "contact-level history diverged")
    return confirmed


def phase(proposal, port):
    q, p = proposal["quorum_us"][port], proposal["prepared_us"][port]
    if q is None or p is None:
        return "absent"
    return {EARLY: "early", LATE: "late"}.get(q - p, "other")


def closure(root, links):
    reachable, pending = {root}, [root]
    while pending:
        for target in links.get(pending.pop(), ()):
            if target not in reachable:
                reachable.add(target)
                pending.append(target)
    return reachable


def recurrence(positions):
    forward, backward = {}, {}
    moved = [(a, b) for a, b in zip(positions, positions[1:]) if a != b]
    for a, b in moved:
        forward.setdefault(a, set()).add(b)
        backward.setdefault(b, set()).add(a)
    components = {frozenset(closure(p, forward) & closure(p, backward)) for p in set(positions)}
    end = next(part for part in components if positions[-1] in part)
    return {
        "views": len(set(positions)), "moves": len(moved),
        "movement_edges": len(set(moved)), "repeated_movement_edges": len(moved) - len(set(moved)),
        "move_returns": sum(a == c and a != b for a, b, c in zip(positions, positions[1:], positions[2:])),
        "largest_scc": max(map(len, components)), "terminal_scc": len(end),
        "terminal_scc_sink": int(all(forward.get(p, set()) <= end for p in end)),
        "last_32_in_terminal_scc": sum(p in end for p in positions[-32:]),
    }


def compare_cut(pair, exits, pose, case):
    normal, cut = pair
    unchanged = all(normal[k] == cut[k] for k in ("prepared_us", "forecast", "ready_us", "trace_copy",
                                                   "trace_latches", "outcome"))
    require(unchanged, "paired upstream diverged")
    offered = sum(new and phase(normal, i) == "early" for i, (_, new) in enumerate(exits))
    rescued = sum(new and phase(normal, i) != "early" and phase(cut, i) == "early"
                  for i, (_, new) in enumerate(exits))
    n, c = normal["action"], cut["action"]
    return case | {
        "x": pose[0], "y": pose[1], "action_changed": int(n != c), "intact_new_early": offered,
        "new_early_rescued": rescued,
        "novel_choice_intact": int(isinstance(n, int) and exits[n][1]),
        "novel_choice_cut": int(isinstance(c, int) and exits[c][1]),
        "effective_choice_intact": int(isinstance(n, int) and exits[n][0] != pose),
        "effective_choice_cut": int(isinstance(c, int) and exits[c][0] != pose),
    }


def opportunities(session, table, trained, fields, shared, familiarity):
    ids = {k: session[k] for k in ("order", "seed", "arm")}
    active = session["arm"] == "intact"
    native = session["arm"] != "uniform"
    weights = np.zeros((4, N_FEATURES), dtype=np.float32)
    histories, seen = set(), set(trained)
    positions, pairs, counters = [CENTER], [], Counter()
    global_field = np.array(sorted(shared), dtype=np.intp)
    max_inhibition_error = 0.
    for row in session["rows"]:
        pose = positions[-1]
        targets = [table.edges[pose, key][2] for key in KEYS]
        exits = [(target, target != pose and (pose, target) not in seen) for target in targets]
        novel = sum(new for _, new in exits)
        counters["opportunities_with_new_effective"] += novel > 0
        counters["novel_effective_candidates"] += novel
        counters["uniform_expected_new_x4"] += novel
        counters["uniform_expected_moves_x4"] += sum(target != pose for target, _ in exits)
        motor = KEYS.index(row["key"]) if row["key"] in KEYS else None
        target, selected_new = (pose, False) if motor is None else exits[motor]
        counters["new_chosen"] += selected_new
        if native:
            proposal = row["proposal"]
            field = fields[pose]
            observed = proposal["recency"]
            require(len(field) == observed["features"], "coincidence bank diverged")
            current = masses(weights, field)
            error = float(np.max(np.abs(current - observed["inhibition"])))
            require(error <= ATOL, "delivered recency inhibition diverged")
            max_inhibition_error = max(max_inhibition_error, error)
            early = [new and phase(proposal, p) == "early" for p, (_, new) in enumerate(exits)]
            counters["new_early_available"] += any(early)
            counters["new_early_available_not_chosen"] += any(early) and not selected_new
            counters["new_effective_none_early"] += bool(novel and not any(early))
            if active and novel:
                other_mean = np.mean([masses(weights, f) for p, f in fields.items() if p != pose], axis=0)
                reflected = tuple(-x for x in pose)
                opposite = masses(weights, fields[reflected]) if pose != reflected else None
                common_mass = masses(weights, global_field)
            for p, (_, new) in enumerate(exits):
                if not new:
                    continue
                route_phase = phase(proposal, p)
                counters["novel_" + route_phase] += 1
                if active and current[p] > 0 and (pose, p) not in histories:
                    stats = familiarity.setdefault((ids["order"], route_phase), Counter())
                    stats.update(n=1, dominant=int(2 * common_mass[p] >= current[p]))
                    stats["delivered"] += float(current[p])
                    stats["common"] += float(common_mass[p])
                    stats["common_by_candidate"] += float(common_mass[p] / current[p])
                    stats["static_common"] += len(shared) / len(field)
                    stats["other_pose_mean"] += float(other_mean[p])
                    if opposite is not None:
                        stats["opposite"] += float(opposite[p])
                        stats["opposite_paired"] += float(current[p])
                        stats["opposite_n"] += 1
            if row["probes"]:
                pairs.append(compare_cut(row["probes"], exits, pose, ids | {"free": row["step"]}))
            confirmed = verify_credit(weights, field, row, active)
            if active and confirmed is not None:
                histories.add((pose, confirmed))
        if target != pose:
            seen.add((pose, target))
        positions.append(target)
    return ids | recurrence(positions) | dict(counters) | {"maximum_inhibition_error": max_inhibition_error}, pairs


def summarize_group(sessions):
    output = Counter()
    for scores in sessions:
        output.update({k: v for k, v in scores.items() if k not in
                       ("order", "seed", "arm", "maximum_inhibition_error")})
    output["uniform_expected_new"] = output.pop("uniform_expected_new_x4") / 4
    output["uniform_expected_moves"] = output.pop("uniform_expected_moves_x4") / 4
    output["maximum_inhibition_error"] = max(r["maximum_inhibition_error"] for r in sessions)
    return dict(output)


def score_familiarity(bins):
    return [{"order": order, "phase": stage, "n": v["n"], "dominant": v["dominant"],
             "common_fraction": round(v["common"] / v["delivered"], 6),
             "mean_common_by_candidate": round(v["common_by_candidate"] / v["n"], 6),
             "mean_static_common": round(v["static_common"] / v["n"], 6),
             "mean_delivered": round(v["delivered"] / v["n"], 6),
             "mean_other_pose": round(v["other_pose_mean"] / v["n"], 6),
             "opposite_n": v["opposite_n"],
             "opposite_paired_delivered": round(v["opposite_paired"] / v["opposite_n"], 6) if v["opposite_n"] else None,
             "mean_opposite": round(v["opposite"] / v["opposite_n"], 6) if v["opposite_n"] else None}
            for (order, stage), v in sorted(bins.items())]


def evaluate(bundle_path):
    require(fingerprint(bundle_path) == REPLAY_SHA, "different source replay")
    bundle = runner.load(bundle_path)
    require(bundle["sources"] == release.sources() and bundle["native_plan"] == release.NATIVE_PLAN,
            "changed original replay provenance")
    require(tuple((r["order"], r["seed"], r["arm"]) for r in bundle["sessions"]) == release.CASES,
            "changed audit population")
    tables, samples, practiced = release.common.inputs()
    geometry_by_order = {k: geometry(v) for k, v in tables.items()}
    sessions, pairs, mass = [], [], {}
    for trial in bundle["sessions"]:
        order = trial["order"]
        fields, shared, _ = geometry_by_order[order]
        release_analysis.trace(trial, tables[order], samples, practiced, bundle["inventory"])
        record, probes = opportunities(trial, tables[order], practiced, fields, shared, mass)
        sessions.append(record)
        pairs.extend(probes)
    require(len(sessions) == 48 and len(pairs) == 72, "incomplete observer audit")
    summary = {}
    for order in sorted(tables):
        selected = [r for r in pairs if r["order"] == order]
        summary[order] = {
            "representation": geometry_by_order[order][2],
            "groups": {arm: summarize_group([r for r in sessions if r["order"] == order and r["arm"] == arm])
                       for arm in release.ARMS},
            "same_state_probes": dict(sum_pairs(selected)),
        }
    return {"source_sha256": REPLAY_SHA, "physical_sha256": release.common.BANK,
            "verified_weights": 2304, "paired_states": len(pairs), "by_order": summary,
            "cross_context_novel": score_familiarity(mass)}, sessions, pairs


def sum_pairs(samples):
    result = Counter()
    for record in samples:
        result.update({k: v for k, v in record.items() if k not in ("order", "arm", "seed", "free", "x", "y")})
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("write", "verify"))
    parser.add_argument("--archive", type=Path, default=release.ARCHIVE)
    args = parser.parse_args()
    summary, sessions, pairs = evaluate(args.archive)
    result = RESULTS / "summary.json"
    if args.command == "write":
        require(not result.exists(), "preserve prior locality audit")
        runner.save(result, summary)
        write(RESULTS / "sessions.csv", sessions)
        write(RESULTS / "paired.csv", pairs)
    require(runner.load(result) == summary, "locality summary changed")
    if args.command == "verify":
        from tempfile import TemporaryDirectory
        with TemporaryDirectory(prefix="recency-locality-audit-") as work:
            for name, rows in (("sessions.csv", sessions), ("paired.csv", pairs)):
                target = Path(work) / name
                write(target, rows)
                require(target.read_bytes() == (RESULTS / name).read_bytes(), "locality table changed")
    print(summary)


if __name__ == "__main__":
    main()
