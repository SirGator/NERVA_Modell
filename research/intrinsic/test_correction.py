"""H174. Synthetic lessons, local currents and comparison checks without a guest."""
from collections import Counter
from pathlib import Path
import unittest
from unittest.mock import patch

import numpy as np

from . import correction_audit as audit, correction_build as build, correction_predict as predict
from . import correction_replay as replay, correction_study as lab
from .dendrite import Dendrites


class Teaching(unittest.TestCase):
    def test_equal_keys_and_reversed_instructions(self):
        self.assertEqual(lab.TRAIN, ("frozen", "correct", "reverse"))
        self.assertEqual((lab.START, lab.END), (30768, 32304))
        conditions = list(lab.runs("train"))
        self.assertEqual([a for a, _, _ in conditions], list(lab.TRAIN))
        for arm, part, lessons in conditions:
            order = ([39, 38, 40, 41, 41, 40, 38, 39] if arm == "reverse"
                     else [38, 39, 41, 40, 40, 41, 39, 38])
            self.assertEqual(part, 0)
            self.assertEqual([t for t, _, _ in lessons], order)
            self.assertEqual([c[0] for _, c, _ in lessons], list("bbbbnnnn"))
            self.assertEqual([a for _, _, a in lessons], [True, False, False, True]*2)
        with self.assertRaisesRegex(ValueError, "unknown history"):
            list(lab.lessons("linear"))
        with self.assertRaisesRegex(ValueError, "no separate linear"):
            lab.origin(None, {}, "train", "linear")

    def test_counterbalanced_held_out_pairs(self):
        cases = list(lab.schedule())
        self.assertEqual(lab.ARMS, ("frozen", "correct", "reverse", "linear"))
        self.assertEqual([c.arm for c in cases], [a for a in lab.ARMS for _ in range(24)])
        self.assertEqual(Counter((c.arm, c.cue, c.task) for c in cases),
                         Counter((a, k, t) for a in lab.ARMS for k in "pz" for t in range(34, 46)))
        self.assertEqual(Counter((c.task, c.cue) for c in cases[::2]),
                         {(t, k): 2 for t in range(34, 46) for k in "pz"})
        for j, (c, run) in enumerate(zip(cases, lab.runs("tests"), strict=True)):
            self.assertEqual(run, (c.arm, j % 24, [(c.task, [c.cue], False)]))
            self.assertEqual((c.part, c.gate, c.count), (j % 24, 2, 6))
            self.assertEqual([c.external(i) for i in range(6)], [[c.cue], ["backspace"], [], [], [], []])
            partner = cases[j ^ 1]
            self.assertEqual((partner.arm, partner.cue, partner.task), (c.arm, c.cue, c.task ^ 1))
        for t in range(34, 38):
            self.assertEqual(lab.desk.TASKS[t+8], lab.desk.TASKS[t].replace("Please", "Simply"))

    def test_same_endpoint_for_signed_and_linear(self):
        runs = [dict(arm=a, count=48, pending=[], save=f"train/states/{a}-0.nvm", after=a)
                for a in lab.TRAIN]
        meta = dict(completed=True, study="plan", runs=runs)
        with patch.object(lab.k, "read", return_value=meta), patch.object(lab.journal, "fingerprint", return_value="plan"):
            for arm in lab.ARMS:
                source = "correct" if arm == "linear" else arm
                binary = "hold" if arm == "linear" else "signed"
                self.assertEqual(lab.origin(Path(), {}, "tests", arm),
                                 (f"train/states/{source}-0.nvm", source, lab.END, binary))
            for bad in (dict(count=47), dict(pending=["p"]), dict(arm="reverse"), dict(save="other")):
                with patch.dict(runs[1], bad), self.assertRaisesRegex(ValueError, "wrong lesson"):
                    lab.origin(Path(), {}, "tests", "linear")


class SignedBuild(unittest.TestCase):
    source = "update();\nlet d = c * (n * v - sx);\nlet bound = -2 * X * X * GRID as i64;"

    def generate(self, source, stale=False):
        files = {"hundred/dendrite.rs": source, "other.rs": "unchanged"}
        hashes = {} if stale else build.long_build.hashes(files)
        with patch.object(build.lag_study, "generate", return_value=files), \
                patch.object(build.k, "read", return_value={"sources": hashes}):
            return build.generate(Path())

    def test_only_readout_and_bound_change(self):
        self.assertEqual(self.generate(self.source), {
            "hundred/dendrite.rs": "update();\nlet d = c * (n * v - sx).signum();\nlet bound = -2 * X * GRID as i64;",
            "other.rs": "unchanged"})

    def test_unverified_or_ambiguous_template_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "previous-image reader"):
            self.generate(self.source, stale=True)
        for source in (self.source*2, self.source.replace("sx", "other"), self.source.replace("GRID", "other")):
            with self.assertRaisesRegex(ValueError, "unexpected Rust source"):
                self.generate(source)


class Currents(unittest.TestCase):
    def setUp(self):
        self.d = Dendrites()
        self.x, self.z = np.zeros_like(self.d.sx), np.zeros_like(self.d.sz)
        for x, z in [([0, 5, 0], [1, 4]), ([4, 1, 6], [3, 3])]:
            self.x[:3], self.z[:2] = x, z
            self.d.advance(self.x, self.z, True)
        # C = [[8,-8,12],[-4,4,-6]], Y = [8,0,-2]. The second contact
        # has nonzero covariance but its input is exactly at the mean.
        self.x[:3] = [6, 3, 2]

    def test_sign_is_applied_per_contact_before_summing(self):
        for binary, expected, total in [
                ("signed", [[8, 0, -12], [-4, 0, 6]], [-4, 2]),
                ("hold", [[64, 0, -24], [-32, 0, 12]], [40, -20])]:
            obs, terms = replay.read(self.d, self.x, self.z, binary)
            np.testing.assert_array_equal(terms[:2, :3], expected)
            self.assertEqual(np.count_nonzero(terms), 4)
            self.assertEqual(obs["current"][:2], total)
            self.assertEqual(self.d.n, 2)
        self.x[:3] = [2, 3, 3]
        for binary in ("hold", "signed"):
            obs, terms = replay.read(self.d, self.x, self.z, binary)
            self.assertFalse(terms.any())
            self.assertFalse(any(obs["current"]))

    def test_training_uses_linear_current_before_update(self):
        obs, terms = replay.read(self.d, self.x, self.z, "balanced")
        self.assertEqual((obs["n"], self.d.n), (2, 3))
        self.assertEqual(obs["current"][:2], [40, -20])
        self.assertEqual(terms[0, 0], 64)
        np.testing.assert_array_equal(self.d.sx[:3], [10, 9, 8])
        with self.assertRaisesRegex(ValueError, "reader"):
            replay.read(self.d, self.x, self.z, "linear")
        with patch.object(self.d, "advance", return_value=dict(current=[])):
            with self.assertRaisesRegex(ValueError, "linear check"):
                replay.read(self.d, self.x, self.z, "hold")

    def test_preview_predictions_match_hand_calculation(self):
        study = dict(study="H174", setup="ok")
        runs = [dict(arm=arm, after="ok") for arm in lab.TRAIN]
        meta = dict(protocol="H174", study="ok", completed=True, runs=runs)
        setup = dict(entries=[dict(image="blank")])
        with patch.object(lab.k, "read", side_effect=[study, meta]), \
                patch.object(lab.journal, "fingerprint", return_value="ok"), \
                patch.object(lab, "setup", return_value=(setup, None)), \
                patch.object(lab.k, "pixels", return_value=bytes(800*1280*3)), \
                patch.object(predict, "image", return_value=self.x), \
                patch.object(predict, "memory", return_value=self.d):
            record = predict.predict(Path())
        self.assertEqual(predict.lookup(record, "correct", 34)[:2], [-4, 2])
        self.assertEqual(predict.lookup(record, "linear", 34)[:2], [40, -20])
        self.assertEqual(self.d.n, 2)
        for arm, task in (("bad", 34), ("correct", 33), ("linear", 46)):
            with self.assertRaisesRegex(ValueError, "unknown condition"):
                predict.lookup(record, arm, task)


class Comparison(unittest.TestCase):
    def test_controls_count_images_separately_from_keys(self):
        rows = [dict(arm=arm, external=lab.lab.teacher(cue, again, slot), sensor=(i, slot))
                for arm in lab.TRAIN for i, (_, cue, again) in enumerate(lab.lessons(arm))
                for slot in range(6)]
        self.assertEqual(audit.controls(rows), dict(identical_inputs=48, taps=24))
        rows[0]["sensor"] = "changed"
        self.assertEqual(audit.controls(rows)["identical_inputs"], 47)
        rows[-1]["external"] = ["z"]
        with self.assertRaisesRegex(ValueError, "unbalanced"):
            audit.controls(rows)

    def test_quartet_scoring_is_by_task_not_presentation_order(self):
        for base in (34, 38, 42):
            group = [dict(arm="correct", cue="p", task=base+i, trial=10+i, once=i%2==0, silent=i%2==1)
                     for i in range(4)]
            score = audit.quartet(base, group[::-1])
            self.assertEqual((score["base"], score["responses"], score["hits"]), (base, "CSCS", 4))
            self.assertEqual(score["trials"], [10, 11, 12, 13])
            group[2]["once"] = False
            self.assertEqual(audit.quartet(base, group)["responses"], "CS?S")
            group[2]["cue"] = "z"
            with self.assertRaisesRegex(ValueError, "incomplete quartet"):
                audit.quartet(base, group)
        with self.assertRaisesRegex(ValueError, "wording"):
            audit.quartet(46, [])

    def test_compare_checks_upstream_through_first_different_action(self):
        width = len(lab.k.PORTS)
        record = dict(currents={a:dict(signed=[[t]*width for t in range(34, 46)],
                                       linear=[[-t]*width for t in range(34, 46)]) for a in lab.TRAIN})
        batches = []
        for i, c in enumerate(lab.schedule()):
            batch = [dict(trial=i, executed=[], sent=[], sensor=(c.task, c.cue, j),
                          net=dict(bins=[], dendritic=dict(excitation=[j], current=[0]*width)))
                     for j in range(6)]
            batch[1]["net"]["dendritic"]["current"] = [c.task*(-1 if c.arm == "linear" else 1)]*width
            if (c.arm, c.task, c.cue) == ("linear", 42, "p"):
                changed = i
                batch[1]["net"]["dendritic"]["current"][lab.k.PORTS.index("p")] = 0
                batch[2]["sent"] = ["p"]
                batch[3].update(executed=["p"], sensor="different after key")
            batches.append(batch)
        with patch.object(audit.k, "read", return_value=record), \
                patch.object(predict, "predict", return_value=record), \
                patch.object(audit.journal, "fingerprint", return_value="ok"):
            result = audit.compare(None, batches, None)
            self.assertEqual(result["currents"][changed], dict(trial=changed, matches=width-1,
                             expected=-42, observed=0, first=["p"]))
            self.assertEqual(len(result["paired"]), 24)
            self.assertEqual([r for r in result["paired"] if r["first_difference"] is not None],
                             [dict(task=42, cue="p", first_difference=2)])
            for bad in (dict(sensor="changed"), dict(executed=["p"]),
                        dict(net=dict(bins=[], dendritic=dict(excitation=[999])))):
                with patch.dict(batches[changed][2], bad), self.assertRaisesRegex(ValueError, "upstream prefix"):
                    audit.compare(None, batches, None)
            with patch.object(predict, "predict", return_value={}), self.assertRaisesRegex(ValueError, "forecast"):
                audit.compare(None, batches, None)
