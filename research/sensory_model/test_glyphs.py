from itertools import combinations
from pathlib import Path
from unittest import TestCase

from sensory_organization.temporal import mask
from sensory_organization.trials import read

from .audit_glyph_roles import THRESHOLDS, banks
from .cohort import records
from .glyph_errors import report, signs
from .glyph_inputs import ALL, ALPHABETS, QUESTIONS, VIEWS, inputs
from .glyph_roles import SEEDS, STARTS, designs, eye, lesson, winner
from .selectivity import SIGNS, letters, request


class IndependentLetters(TestCase):
    def test_only_one_target_is_a_repeat_in_the_primary_comparison(self):
        data = Path(__file__).parent / "results"
        x = read(data / "glyph-roles-estimates.json.gz")
        result = report(x, read(data / "glyph-field-estimates.json.gz"))
        first = result["adklotv"]
        self.assertEqual(first["repeated"], ["zoom2-o"])
        self.assertEqual(result["benpqsz"]["repeated"], [])
        self.assertEqual(first["new"]["paired"]["targets"], 20)
        self.assertEqual(first["by_sign"]["paired"]["bold-k"]["action"], 0)
        self.assertEqual(first["by_sign"]["legacy"]["bold-k"]["action"], 560)

    def test_sign_scores_require_all_rotations(self):
        src = Path(__file__).parent / "results/glyph-roles-estimates.json.gz"
        r = read(src)["groups"]["adklotv"]
        r["assignments"].pop("31200")
        with self.assertRaises(ValueError):
            signs(r, "adklotv", "paired")

    def test_disjoint_new_images_and_anchor_inputs(self):
        self.assertEqual(len(set(ALL)), 16)
        self.assertFalse(set(ALL).intersection("imcxhrywg"))
        self.assertEqual(QUESTIONS, "uf")
        self.assertEqual(set(inputs()), set(VIEWS))
        archive = Path(__file__).parent / "results" / "glyph-field.jsonl.xz"
        books = banks(records(archive))
        for (alphabet, name), signals in books.items():
            direct = eye({"group": alphabet, "retina": name})
            self.assertEqual({k: mask(v) for k, v in direct.items()}, signals)
            self.assertEqual([len(direct[v, "-"]) for v in VIEWS], [0] * 6)

    def test_all_rotations_and_fixed_calibration(self):
        self.assertEqual(winner(), "paired")
        self.assertEqual(len(set(SEEDS)), 70)
        for k, spec in designs().items():
            self.assertEqual((spec["config"]["low"], spec["config"]["high"]), THRESHOLDS[k])
            for start, alphabet in zip(STARTS, ALPHABETS, strict=True):
                sets = []
                for n in range(start, start + 35):
                    full = lesson(n, spec)
                    self.assertEqual(full["group"], alphabet)
                    sets.append(tuple(letters(n, full)))
                self.assertEqual(sets, list(combinations(SIGNS, 4)))
        for n in (31199, 31235, 31239, 31275):
            with self.assertRaises(ValueError):
                lesson(n, spec)

    def test_identical_patterns_of_l_and_t_are_kept_as_separate_trials(self):
        full = lesson(31200, designs()["broad"])
        bank = eye(full)
        codes = dict(zip("adklotv", SIGNS, strict=True))
        self.assertEqual(bank["bold", codes["l"]], bank["bold", codes["t"]])
        trial = request(31200, 0, full, eye=bank)
        self.assertEqual(len(trial["lessons"]), 96)
        self.assertEqual(len(trial["probes"]), 337)
        repeated = [
            pair
            for pair in trial["probes"][:-1]
            if len(pair["frames"]) == 2 and pair["frames"][0]["cue"] == pair["frames"][1]["cue"]
        ]
        self.assertEqual(len(repeated), 4)
