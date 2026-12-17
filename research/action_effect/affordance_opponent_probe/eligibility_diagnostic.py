"""Recalculate early forecast eligibility from the public probe archives."""

import argparse
from collections import Counter, defaultdict

from baby0.vm import require
from neural_scaling import runner
from temporal_access.study import checksum

from . import analysis, fixture, study

EARLY, LATE, LEAD = 4_000, 20_000, 50
RELAY = 200
RESULT = fixture.OUT / "eligibility.json"


def choose(times):
    order = sorted((t, i) for i, t in enumerate(times) if t is not None)
    if not order or (len(order) > 1 and order[1][0] - order[0][0] < LEAD):
        return "wait"
    return order[0][1]


def eligibility(reply):
    prepared, votes = reply["prepared_us"], reply["quorum_us"]
    require(len(prepared) == len(votes) == len(reply["forecast"]) == 4, "bad port count")
    require(choose(votes) == reply["action"], "bad native readout")
    require(
        all(prep is not None and (vote is None or vote - prep in (EARLY, LATE))
            for prep, vote in zip(prepared, votes)),
        "unidentified vote time",
    )
    eligible = [
        any(prep <= at < prep + EARLY for at, _ in forecast)
        for prep, forecast in zip(prepared, reply["forecast"])
    ]
    masked, estimated = votes.copy(), votes.copy()
    for i, (p, v, evidence) in enumerate(zip(prepared, votes, eligible)):
        if v == p + EARLY and not evidence:
            masked[i] = None
            estimated[i] = p + LATE
    return eligible, masked, estimated


def timing(intact, cut, absent, back):
    intact_votes, unbraked, no_trace = (reply["quorum_us"] for reply in (intact, cut, absent))
    prepared = intact["prepared_us"]
    only_return_delayed = (
        intact_votes[back] == prepared[back] + LATE
        and unbraked[back] == prepared[back] + EARLY
        and all(t == u for i, (t, u) in enumerate(zip(intact_votes, unbraked)) if i != back)
    )
    opponent = intact["opponent_us"][back]
    return {
        "same_absent_cut_timing": unbraked == no_trace,
        "all_cut_votes_early": all(t == p + EARLY for t, p in zip(unbraked, prepared)),
        "only_return_delayed": only_return_delayed,
        "compare_actually_in_time": opponent is not None and opponent + RELAY < prepared[back] + EARLY,
    }


def outcome(code, ports, q, previous, desired, transitions):
    key = code if code == "wait" else ports[code]
    actual = q if key == "wait" else transitions[q, key][0]
    return {
        "key": key,
        "continue": actual == desired,
        "return": actual == previous,
        "third_exit": actual not in (q, previous, desired),
        "no_effect_key": key != "wait" and actual == q,
        "wait": key == "wait",
    }


def summarize(records, pairs, data):
    physical = data[0]["original"][2]
    routes = data[3]["original"]
    trial_tallies, pair_tallies, seed_pairs, quiet, diagnostic = (defaultdict(Counter) for _ in range(5))
    trial_rows = []
    for (seed, q), (learned, frozen) in sorted(records.items()):
        outputs = learned["outputs"]
        ports = learned["binding"]
        pair = pairs[q]
        panel = pair.panel
        per_arm = defaultdict(list)
        directional_ranks = []
        for d, (previous, _, desired) in enumerate(pair.directions()):
            back = ports.index(routes[q, previous][0])
            onward = ports.index(routes[q, desired][0])
            if panel == "repeat":
                require(routes[previous, q][0] == ports[onward], "not a same-key continuation")
            obs = {name: outputs[f"{name}-{d}"] for name in ("intact", "cut", "absent")}
            obs["frozen"] = frozen["outputs"][f"intact-{d}"]
            eligibility_by_arm = {arm: eligibility(response) for arm, response in obs.items()}
            info = timing(obs["intact"], obs["cut"], obs["absent"], back)
            eligible = eligibility_by_arm["intact"][0]
            cut_rank = sorted((t, i) for i, t in enumerate(eligibility_by_arm["cut"][1]) if t is not None)
            directional_ranks.append((cut_rank, {back, onward}, info["only_return_delayed"],
                                      eligibility_by_arm["cut"][0] == eligible))
            physical_effect = [physical[q, port][0] != q for port in ports]
            third = [i for i in range(4) if physical_effect[i] and i not in (back, onward)]
            diagnostic[panel].update(
                **info, directions=1, both_route_forecasts=eligible[back] and eligible[onward],
                onward_forecast=eligible[onward], return_forecast=eligible[back],
                positive_third=any(eligible[i] for i in third),
                positive_ineffective=any(predicted and not effective for predicted, effective in
                                         zip(eligible, physical_effect)),
                forecast_matches_effective_ports=eligible == physical_effect,
            )
            result = {}
            for arm, reply in obs.items():
                _, masked, fallback = eligibility_by_arm[arm]
                strategies = {arm: reply["action"], f"{arm}_eligible": choose(masked)}
                if arm == "intact":
                    strategies["intact_assume_fallback"] = choose(fallback)
                for strategy, code in strategies.items():
                    row = outcome(code, ports, q, previous, desired, physical)
                    result[strategy] = row
                    per_arm[strategy].append(row)
                    counts = {name: flag for name, flag in row.items() if name != "key"}
                    require(sum(counts.values()) == 1, "trial not partitioned")
                    trial_tallies[panel, strategy].update(n=1, **counts)
            original, gated = result["intact"], result["intact_eligible"]
            diagnostic[panel].update(
                gated_rescue=not original["continue"] and gated["continue"],
                gated_regression=original["continue"] and not gated["continue"],
                gated_actual_disagree=original["key"] != gated["key"],
                fallback_sensitivity=gated["key"] != result["intact_assume_fallback"]["key"],
            )
            trial_rows.append({
                "seed": seed, "center": data[2][q], "panel": panel, "d": d,
                "expected": ports[onward], "return_port": ports[back],
                "eligible": dict(zip(ports, eligible)), "effective": dict(zip(ports, physical_effect)),
                "intact_us": dict(zip(ports, obs["intact"]["quorum_us"])),
                "absent_us": dict(zip(ports, obs["absent"]["quorum_us"])),
                "choice": {name: row["key"] for name, row in result.items()},
            })
        ranks, desired, selective, unchanged = zip(*directional_ranks)
        strict_priority = (
            ranks[0] == ranks[1] and len(ranks[0]) >= 2
            and all(at - earlier >= LEAD for (earlier, _), (at, _) in zip(ranks[0], ranks[0][1:]))
        )
        if strict_priority and all(selective) and all(unchanged):
            can_swap = set(i for _, i in ranks[0][:2]) == desired[0] == desired[1]
            did_swap = all(t["continue"] for t in per_arm["intact_eligible"])
            require(can_swap == did_swap, "gated switch violates eligible two-leader prediction")
            diagnostic[panel].update(rank_identified_pairs=1, eligible_two_leaders_match_pair=int(can_swap))
        for strategy, trials in per_arm.items():
            require(len(trials) == 2, "unpaired directions")
            correct = all(t["continue"] for t in trials)
            pair_tallies[panel, strategy].update(pairs=1, correct_pair=int(correct))
            seed_pairs[seed, panel, strategy].update(pairs=1, correct_pair=int(correct))
        for group, run in (("learned", learned), ("frozen", frozen)):
            for tag in ("before", "after_wait"):
                reply = run["outputs"][tag]
                present, masked, assigned = eligibility(reply)
                native, gated = reply["action"], choose(masked)
                quiet[group, tag].update(
                    n=1, without_positive=int(not any(present)),
                    native_wait=int(native == "wait"), gated_wait=int(gated == "wait"),
                    assume_fallback_wait=int(choose(assigned) == "wait"),
                )
    return {
        "pairs": [dict(panel=panel, arm=arm, **counts) for (panel, arm), counts in sorted(pair_tallies.items())],
        "pairs_by_seed": [dict(seed=seed, panel=panel, arm=arm, **counts)
                          for (seed, panel, arm), counts in sorted(seed_pairs.items())],
        "trials": [dict(panel=panel, arm=arm, **counts) for (panel, arm), counts in sorted(trial_tallies.items())],
        "conditions": {panel: values for panel, values in sorted(diagnostic.items())},
        "quiet": [dict(group=group, probe=probe, **counts) for (group, probe), counts in sorted(quiet.items())],
        "trial_detail": trial_rows,
    }


def archives(data, pairs):
    sources = study.sources()
    expected = {(center, arm) for center in pairs for arm in study.ARMS}
    records, hashes, hosts = {}, {}, set()
    for seed in fixture.SEEDS:
        path = study.archive(seed)
        bundle = runner.load(path)
        require(bundle["sources"] == sources, "archive source signature changed")
        hashes[path.name] = checksum(path)
        hosts.add(bundle["host"])
        batch = {(r["center"], r["arm"]): r for r in bundle["records"]}
        require(len(batch) == len(bundle["records"]) and set(batch) == expected, "incomplete or duplicate archive")
        for center, pair in pairs.items():
            learned, frozen = (batch[center, arm] for arm in study.ARMS)
            for record in (learned, frozen):
                analysis.check_record(seed, pair, record["arm"], record, data)
            require(learned["outputs"]["before"] == frozen["outputs"]["before"], "different initial probes")
            records[seed, center] = (learned, frozen)
    require(len(hosts) == 1, "multiple native revisions")
    return records, {"archives_sha256": hashes, "host_sha256": hosts.pop()}


def calculate():
    data = fixture.fixtures()
    pairs = {pair.center: pair for pair in study.centers(data)}
    records, manifest = archives(data, pairs)
    return {**manifest, "native_sessions": 2 * len(records), "matched_seed_centers": len(records),
            **summarize(records, pairs, data)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("write", "verify"))
    args = parser.parse_args()
    data = calculate()
    if args.command == "write":
        runner.save(RESULT, data)
    else:
        require(RESULT.read_bytes() == runner.encode(data), "changed external eligibility diagnostic")
    print(f"{args.command}: {data['native_sessions']} archived sessions, {data['matched_seed_centers']} matched forks")


if __name__ == "__main__":
    main()
