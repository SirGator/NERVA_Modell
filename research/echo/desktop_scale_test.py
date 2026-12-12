"""Small protocol fixtures. No recorded images, simulator process or VM."""
from copy import deepcopy
from unittest import TestCase

from .desktop_scale import SEEDS, SIZES, assess, check_repeats, contacts, primary, topology


def frame(key):
    return dict(motor=[int(key == "a"), int(key == "d")], keys=[key] if key else [])


def panel(sequence):
    intact = dict(ids=[], responses=[[frame(key) for _ in range(8)] for key in sequence])
    cut = dict(ids=[1, 2], responses=[[frame(None) for _ in range(8)] for _ in sequence])
    return dict(intact=intact, sham=deepcopy(intact), no_vision=cut, synapses=20, initial_time=1)


class DesktopScaleTests(TestCase):
    def setUp(self):
        baseline = panel("aaaa")
        trained = panel("adad")
        trained["initial_time"] = 50001
        self.trials = [dict(n=0, prefix=[], pending=[], panel=baseline, with_copy=deepcopy(baseline)),
                       dict(n=1, prefix=[frame("a")], pending=["a"], panel=trained, with_copy=deepcopy(trained))]
        self.rows = [dict(frame("a"), sent=["a"])]

    def evaluate(self):
        return assess(self.trials, [0,1], self.rows, dict(synapses=20), True)

    def test_equalized_motor_pool_does_not_scale_indefinitely(self):
        self.assertEqual([contacts(n) for n in (256,1024,4096,16384)], [102,128,128,128])
        routes = [[0,0,0.] for _ in range(121)]
        routes[1][0] = 16384
        routes[20] = [204, 0, 19.2]
        header = dict(groups=[4096]+[32]*8+[2,2], keys=["a","d"], window_us=50000,
                      initial=dict(routes=routes, synapses=17624))
        self.assertEqual(topology(header,256)["neurons"], 4356)
        routes[20][0] = 205
        with self.assertRaisesRegex(ValueError, "motor projection"):
            topology(header,256)

    def test_complete_two_formulations_and_silence(self):
        data = self.evaluate()
        self.assertEqual(data[0]["panel"]["at"]["8"]["hits"], 2)
        self.assertEqual(data[1]["with_copy"]["at"]["8"]["hits"], 4)
        self.assertEqual(data[1]["with_copy"]["blind"]["hits"], 0)
        self.assertEqual(data[1]["with_copy"]["blind"]["order"], "----")

    def test_requires_all_seeds_and_a_gain_over_baseline(self):
        data = self.evaluate()
        runs = {(size, seed): deepcopy({0:data[0], 60:data[1]}) for size in SIZES for seed in SEEDS}
        for seed in SEEDS:
            runs[256, seed][60] = data[0]
        self.assertTrue(primary(runs)[4096]["positive"])
        runs[4096, 62][60] = data[0]
        self.assertFalse(primary(runs)[4096]["positive"])
        runs[256, 63][60] = data[1]
        self.assertFalse(primary(runs)[1024]["positive"])

    def test_rejects_altered_reference_even_when_key_is_identical(self):
        self.trials[1]["prefix"][0]["motor"][0] += 1
        with self.assertRaisesRegex(ValueError, "reference"):
            self.evaluate()

    def test_rejects_false_action_copy(self):
        self.trials[1]["pending"] = []
        with self.assertRaisesRegex(ValueError, "history"):
            self.evaluate()

    def test_repeated_checks_include_unscored_windows(self):
        seen = {}
        check_repeats(seen, self.trials, 1024, 61, True)
        self.trials[1]["panel"]["intact"]["responses"][3][2]["motor"] = [5, 5]
        check_repeats(seen, self.trials, 1024, 61, False)
        with self.assertRaisesRegex(ValueError, "repeated probe"):
            check_repeats(seen, self.trials, 1024, 61, True)
        self.trials[0]["panel"]["intact"]["responses"][2][1]["motor"] = [2, 1]
        with self.assertRaisesRegex(ValueError, "repeated probe"):
            check_repeats(seen, self.trials, 1024, 61, False)

    def test_sham_and_visual_blockade_are_independent_controls(self):
        for field in ("sham","no_vision"):
            with self.subTest(field=field):
                altered = deepcopy(self.trials)
                altered[1]["with_copy"][field]["responses"][2][7] = frame("d")
                with self.assertRaises(ValueError):
                    assess(altered,[0,1],self.rows,dict(synapses=20),True)

    def test_rejects_hidden_window_change(self):
        self.trials[1]["with_copy"]["initial_time"] += 50000
        with self.assertRaisesRegex(ValueError, "misaligned"):
            self.evaluate()
