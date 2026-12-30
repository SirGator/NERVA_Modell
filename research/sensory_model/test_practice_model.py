"""Preserve images and teacher timing when a saved model practices both questions."""

from collections import Counter
from unittest import TestCase

from sensory_organization.trials import digest

from .__main__ import execute, setup
from .audit_question_spacing import BLOCKS, shuffled
from .glyph_inputs import ALL, VIEWS, inputs
from .practice_order import SCHEDULES
from .questions import NEW_PAIRS, PAIRS, displacement, picture
from .samples import curriculum, teaching
from .spatial import measure, signed


class PracticeModel(TestCase):
    def test_all_new_glyphs_include_the_full_width_and_reconstruct_the_cursor_difference(self):
        self.assertEqual(NEW_PAIRS, ("ab", "de", "kn", "lp", "oq", "ts", "vz"))
        self.assertEqual(len(PAIRS), 17)
        for v in VIEWS:
            for c in ALL:
                glyph = inputs()[v][c]
                still = picture(v, c, False)
                moving = picture(v, c, True)
                for k in ("legacy", "paired"):
                    self.assertEqual(measure(signed(glyph), k), measure(signed(still), k))
                self.assertEqual([rgb for p, rgb in glyph], [rgb for p, rgb in still])
                result = displacement(v).copy()
                for p, rgb in still:
                    result[p] = result.get(p, 0) + rgb[0]
                self.assertTrue(all(-255 <= x <= 255 for x in result.values()))
                self.assertEqual([[p, [x] * 3] for p, x in sorted(result.items()) if x], moving)
        self.assertTrue(
            any(
                p not in displacement("bold") and rgb[0] >= 48
                for p, rgb in picture("bold", "k", False)
            )
        )

    def test_cli_exports_exact_chunks_of_the_whole_curriculum(self):
        parser = setup()
        for pair in ("ab", "ed", "uf", "zv"):
            plan = curriculum(31400, 1, pair, "old1")
            args = [
                "lessons",
                "--seed",
                "31400",
                "--world",
                "1",
                "--questions",
                pair,
                "--practice",
                "old1",
            ]
            for j in (0, 2, 4, 6):
                batch = execute(parser.parse_args(args + ["--offset", str(j)]))
                self.assertEqual(batch, plan[j * 48 : (j + 2) * 48])
            self.assertEqual(execute(parser.parse_args(args + ["--blocks", "8"])), plan)
        for options in (
            ["--alternate"],
            ["--offset", "7"],
            ["--blocks", "0"],
            ["--offset", "-1"],
            ["--questions", "wg"],
        ):
            with self.assertRaises(ValueError):
                execute(
                    parser.parse_args(
                        ["lessons", "--questions", "ab", "--practice", "old96", *options]
                    )
                )

    def test_all_schedules_match_the_order_of_the_electrode_experiment(self):
        self.assertEqual(set(SCHEDULES), set(BLOCKS))
        seed = 31402
        pair = "nk"
        base = teaching(seed, 0)
        stream = teaching(seed, 1, offset=2, blocks=6, questions=pair)
        a = teaching(seed, 0, offset=6)
        for mode in SCHEDULES:
            plan = curriculum(seed, 0, pair, mode)
            self.assertEqual(plan[:192], base + stream[:96])
            if mode in ("short", "long"):
                self.assertEqual(plan, base + stream[: 192 if mode == "short" else 288])
            else:
                self.assertEqual(
                    Counter(map(digest, plan[192:])), Counter(map(digest, a + stream[96:192]))
                )
                old, new = iter(a), iter(stream[96:192])
                self.assertEqual(
                    plan[192:],
                    [next(new if is_new else old) for is_new, j in shuffled(mode, seed)[192:]],
                )
