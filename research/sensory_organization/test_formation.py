import json
from collections import Counter
from copy import deepcopy
from unittest import TestCase

from .audit_formation import histories, informative, initial, move
from .formation import check_graph, designs, validate
from .formation_confirmation import designs as confirmation


class Formation(TestCase):
    def test_schedule_serialization_and_controls(self):
        for plans, n in [(designs(), 22), (confirmation(), 24)]:
            self.assertEqual(len(plans), n)
            self.assertEqual(plans, json.loads(json.dumps(plans)))
        for j in (0, 1):
            t = confirmation()
            self.assertEqual(t[f"quiet-{j}"]["forecast"]["formation"]["inputs"], [[]] * 6)
            a = deepcopy(t[f"align-{j}"])
            a["forecast"]["formation"]["rule"] = "shuffle"
            self.assertEqual(a, t[f"shuffle-{j}"])

    def test_only_one_synchronous_pool_needed_when_row_size_and_degrees_are_fixed(self):
        a, b = [0] * 8 + [1100] * 8, [1700] * 8 + [0] * 8
        episodes = [a, b, [1900] * 16, [0] * 16, b]
        self.assertEqual(informative(episodes), 3)
        self.assertEqual(informative([[1] * 8 + [201] * 8]), 0)
        self.assertEqual(informative([[1] * 8 + [202] * 8]), 2)
        with self.assertRaises(ValueError):
            informative([[2] * 15 + [0]])
        for seed in range(3):
            start = check_graph(initial(seed))
            data = move(seed, "align", 2, episodes)
            self.assertEqual(data, move(seed, "align", 2, [a]))
            self.assertEqual(data, move(seed, "align", 2, [b]))
            self.assertNotEqual(data[0], initial(seed))
            self.assertEqual(check_graph(data[0]), start)
            self.assertEqual(move(seed, "align", 2, [[1] * 16]), (initial(seed), [0, 0]))
            altered = histories(seed, episodes, True)
            self.assertEqual(list(map(Counter, zip(*episodes))), list(map(Counter, zip(*altered))))
            self.assertNotEqual(altered, episodes)

    def test_changed_history_and_degree_are_detected(self):
        config = {"inputs": [[9]], "rule": "align", "rounds": 1}
        trace = [[0] * 8 + [710] * 8]
        end, edits = move(7, "align", 1, trace)
        example = {
            "observed": trace,
            "used": trace,
            "before": initial(7),
            "after": end,
            "accepted": edits,
        }
        validate(config, example)
        with self.assertRaises(ValueError):
            validate(config, example | {"used": [[1] * 16]})
        altered = deepcopy(end)
        altered[0][0] = next(i for i in range(16) if i not in altered[0])
        with self.assertRaises(ValueError):
            validate(config, example | {"after": altered})
        altered[0][0] = altered[0][1]
        with self.assertRaises(ValueError):
            check_graph(altered)
