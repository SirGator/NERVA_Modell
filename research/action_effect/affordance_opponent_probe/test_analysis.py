"""Small falsifications of one-sided victories, absent causal events and replay shortcuts."""

from copy import deepcopy
from itertools import product
import unittest

from . import analysis, fixture, loop, study


class Diagnostics(unittest.TestCase):
    def test_quorum_tie_and_exact_lead(self):
        for times, answer in (([1000, 1049, None, None], "wait"),
                              ([1050, 1000, None, None], 1),
                              ([None] * 4, "wait")):
            reply = {"quorum_us": times, "action": answer}
            self.assertEqual(analysis.action(reply), answer)
        with self.assertRaises(ValueError):
            analysis.action({"quorum_us": [10, 10, 200, 201], "action": 0})

    def test_winner_without_earlier_return_signal_not_witnessed(self):
        data = fixture.fixtures()
        pair = study.centers(data)[0]
        p, q, r = pair.directions()[0]
        observed = data[0]["original"][2]
        outgoing = data[3]["original"]
        ahead, back = [fixture.KEYS.index(outgoing[q, neighbor][0]) for neighbor in (r, p)]
        reply = {"prepared_us": [1000] * 4, "forecast": [[[1300, 1]] for _ in range(4)],
                 "opponent_us": [None] * 4, "quorum_us": [2000] * 4, "action": ahead}
        reply["quorum_us"][ahead] = 1800
        for time, expected in ((None, 0), (1800, 0), (1799, 1)):
            reply["opponent_us"][back] = time
            score = analysis.decision(reply, fixture.KEYS, outgoing, p, q, r, observed, "intact")
            self.assertEqual(score["witness"], expected)
            self.assertEqual(score["success"], 1)
        reply["forecast"][ahead] = []
        self.assertEqual(analysis.decision(reply, fixture.KEYS, outgoing, p, q, r, observed,
                                           "intact")["witness"], 0)

    def test_simultaneous_control_wins(self):
        panel = [{"seed": s, "arm": a, "panel": p, "witness": 4 if p != "repeat" else 2,
                  "success": 4 if a == "intact" else 3}
                 for s, a, p in product(fixture.SEEDS, ("intact", *analysis.COMPARISONS),
                                        ("twin", "new", "repeat"))]
        self.assertTrue(analysis.gates(panel)["passed"])
        for row in panel:
            if row["panel"] == "twin" and ((row["seed"] == 95112 and row["arm"] == "permuted")
                                           or (row["seed"] == 95114 and row["arm"] == "frozen")):
                row["success"] = 4
        scores = analysis.gates(panel)
        self.assertFalse(scores["passed"])
        self.assertEqual(scores["wins_over_all"], 4)

    def test_uniform_loop_rejects_replaced_transition(self):
        data = fixture.fixtures()
        history = loop.steps(103, "uniform", "shift", 64, data)
        counts = loop.score(history, 64, data)
        self.assertEqual(counts["effective"] + counts["inactive"], 64)
        broken = deepcopy(history)
        broken["steps"][12]["signal"] = ""
        with self.assertRaises(ValueError):
            loop.score(broken, 64, data)

    def test_no_action_fallback(self):
        data = fixture.fixtures()
        sent = []

        def idle(payload):
            sent.append(payload)
            if payload["op"] == "propose":
                return {"op": payload["op"], "quorum_us": [None] * 4, "action": "wait",
                        "opportunity": 168 + sum(x["op"] == "propose" for x in sent)}
            if payload["op"] == "init":
                return {"op": payload["op"]}
            first = {}
            for time, address in payload["pulses"]:
                first.setdefault(address, time)
            return {"op": payload["op"], "motor": payload["motor"], "changes": 0,
                    "sensory": [[49_000 + t, a] for a, t in first.items()],
                    "opportunity": sum(x["op"] in ("experience", "feedback") for x in sent),
                    "copy": [[46_000, payload["motor"]]] if payload["motor"] != "wait" else []}

        history = loop.steps(104, "cut", "palette", 3, data, idle)
        self.assertEqual(loop.score(history, 3, data)["wait"], 3)
        self.assertEqual(sum(r["op"] == "experience" for r in sent), 168)
        self.assertEqual([r for r in sent if r["op"] == "feedback"],
                         [{"op": "feedback", "motor": "wait", "pulses": []}] * 3)
        self.assertEqual(len({s["before"] for s in history["steps"]}), 1)

    def test_strict_winner_pair_and_same_seed_not_pooled(self):
        record = {"seed": 1, "panel": "twin", "q": "q", "arm": "intact", "action": "ret",
                  "success": 1, "qualified": 1, "exact_support": 1, "return_signal": 1,
                  "witness": 1, "effective": 1, "back": 0, "wait": 0, "inactive_key": 0,
                  "third_exit": 0, "no_positive": 0}
        left = record | {"direction": 0}
        right = record | {"direction": 1, "action": "esc", "success": 0, "back": 1, "witness": 0}
        pair, = analysis.pair_totals([left, right])
        self.assertEqual((pair["choice_change"], pair["effective"], pair["success"], pair["witness"]),
                         (1, 2, 0, 0))
        with self.assertRaises(ValueError):
            analysis.pair_totals([left, right | {"seed": 2}])

    def test_sensory_receipt_refractory_and_copy_identity(self):
        payload = {"op": "experience", "motor": 1, "pulses": [[350, 1], [800, 2], [900, 1]]}
        receipt = {"op": "experience", "opportunity": 3, "copy": [[46000, 1]], "motor": 1,
                   "changes": 0, "sensory": [[49350, 1], [49800, 2]]}
        analysis.verify_receipt(payload, receipt, 3, True)
        for modification in ({"changes": 1}, {"copy": [[46000, 2]]},
                             {"sensory": [[49350, 1], [49800, 2], [49900, 1]]}):
            with self.assertRaises(ValueError):
                analysis.verify_receipt(payload, receipt | modification, 3, True)
