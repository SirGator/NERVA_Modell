"""Keep motor contacts fixed and reject mismatched inputs and secondary-field responses."""

from copy import deepcopy
from unittest import TestCase

from sensory_organization.temporal import mask
from sensory_organization.visual_routes import routes

from .audit_question_dual import check_design, conditions
from .audit_selectivity import selected_bits
from .model import selection
from .question_dual import designs, setting
from .question_memory import original, request
from .reacquisition import PANEL, measures


class DualQuestions(TestCase):
    def test_interventions_change_only_selection_and_prediction_projections(self):
        plans = designs()
        expected = conditions()
        self.assertEqual(len(plans), 36)
        self.assertEqual(set(plans), set(expected))
        paired = selection(31300, [], [], retina="dual", question_memory="source")["timed_visual"]
        self.assertEqual(plans["paired-original"]["config"], paired)
        for k, spec in plans.items():
            dual = check_design(k, spec, expected[k])
            local = k.startswith("local-")
            rows = routes(31300, dual)
            self.assertEqual(
                tuple(tuple(i != local for i in row) for row in rows), routes(31300, paired["dual"])
            )
            cfg = deepcopy(spec["config"])
            if "questions" in cfg["dual"]:
                del cfg["dual"]["questions"]
                cfg["maintenance"]["caps"]["question"] *= 2
            cfg["dual"]["reverse"] ^= local
            self.assertEqual(cfg, paired)
        invalid = deepcopy(plans["blocks-b-cross-original"])
        invalid["config"]["maintenance"]["caps"]["question"] = 1.3
        with self.assertRaises(ValueError):
            check_design("blocks-b-cross-original", invalid, expected["blocks-b-cross-original"])

    def test_two_fields_are_measured_on_the_same_training_and_test_images(self):
        a, b = [request(31300, 0, setting(True, local=v)) for v in (False, True)]

        def inputs(trial):
            return (
                [trial["cue"], *(item["cue"] for item in trial["frames"])] if trial["cue"] else []
            )

        for phase in ["lessons", "probes"]:
            for x, y in zip(a[phase], b[phase], strict=True):
                self.assertEqual(x.get("effect"), y.get("effect"))
                for i, j in zip(inputs(x), inputs(y), strict=True):
                    self.assertEqual(len(i), 48)
                    self.assertEqual(sorted(v ^ 128 for v in i), list(j))

    def test_one_missing_secondary_bit_invalidates_exact_selection_and_transfer(self):
        spec = setting(False, split=("mixed", True, True))
        probes = original(31300, 0, spec)["probes"]
        worlds = []
        for w in range(2):
            answers = []
            for k in PANEL:
                selected = next(
                    (
                        x["cue"]
                        for x in probes[k].get("frames", ())
                        if x["at"] == 2400 + 1200 * (w ^ (k % 2))
                    ),
                    (),
                )
                code = mask(selected)
                bits = (code % (2**128)) << 480 | (code >> 128) << 1059
                self.assertEqual(selected_bits({7901: bits}, True), code)
                answers.append(bits)
            worlds.append(answers)
        good = measures(31300, worlds, probes, spec["config"])
        self.assertEqual([good[k].bit_count() for k in ("internal", "transfer")], [18, 9])
        for k in [72, 240]:
            ix = PANEL.index(k)
            hi = worlds[0][ix] >> 1059
            worlds[0][ix] ^= (hi & -hi) << 1059
        bad = measures(31300, worlds, probes, spec["config"])
        self.assertEqual([bad[k].bit_count() for k in ("internal", "transfer")], [17, 8])
        self.assertEqual(good["correct"], bad["correct"])
