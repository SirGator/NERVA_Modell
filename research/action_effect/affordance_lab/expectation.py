"""Exploratory exact uniform baseline for a deterministic finite transition table."""

from collections import Counter

from baby0.vm import require


def uniform(edges, start, steps):
    """Count all words of length steps. Unchanged transitions retain their full multiplicity."""
    transitions = {}
    for (state, key), target in edges.items():
        transitions.setdefault(state, {})[key] = target
    keys = set(transitions[start])
    require(all(set(options) == keys and set(options.values()) <= set(transitions)
                for options in transitions.values()), "incomplete table")
    total = len(keys) ** steps
    paths = Counter({start: 1})
    changed = 0
    for _ in range(steps):
        following = Counter()
        changed *= len(keys)
        for state, count in paths.items():
            for target in transitions[state].values():
                following[target] += count
                changed += count * int(state != target)
        paths = following
    require(sum(paths.values()) == total, "lost probability mass")

    # Count paths avoiding each candidate screen. Sum complementary probabilities
    # to obtain expected distinct screens, including the initial state.
    visits = {}
    for omitted in transitions:
        paths = Counter() if omitted == start else Counter({start: 1})
        for _ in range(steps):
            following = Counter()
            for state, count in paths.items():
                for target in transitions[state].values():
                    if target != omitted:
                        following[target] += count
            paths = following
        visits[omitted] = total - sum(paths.values())
    return {"steps": steps, "words": total, "visible_sum": changed, "states_sum": sum(visits.values()),
            "pages_sum": sum(count for key, count in visits.items() if key.count("/") == 2),
            "files_sum": sum(count for key, count in visits.items() if key.count("/") == 2
                             and key.endswith("/1"))}
