import unittest

from . import capture, verify


class PilotTest(unittest.TestCase):
    def test_paired_configuration(self):
        baseline = capture.prior.initial
        with capture.protocol():
            intact = capture.prior.initial("intact")
            self.assertEqual(intact | {"recency": "cut"}, capture.prior.initial("cut"))
            self.assertEqual(intact | {"learning": False}, capture.prior.initial("frozen"))
            self.assertEqual(intact["outcome"], "intact")
            self.assertEqual(capture.prior.SEED, 95821)
        self.assertIs(capture.prior.initial, baseline)
        self.assertEqual(capture.prior.SEED, 95741)

    def test_first_free_credit_requires_correct_action(self):
        session = {
            "arm": "intact",
            "practice": [{"recency": {"weight": [0.0] * 4, "changes": [0] * 4}}],
            "rows": [{
                "step": 17, "key": "up", "before_pose": [0, 0], "after_pose": [0, 1],
                "receipt": {"copy": [[46000, 3]], "sensory": [[49125, 0]],
                            "recency": {"weight": [0.0, 0.0, 0.0, 0.125], "changes": [0, 0, 0, 1]}},
                "proposal": {"recency": {"inhibition": [0.0] * 4, "features": 1}},
            }],
        }
        self.assertEqual(verify.verify_credit(session)["updated_ports"], ["up"])
        session["rows"][0]["receipt"]["recency"]["weight"][2] = 0.125
        with self.assertRaises(ValueError):
            verify.verify_credit(session)

    def test_counts_delay_separately_from_missing_quorum(self):
        session = {"arm": "intact", "rows": [{
            "proposal": {"quorum_us": [19000, 35000, None, 30000],
                         "recency": {"inhibition": [0.0, 0.5, 0.5, 0.0]}},
            "receipt": {"recency": {"changes": [3, 0, 0, 0]}},
        }]}
        counts = verify.details(session, [{}])
        self.assertEqual(counts["left"]["early"], 1)
        self.assertEqual(counts["right"]["late"], 1)
        self.assertEqual(counts["down"]["absent"], 1)
        self.assertEqual(counts["up"]["late"], 1)


if __name__ == "__main__":
    unittest.main()
