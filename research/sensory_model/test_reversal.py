"""The extra pathways carry a common primer independently of the motor address."""

from unittest import TestCase

from .audit_reversal import activity as recount
from .retention import job
from .reversal import activity, designs


class Practice(TestCase):
    def test_interventions_change_only_the_prescribed_parameters(self):
        study = designs()
        ref = study["both"]
        self.assertEqual(len(study), 27)
        self.assertEqual(ref["program"], "SSNNNN")
        for arm, key, value in (
            ("after", "delay", 7401),
            ("before", "delay", 7399),
            ("support", "strength", 0.0),
        ):
            actual = study[arm]
            self.assertEqual(actual["config"]["regulator"]["practice"][key], value)
            actual["config"]["regulator"]["practice"][key] = ref["config"]["regulator"]["practice"][
                key
            ]
            self.assertEqual(actual, ref)
        self.assertEqual(study["guard"]["config"]["support"], 0.58)
        study["guard"]["config"]["support"] = 0.92
        self.assertEqual(study["guard"], ref)
        for w in range(2):
            base = job(11, w, ref)
            for k in ("former", "early", "neutral", "free", "sparse"):
                alternate = job(11, w, study[k])
                self.assertEqual(base["lessons"], alternate["lessons"])
                self.assertEqual(base["probes"], alternate["probes"])

    def test_extra_spikes_are_scored_by_presence_and_teaching(self):
        def trial(early, positive, gate, other, wrong_time):
            events = [[1, "2"], [2401 if early else 3601, "1"]]
            if positive:
                events.append([6201, format(255 << 128, "x")])
            events.extend(
                [
                    [7301, format(wrong_time << 192, "x")],
                    [
                        7401,
                        format(
                            (gate if early else other) << 192 | (other if early else gate) << 208,
                            "x",
                        ),
                    ],
                ]
            )
            return {"events": events}

        record = {"training": [trial(True, True, 7, 3, 7), trial(False, False, 31, 1, 1)] * 24}
        measured = activity([{"response": record}])
        self.assertEqual(measured, [{"off_time": 96, "other": 72, "taught": 72, "unpaired": 120}])
        self.assertEqual(recount([record]), measured)
