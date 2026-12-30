"""Persist the regional gate independently from later question and motor practice."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless

from sensory_organization.foreground import raw
from sensory_organization.trials import NOVEL

from .__main__ import execute, setup
from .field_regions import designs
from .model import FIELD, META, Model, executable, field, fingerprint
from .samples import fit_example, stimulation, teaching


class Regional(TestCase):
    def test_only_the_local_circuit_changes(self):
        for retina in (None, "dual-edges"):
            base = field([], [], retina=retina)
            regions = field([], [], retina=retina, regional=True)
            self.assertEqual(
                regions["settings"].pop("regions"), designs()["local-front"]["regions"]
            )
            self.assertEqual(regions, base)
        opts = setup().parse_args(["train", "d", "--input", "-", "--extra-view", "bold"])
        with self.assertRaises(ValueError):
            execute(opts)

    @skipUnless(executable().is_file(), "build sensory_organization first")
    def test_three_retinal_memories_survive_while_new_questions_are_practiced(self):
        seed = 31310
        with TemporaryDirectory() as tmp:
            d = Path(tmp)
            initial = fit_example(
                executable(),
                d / "one",
                "zoom2",
                seed,
                0,
                regional=True,
                extra_views=("joint", "bold"),
                question_memory="source",
            )
            change = teaching(seed, 1, offset=2, questions="uf")
            second = Model.fit(executable(), d / "two", seed, change, [], parent=initial)
            self.assertEqual(
                fingerprint(initial.folder / FIELD), fingerprint(second.folder / FIELD)
            )
            self.assertTrue(second.regional)
            self.assertEqual(second.question_memory, "source")
            cases = [(v, q + "im") for v in NOVEL for q in "wguf"]
            rows = second.predict(
                [
                    stimulation(v, p, motion, [(1, -1), (-1, 1), (1, 1)])
                    for motion in ("111", "000")
                    for v, p in cases
                ]
            )
            self.assertEqual(rows[: len(cases)], rows[len(cases) :])
            with self.assertRaises(ValueError):
                Model.fit(
                    executable(), d / "wrong", seed, change, [], parent=second, regional=False
                )
            path = second.folder / META
            meta = json.loads(path.read_bytes())
            self.assertEqual((meta["format"], meta["circuit"]), (11, 3))
            for patch in (
                {"regional": 1},
                {"regional": False},
                {"circuit": 1},
                {"format": 10},
                {"question_memory": None},
            ):
                path.write_text(json.dumps(meta | patch))
                with self.assertRaises(ValueError):
                    Model.load(second.folder, executable())

    @skipUnless(executable().is_file(), "build sensory_organization first")
    def test_basic_and_two_field_variants_are_distinct(self):
        with TemporaryDirectory() as tmp:
            d = Path(tmp)
            for i, opts in enumerate(({}, {"retina": "dual-edges", "fragmented": True})):
                first = Model.fit(
                    executable(),
                    d / str(i),
                    123,
                    teaching(123, 0)[:2],
                    [raw("stimuli")["bold", "h"]],
                    regional=True,
                    **opts,
                )
                self.assertEqual(first.continuous, bool(opts))
                self.assertTrue(first.regional)
                cases = [stimulation("bold", "wim", m, [(0, 0)] * 3) for m in ("111", "000")]
                x, y = Model.load(first.folder, executable()).predict(cases)
                self.assertEqual(x, y)
