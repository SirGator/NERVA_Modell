from collections import Counter
from itertools import product
from unittest import TestCase

from sensory_organization.temporal import mask
from sensory_organization.trials import NOVEL, bank, targets

from .audit_selectivity_confirmation import paired
from .retention import job
from .selectivity import BITS, SIGNS, designs, letters, measure, mode, panel, request
from .selectivity_confirmation import SEEDS, comparison


class Selectivity(TestCase):
    def test_compare_net_improvement_and_retained_movements_by_whole_start(self):
        base = {"balanced": 0.5, "novel": 0, "familiar": 1}
        switched = {"balanced": 0.75, "novel": 0.5, "familiar": 1}
        starts = {
            n: {
                "original": base,
                "strict": base,
                "incoming": base,
                "output": switched if n % 4 else base,
            }
            for n in SEEDS
        }
        results = comparison(starts)
        paired({"starts": starts, "comparisons": results})
        self.assertEqual(results["original"]["above_margin"], 24)
        self.assertEqual(results["strict"]["above_margin"], 18)
        self.assertAlmostEqual(results["incoming"]["mean"], 0.1875)

    def test_existing_lesson_streams_and_identical_probes_across_worlds(self):
        for k in ("original", "output", "return"):
            spec = designs()[k]
            first = request(30809, 0, spec)
            self.assertEqual(len(first["probes"]), 337)
            for w in BITS:
                trial = request(30809, w, spec)
                self.assertEqual(first["probes"], trial["probes"])
                self.assertEqual(trial["lessons"], job(30809, w, spec)["lessons"])

    def test_rotation_assigns_every_letter_to_both_roles(self):
        spec = mode(rotation=30840)
        taught = [letters(seed, spec) for seed in range(30840, 30875)]
        self.assertEqual(len(set(taught)), 35)
        self.assertEqual(Counter("".join(taught)), dict.fromkeys(SIGNS, 20))
        self.assertEqual(taught, [letters(seed, spec) for seed in range(30875, 30910)])
        eye = bank("still")
        for i, group in enumerate(taught):
            seen = {tuple(a["frames"][0]["cue"]) for a in request(30840 + i, 0, spec)["lessons"]}
            self.assertEqual(seen, {eye[v, k] for v, k in product(("base", "zoom", "font"), group)})

    def test_tied_motor_activity_and_wrong_inner_patterns_are_counted_separately(self):
        spec = mode()
        seed = 30809
        known = dict(zip(SIGNS[:4], targets(seed, 0), strict=True))
        book = bank("still")
        outputs = [[], []]
        for v, pair, q in panel():
            for w in BITS:
                sign = pair[w ^ q]
                bits = mask(book[v, sign]) << 480
                if sign in known:
                    bits |= 1 << (608 + 8 * known[sign])
                outputs[w].append(bits)
        for out in outputs:
            out.append(0)
        rates, groups = measure(seed, spec, outputs)
        self.assertEqual(len(groups), 7 * len(NOVEL))
        self.assertEqual(set(groups.values()), {28})
        self.assertEqual(rates["balanced"], 1)
        self.assertEqual(rates["full"], 1)
        idx = panel().index((NOVEL[0], ("h", "x"), 0))
        outputs[0][idx] |= (1 << 608) | (1 << 616)
        outputs[1][idx] ^= 1 << 480
        rates, groups = measure(seed, spec, outputs)
        self.assertEqual(groups[NOVEL[0] + "-h"], 27)
        self.assertAlmostEqual(rates["novel_tie"], 1 / 252)
        self.assertAlmostEqual(rates["novel"], 251 / 252)
        self.assertEqual(rates["novel_active"], 0)
        self.assertEqual(rates["familiar"], 1)
        self.assertAlmostEqual(rates["familiar_exact"], 335 / 336)
