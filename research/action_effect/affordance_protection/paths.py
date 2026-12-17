"""Describe returns and unused alternatives using measured paths, outside the tissue."""

import json
from collections import Counter, defaultdict
from fractions import Fraction
from statistics import median

from neural_scaling import runner

from ..affordance_policy import study as room
from ..affordance_transfer import capture as visual
from .study import RESULTS, analyze


def visits(run, transitions):
    rows = run["rows"]
    seen = {rows[0]["before"]}
    edges = set()
    counts = Counter()
    previous_source = previous_step = None
    for row in rows:
        before, after = row["before"], row["after"]
        available = {transitions[before, action][0] for action in room.ACTIONS} - {before}
        unbraked = {transitions[before, action][0]
                    for action, brake in zip(room.ACTIONS, row["brakes"], strict=True) if not brake} - {before}
        counts["has_unseen_alternative"] += bool(available - seen)
        counts["has_unbraked_unseen_alternative"] += bool(unbraked - seen)
        if before == after:
            continue
        counts["visible_changes"] += 1
        if after == previous_source:
            counts["returns"] += 1
            counts["next_opportunity_returns"] += row["n"] == previous_step + 1
            counts["returns_with_unbraked_unseen_alternative"] += bool(unbraked - seen)
            counts["returns_without_other_unbraked_visible_alternative"] += not (unbraked - {after})
        edges.add((before, after))
        seen.add(after)
        previous_source, previous_step = before, row["n"]
    counts["distinct_directed_transitions"] = len(edges)
    counts["distinct_views"] = len(seen)
    return counts


def signed_paths(transitions):
    sources = defaultdict(dict)
    edges = {}
    for (before, _), (after, pulse) in transitions.items():
        if before == after:
            continue
        timed = frozenset(tuple(event) for event in pulse)
        sources[before][after] = timed
        edges[before, after] = timed
    exact_reversals = 0
    known_reversals = 0
    alternatives = []
    centers = set()
    fork_pairs = set()
    for (before, after), pulse in edges.items():
        opposite = frozenset((time, address ^ 1) for time, address in pulse)
        if before not in sources[after]:
            continue
        known_reversals += 1
        exact_reversals += opposite == sources[after][before]
        for destination, continuation in sources[after].items():
            if destination == before:
                continue
            alternatives.append(Fraction(len(opposite & continuation), len(opposite | continuation)))
            if after in sources[destination]:
                centers.add(after)
                fork_pairs.add((after, tuple(sorted((before, destination)))))
    return {"reversible_directed_paths": known_reversals, "exact_opposite_paths": exact_reversals,
            "alternatives_from_reversible_arrivals": len(alternatives),
            "alternative_median_jaccard": float(median(alternatives)),
            "alternative_max_jaccard": float(max(alternatives)),
            "two_way_centers": len(centers), "paired_reversible_neighbors": len(fork_pairs)}


def main():
    bundle = runner.load(RESULTS / "policy.json.gz")
    analyze(bundle)
    _, _, transitions = room.load_fixture()
    totals = defaultdict(Counter)
    runs = []
    for run in bundle["histories"]:
        counts = visits(run, transitions)
        totals[run["arm"]].update(counts)
        runs.append({"seed": run["seed"], "arm": run["arm"], **counts})
    presentations = {"original": signed_paths(transitions)}
    for variant in visual.VARIANTS:
        _, _, held_out = visual.load_fixture(variant)
        presentations[variant] = signed_paths(held_out)
    print(json.dumps({"totals": totals, "native_stimulus": presentations, "runs": runs}, sort_keys=True))


if __name__ == "__main__":
    main()
