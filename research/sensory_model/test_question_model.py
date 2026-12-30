"""Preserve a learned question circuit and compare actual RGB episodes to the electrode study."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless

from sensory_organization.foreground import raw
from sensory_organization.trials import NOVEL, TRAIN, encode

from .__main__ import setup
from .glyph_inputs import inputs
from .model import (
    FIELD,
    META,
    VISUAL,
    Model,
    executable,
    fingerprint,
    selection,
    transduce,
)
from .question_confirmation import designs
from .question_memory import request
from .question_rates import variant
from .questions import PAIRS, RATES, displacement, picture
from .samples import stimulation, teaching
from .spatial import measure, signed


class QuestionInputs(TestCase):
    def test_registered_source_and_gradient_options_leave_the_motor_thresholds_alone(self):
        for profile in RATES:
            actual = selection(1, [], [], question_memory=profile)["timed_visual"]
            expected = (
                designs()["physical-source"] if profile == "source" else variant(profile, False)
            )
            self.assertEqual(actual, expected["config"])
            args = setup().parse_args(
                ["train", "output", "--question-memory", profile, "--questions", "uf"]
            )
            self.assertEqual((args.question_memory, args.questions), (profile, "uf"))
        self.assertNotIn("slow", selection(1, [], [], continuous=True)["timed_visual"])
        with self.assertRaises(ValueError):
            selection(1, [], [], question_memory="bad")

    def test_uf_and_fu_change_only_the_first_image(self):
        def samples(pair):
            return teaching(31310, 1, offset=2, blocks=4, questions=pair)

        a, b, c = map(samples, PAIRS[:3])
        for left, middle, right in zip(a, b, c, strict=True):
            for other in (middle, right):
                self.assertEqual(left["effect"], other["effect"])
                self.assertEqual(left["frames"][1:], other["frames"][1:])
                self.assertNotEqual(left["frames"][0], other["frames"][0])
            self.assertNotEqual(middle["frames"][0], right["frames"][0])
        with self.assertRaises(ValueError):
            samples("wu")
        with self.assertRaises(ValueError):
            stimulation("move", "uim", "111", [(0, 0)] * 3)

    def test_new_questions_use_only_a_translation_and_the_recorded_cursor(self):
        for v in TRAIN + NOVEL:
            for q in "uf":
                a, b = (picture(v, q, t) for t in (False, True))
                glyph = inputs()[v][q]
                self.assertEqual(len({p - r for (p, _), (r, _) in zip(a, glyph, strict=True)}), 1)
                self.assertEqual([rgb for p, rgb in a], [rgb for p, rgb in glyph])
                for layout in ("legacy", "paired"):
                    self.assertEqual(measure(signed(a), layout), measure(signed(glyph), layout))
                change = displacement(v).copy()
                for p, color in a:
                    self.assertEqual(change[p], -255)
                    change[p] += color[0]
                self.assertEqual(
                    {p: z for p, z in change.items() if z}, {p: rgb[0] for p, rgb in b}
                )


@skipUnless(executable().is_file(), "build sensory_organization first")
class QuestionCircuit(TestCase):
    def test_output_limits_and_rgb_order_match_the_original_simulation_even_on_resume(self):
        seed = 31310
        a = teaching(seed, 0)
        b = teaching(seed, 1, offset=2, blocks=4, questions="uf")
        lesson = request(seed, 0, designs()["physical-source"])["lessons"]
        images = [raw("stimuli")["joint", "h"]]
        with TemporaryDirectory() as tmp:
            d = Path(tmp)
            first = Model.fit(executable(), d / "a", seed, a, images, question_memory="source")
            actual = transduce(executable(), first.folder / FIELD, a + b, True)
            self.assertEqual(encode([x | {"frozen": False} for x in actual]), encode(lesson))
            second = Model.fit(executable(), d / "b", seed, b, [], parent=first)
            full = Model.fit(executable(), d / "all", seed, a + b, images, question_memory="source")
            for name in (FIELD, VISUAL, META):
                self.assertEqual(fingerprint(second.folder / name), fingerprint(full.folder / name))
            self.assertEqual(second.question_memory, "source")
            samples = [
                stimulation("joint", q + "im", bits, [(0, 0)] * 3)
                for bits in ("000", "111")
                for q in "wguf"
            ]
            out = Model.load(second.folder, executable()).predict(samples)
            self.assertEqual([v["motor"] for v in out], [0, 2, 2, 0] * 2)
            self.assertEqual(out[:4], out[4:])
            with self.assertRaises(ValueError):
                Model.fit(
                    executable(), d / "wrong", seed, b, [], parent=first, question_memory="low"
                )
            path = second.folder / META
            meta = json.loads(path.read_bytes())
            self.assertEqual((meta["format"], meta["circuit"]), (10, 3))
            for patch in (
                {"question_memory": True},
                {"question_memory": "bad"},
                {"retina": None},
                {"circuit": 2},
                {"format": 3},
            ):
                path.write_text(json.dumps(meta | patch))
                with self.assertRaises(ValueError):
                    Model.load(second.folder, executable())
            path.write_text(json.dumps(meta | {"question_memory": "reverse"}))
            with self.assertRaises(ValueError):
                Model.load(second.folder, executable()).predict(samples[:1])

    def test_fixed_rates_can_coexist_with_a_saved_dual_sensor(self):
        seed = 31340
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            settings = {"question_memory": "reverse", "retina": "dual-contrast", "fragmented": True}
            first = Model.fit(
                executable(),
                root / "start",
                seed,
                teaching(seed, 0),
                [raw("stimuli")["bold", "h"]],
                **settings,
            )
            second = Model.fit(
                executable(),
                root / "end",
                seed,
                teaching(seed, 1, offset=2, questions="fu"),
                [],
                parent=first,
            )
            for k, v in settings.items():
                self.assertEqual(getattr(second, k), v)
            cases = [stimulation("bold", q + "im", "011", [(0, 0)] * 3) for q in "wgfu"]
            self.assertEqual(
                second.predict(cases), Model.load(second.folder, executable()).predict(cases)
            )
