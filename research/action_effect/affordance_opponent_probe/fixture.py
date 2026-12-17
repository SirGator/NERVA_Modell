"""Select reversible Debian forks from physical transition matrices, before native probes."""

from collections import Counter
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path

from baby0.vm import require
from neural_scaling import runner
from temporal_access.study import checksum

from ..affordance_visual_reuse import study as archive


HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
OUT = HERE / "results"
KEYS = archive.base.ACTIONS
VIEWS = archive.APPEARANCES
SEEDS = range(95111, 95117)


@dataclass(frozen=True)
class Pair:
    panel: str
    left: str
    center: str
    right: str

    def directions(self):
        return ((self.left, self.center, self.right), (self.right, self.center, self.left))


def edges_for(transitions):
    """Directed changes with unique physical actuators. Self loops never count as exits."""
    routes = {(p, q): (key, pulses) for (p, key), (q, pulses) in transitions.items() if p != q}
    require(len(routes) == sum(p != q for (p, _), (q, _) in transitions.items()) == 49,
            "ambiguous physical actuator")
    opposite = 0
    for (p, q), (_, pulses) in routes.items():
        if (q, p) in routes:
            reverse = routes[q, p][1]
            require(Counter((t, i ^ 1) for t, i in pulses) == Counter(map(tuple, reverse)),
                    "reversible sensory messages disagree")
            opposite += 1
    require(opposite == 40, "different reversible transition count")
    return routes


def topology(images, routes):
    result = []
    for q in sorted(images):
        exits = {dest for origin, dest in routes if origin == q}
        require(2 <= len(exits) <= 3, "unexpected effective exit count")
        sources = sorted(p for p in exits if (p, q) in routes)
        for p, r in combinations(sources, 2):
            repeat = [routes[a, q][0] == routes[q, b][0] for a, b in ((p, r), (r, p))]
            require(all(repeat) or not any(repeat), "one-sided key continuation")
            panel = "repeat" if all(repeat) else ("twin" if len(exits) == 2 else "extra")
            require((panel == "twin") == (len(exits) == 2), "overlapping panel")
            result.append(Pair(panel, p, q, r))
    require(Counter(pair.panel for pair in result) == {"twin": 8, "repeat": 4, "extra": 11},
            "different topology")
    return result


def same_motor_permutation(pairs, routes):
    """A fixed derangement within motor channel, preserving the pulse multiset."""
    groups = {key: [] for key in KEYS}
    for pair in pairs:
        if pair.panel != "extra":
            for p, q, _ in pair.directions():
                groups[routes[p, q][0]].append((p, q))
    permutation = {}
    for arrivals in groups.values():
        arrivals.sort()
        split = len(arrivals) // 2
        permutation.update(zip(arrivals, arrivals[split:] + arrivals[:split], strict=True))
    require(len(permutation) == 24 and set(permutation) == set(permutation.values())
            and all(q != s and p != r for (p, q), (r, s) in permutation.items()), "bad derangement")
    return permutation


def fixtures():
    measured, maps, states = archive.fixtures()
    routes = {view: edges_for(data[2]) for view, data in measured.items()}
    original = routes["original"]
    pairs = topology(states, original)
    permutation = same_motor_permutation(pairs, original)
    rows = []
    for view, mapping in maps.items():
        edges = routes[view]
        for pair in pairs:
            for p, q, r in pair.directions():
                before, now, alternative = (mapping[i] for i in (p, q, r))
                incoming, trace = edges[before, now]
                return_key = edges[now, before][0]
                alternative_key = edges[now, alternative][0]
                other = edges[alternative, now][1]
                require(return_key != alternative_key and trace != other, "indistinct fork")
                row = {"view": view, "panel": pair.panel, "p": states[p], "q": states[q], "r": states[r],
                       "before": before, "current": now, "alternative": alternative,
                       "incoming": incoming, "return_key": return_key, "continue_key": alternative_key,
                       "tonic": runner.digest(measured[view][1][now]),
                       "packets": len(trace), "trace": runner.digest(trace)}
                if pair.panel != "extra":
                    u, v = permutation[p, q]
                    key, donor = edges[mapping[u], mapping[v]]
                    require(key == incoming, "changed permutation key")
                    row.update(donor_from=states[u], donor_to=states[v],
                               donor_trace=runner.digest(donor), duplicate=int(trace == donor))
                rows.append(row)
    return measured, maps, states, routes, pairs, permutation, rows


def sources():
    files = (HERE / "PLAN.md", Path(__file__), Path(archive.__file__), Path(archive.base.__file__),
             Path(archive.protection.__file__), Path(archive.visual.__file__), archive.CROSSWALK,
             archive.visual.ARCHIVE, archive.base.CORPUS, archive.base.STATE_TABLE)
    return {str(p.relative_to(LAB)): checksum(p) for p in files}
