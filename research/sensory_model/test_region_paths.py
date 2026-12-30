"""Cross-check bitset closure, graph counts and the conditional thinning calculation."""

from collections import deque
from itertools import combinations, permutations
from statistics import mean
from unittest import TestCase

from sensory_organization.trials import read

from . import region_paths as study
from . import region_turnover as followup


def by_bfs(parts, edges):
    """Independent queue traversal, counting paths of positive length between distinct cells."""
    group = {c: i for i, block in enumerate(parts) for c in block}
    targets = {i: [] for i in group}
    for i, j in edges:
        targets[i].append(j)
    paths = {}
    for i in group:
        queue = deque([i])
        length = {i: 0}
        while queue:
            u = queue.popleft()
            for v in targets[u]:
                if v not in length:
                    length[v] = length[u] + 1
                    queue.append(v)
        paths[i] = length
    return {
        "reachable": sum(len(r) - 1 for r in paths.values()),
        "within_four": sum(0 < v <= 4 for r in paths.values() for v in r.values()),
        "across": sum(group[i] != group[j] for i, r in paths.items() for j in r),
        "largest_scc": max(sum(i in paths[j] for j in r) for i, r in paths.items()),
    }


class RegionPaths(TestCase):
    def test_all_directed_simple_graphs_with_four_nodes(self):
        parts = [[0, 1], [2, 3]]
        arcs = list(permutations(range(4), 2))
        for mask in range(1 << len(arcs)):
            edges = [p for j, p in enumerate(arcs) if mask & (1 << j)]
            result = study.analyze(parts, edges, None)
            for k, v in by_bfs(parts, edges).items():
                self.assertEqual(result[k], v)
            self.assertLessEqual(
                result["reachable"], (4 - result["no_out"]) * (4 - result["no_in"])
            )

    def test_only_ordered_pairs_at_most_four_hops_and_no_self_pairs(self):
        parts = [[n] for n in range(8)]
        ring = [(i, (i + 1) % 8) for i in range(8)]
        values = study.analyze(parts, ring, 1)
        self.assertEqual(values["within_four"], 32)
        self.assertEqual(values["reachable"], 56)
        self.assertEqual(values["bypass"], 0)
        self.assertEqual(study.analyze(parts, ring + [(0, 2)], 1)["bypass"], 1)
        for malformed in ([(0, 9)], [(3, 3)]):
            with self.assertRaises(ValueError):
                study.analyze(parts, malformed, 1)

    def test_same_quota_is_not_same_wiring(self):
        parts = [list(range(k, k + 4)) for k in (0, 4)]
        edges = [(u, v) for p in parts for u, v in permutations(p, 2)]
        for offset in range(4):
            graph = edges + [(i, (i % 4 + offset) % 4 + 4 * (i < 4)) for i in range(8)]
            self.assertEqual(study.analyze(parts, graph, 1)["recipe_sources"], 8)

    def test_exhaustive_exchangeable_contact_samples(self):
        for k in range(13):
            observed = mean(not set(s).intersection(range(4)) for s in combinations(range(12), k))
            self.assertEqual(followup.missed(12, k), observed)
        for total, kept in [(3, 2), (4, 5), (5, -1)]:
            with self.assertRaises(ValueError):
                followup.missed(total, kept)

    def test_saved_guest_endpoints_by_bfs(self):
        estimates = read(study.ESTIMATES)["starts"]
        turnover = read(followup.ESTIMATES)
        count = 0
        for row in study.records(study.ARCHIVE):
            info = row["description"]
            k, s = info["name"], str(info["seed"])
            end = row["records"]["final"]
            parts = end["parts"] or [list(study.growth.CELLS)]
            arcs = [(e["source"], e["target"]) for e in end["contacts"]]
            result = estimates[s][k]["end"]
            for field, value in by_bfs(parts, arcs).items():
                self.assertEqual(result[field], value)
            latest = turnover[s][k]["2000"]
            self.assertEqual(latest["reachable"], result["reachable"])
            self.assertEqual(latest["no_out_e"], result["no_out"])
            self.assertLessEqual(
                result["reachable"], (256 - result["no_out"]) * (256 - result["no_in"])
            )
            self.assertEqual(latest["old_i"], 204)
            count += 1
        self.assertEqual(count, 288)
