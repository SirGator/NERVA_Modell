"""Cross the real checkpoint interface with synthetic failure modes and archived case masks."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from unittest.mock import patch

from sensory_organization.trials import NOVEL, read, targets

from .__main__ import setup
from .memory_demo import KNOWN, METRICS, describe, evaluate, joint, panel, score
from .model import executable, reuse_frozen_batches, transduce
from .samples import SIGNS


class Evaluation(TestCase):
    def setUp(self):
        self.labels, self.items = zip(*panel(["joint"], "fu", "000"), strict=True)
        self.seed = 31310
        ports = dict(zip(SIGNS, targets(self.seed, 0), strict=True))
        book = {k: [i] for i, k in enumerate("imcxhry")}
        self.book = {"joint": book}

        def perfect(w, label):
            phase, _, pair, rev, q = label
            key = pair[rev ^ w ^ q ^ phase]
            return {
                "electrodes": book.get(key, []),
                "motor": ports.get(key),
                "state": "silent" if key not in SIGNS else "active",
            }

        self.rows = [[perfect(w, label) for label in self.labels] for w in range(2)]

    def test_one_missing_silence_affects_only_pairs_that_require_it(self):
        self.assertEqual(len(self.items), 104)
        a = score(self.labels, self.rows, self.seed, self.book)
        self.assertEqual(a["first"], a["second"])
        self.assertTrue(all(all(v) for v in a["first"].values()))
        i = self.labels.index((1, "joint", "i-", 0, 0))
        self.rows[0][i].update(state="tie")
        a = score(self.labels, self.rows, self.seed, self.book)
        b = joint(a["first"], a)
        self.assertEqual(b["correct"], ["i" not in p for p in KNOWN])
        self.assertEqual(b["transfer"], [True] * 3)
        self.assertEqual(b["internal"], [True] * 6)
        self.assertEqual(describe(a, ["joint"])["second"]["by_view"]["joint"]["correct"], 3)

    def test_wrong_electrode_is_independent_of_correct_motor_and_ignored_in_no_case(self):
        i = self.labels.index((0, "joint", "hr", 1, 1))
        self.rows[0][i]["electrodes"] = []
        j = self.labels.index((1, "joint", "im", 0, 1))
        self.rows[1][j]["electrodes"] = []
        a = score(self.labels, self.rows, self.seed, self.book)
        b = joint(a["first"], a)
        self.assertEqual([sum(b[k]) for k in METRICS], [6, 5, 2])
        self.assertEqual([sum(a["second"][k]) for k in METRICS], [6, 5, 3])
        with self.assertRaises(ValueError):
            score(self.labels, self.rows[:1], self.seed, self.book)
        with self.assertRaises(ValueError):
            score(self.labels[:-1], [r[:-1] for r in self.rows], self.seed, self.book)

    def test_cli_and_invalid_controls(self):
        args = setup().parse_args(["memory"])
        self.assertEqual(
            (args.seed, args.questions, args.question_memory, args.motion),
            (31310, "uf", "source", "000"),
        )
        for opts in (
            {"view": "base"},
            {"questions": "wg"},
            {"timing_test": "edge", "delays": (1, 0)},
            {"motion": "123"},
        ):
            with self.assertRaises(ValueError):
                evaluate(Path("no-engine"), **opts)


class FrozenBatches(TestCase):
    def test_only_identical_native_inputs_can_reuse_a_frozen_batch(self):
        response = {"tests": [{"cue": [12, 15], "changes": []}, {"changes": [], "cue": []}]}
        with (
            TemporaryDirectory() as tmp,
            patch("sensory_model.model.compute", return_value=response) as compute,
        ):
            binary = Path(tmp) / "engine"
            field = Path(tmp) / "field"
            binary.write_bytes(b"engine")
            field.write_bytes(b"first")

            def measure(t=0, key=0, port=None, **other):
                exercise = {"frames": [{"changes": [[key, [255] * 3]], "at": t}], "effect": port}
                return transduce(binary, field, [exercise], True, **other)[0]

            with reuse_frozen_batches():
                trial = measure()
                trial["cue"].append(42)
                self.assertEqual(
                    measure(2400, port=1),
                    {"cue": [], "frames": [{"at": 2400, "cue": [12, 15]}], "effect": 1},
                )
                self.assertEqual(compute.call_count, 1)
                measure(regional=True)
                measure(retina="dual")
                measure(key=1)
                field.write_bytes(b"other")
                measure()
                binary.write_bytes(b"new")
                measure()
                self.assertEqual(compute.call_count, 6)
            measure()
            self.assertEqual(compute.call_count, 7)
            with reuse_frozen_batches():
                measure()
                self.assertEqual(compute.call_count, 8)

    def test_failed_probe_does_not_enter_the_cache(self):
        bad = {"tests": [{"changes": [7], "cue": [2]}, {"changes": [], "cue": []}]}
        with (
            reuse_frozen_batches(),
            patch("sensory_model.model.compute", return_value=bad) as compute,
        ):
            for _ in range(2):
                with self.assertRaises(ValueError):
                    transduce(
                        Path(__file__), Path(__file__), [{"frames": [{"at": 0, "changes": []}]}]
                    )
            self.assertEqual(compute.call_count, 2)


@skipUnless(executable().is_file(), "build sensory_organization first")
class Reproduction(TestCase):
    def test_block_practice_and_full_cue_on_moving_images(self):
        x = read(Path(__file__).parent / "results/question-practice-estimates.json.gz")
        masks = x["starts"]["31400"]["novel-original-old96"]["masks"]
        actual = evaluate(
            executable(),
            seed=31400,
            questions="ab",
            practice="old96",
            motion="111",
            regional=True,
            full_cue=True,
            timing_test="lead22",
        )
        self.assertTrue(actual["full_cue"])
        self.assertEqual(set(actual["steps"]), {"96", "192", "288", "384"})
        self.assertEqual(actual["steps"]["288"]["joint"]["correct"], 18)
        self.compare_masks(actual, masks)

    def test_full_rgb_workflow_matches_the_registered_electrode_results(self):
        expected = read(Path(__file__).parent / "results/question-confirmation-estimates.json.gz")
        masks = expected["starts"]["31310"]["physical-source"]["masks"]
        observation = evaluate(executable())
        self.assertEqual(observation["views"], list(NOVEL))
        self.assertEqual(observation["cases"], 18)
        self.assertEqual(observation["untrained_cases"], 9)
        self.assertEqual(observation["decisions_per_step"], 624)
        self.assertEqual(set(observation["steps"]), set(masks))
        self.compare_masks(observation, masks)

    def compare_masks(self, observation, masks):
        for t in masks:
            result = observation["steps"][t]
            for field in METRICS:
                old = masks["96"]["first"][field]
                first = masks[t]["first"][field]
                second = masks[t]["second"][field]
                for label, bits in zip(
                    ["first", "second", "joint"], [first, second, old & first & second], strict=True
                ):
                    self.assertEqual(result[label][field], bits.bit_count())
                    width = 3 if field == "transfer" else 6
                    for i, v in enumerate(NOVEL):
                        count = ((bits >> (i * width)) & ((1 << width) - 1)).bit_count()
                        self.assertEqual(result[label]["by_view"][v][field], count)
