"""Controls for the paired conduction-delay experiment on the lamp circuit."""

from copy import deepcopy
from unittest import TestCase

from . import cerebellum_test as experiment


def contacts(arm):
    edges = []
    for j in range(128):
        sources = range(772 + 8 * (j // 64), 778 + 8 * (j // 64))
        for slot, source in enumerate(sources):
            d = {
                "middle": 400,
                "early": 100,
                "late": 700,
                "mixed": 100 if slot < 3 else 700,
                "split": 100 if j % 2 == 0 else 700,
            }[arm]
            edges.append([source, 788 + j, 1038845215, d])
    return edges


class TimingTests(TestCase):
    def test_only_delay_profile_varies(self):
        for swap in (0, 1):
            controls = []
            for arm in experiment.ARMS:
                plan = experiment.designs()[f"{arm}-{swap}"]
                self.assertEqual(plan["forecast"].pop("relay_timing"), arm)
                self.assertEqual(plan["forecast"]["test_delays"], [100, 400, 700, 10400])
                controls.append(plan)
            self.assertTrue(all(c == controls[0] for c in controls))

    def test_same_contacts_preserve_pool_and_degree(self):
        graph = experiment.wiring(contacts("middle"), "middle")
        for arm in experiment.ARMS:
            self.assertEqual(experiment.wiring(contacts(arm), arm), graph)
        incorrect = contacts("split")
        for edge in incorrect[:6]:
            edge[-1] = 700
        with self.assertRaisesRegex(ValueError, "timing budgets"):
            experiment.wiring(incorrect, "split")
        for i, value in enumerate([773, 799, 123, 800]):
            incorrect = contacts("mixed")
            incorrect[0][i] = value
            with self.assertRaises(ValueError):
                experiment.wiring(incorrect, "mixed")
        with self.assertRaises(ValueError):
            experiment.wiring(contacts("mixed"), "split")

    def test_joint_success_requires_every_action_and_both_physical_worlds(self):
        senses = [list(range(16)), list(range(16, 32))]

        def trial(i, world):
            action = (i // 2) % 2
            lamp = action ^ (i % 2) ^ world
            return {"action": action, "before": [[916 + n, 2141] for n in senses[lamp][:4]]}

        panels = [[trial(i, w) for i in range(24)] + [{"before": []}] * 4 for w in range(2)]
        base = experiment.score(panels, 12, 0, senses)
        self.assertEqual((base["motor"], base["hit"], base["strict"]), (12, 12, 3))
        panels[1][12]["before"] = []
        panels[0][16]["action"] = None
        panels[0][24] = trial(0, 0)
        failed = experiment.score(panels, 12, 0, senses)
        self.assertEqual((failed["motor"], failed["hit"], failed["strict"]), (11, 10, 1))
        self.assertEqual((failed["false_alarm"], failed["quiet"]), (1, 1))

    def test_bootstrap_pools_just_two_shifted_test_times_within_a_seed(self):
        start = {
            arm: {
                key: {"strict": 0, "views": 6}
                for key in ("new_100", "new_400", "new_700", "seen_100")
            }
            for arm in ("split", "mixed")
        }
        start["split"]["new_100"]["strict"] = 3
        start["mixed"]["new_400"]["strict"] = 6
        start["mixed"]["seen_100"]["strict"] = 6
        result = experiment.primary({"x": start, "y": deepcopy(start)})
        self.assertEqual(result["mean"], 0.25)
        self.assertEqual(result["interval"], [0.25, 0.25])
        self.assertEqual(result["wins_ties_losses"], [2, 0, 0])
        start["mixed"]["new_700"]["views"] = 5
        with self.assertRaises(ValueError):
            experiment.primary({"x": start})

    def test_only_timely_relay_spikes_can_drive_the_forecast(self):
        from .cerebellum_test_relay import replay

        edges = contacts("split")
        silent = replay(32300, edges, {"before": []})
        self.assertEqual((silent["checked"], silent["fired"]), (128, 0))
        delayed = replay(32300, edges, {"before": [[788, 2951]]})
        self.assertEqual(delayed, silent)
        with self.assertRaises(ValueError):
            replay(32300, edges, {"before": [[788, 2950]]})
