"""Small synthetic checks. Independent of Ollama, the VM, recordings and torch."""
from collections import Counter
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
from observatory import journal
from . import evaluate, fields, holdout, identity, paths, step_reference, text_audit, visual


class VisionTest(unittest.TestCase):
    def setUp(self):
        self.blank = np.zeros((4, 12, 3),dtype=np.int16)
        self.blank[:,0:3] = 255
        self.sample = np.zeros_like(self.blank)
        self.sample[2,1] = 255
        self.sample[:,3:6] = 255
        self.rect = (0,0,3,4)

    def test_uniform_motion_and_glyph(self):
        self.assertEqual(fields.geometry(self.blank,[self.sample]),self.rect)
        self.assertEqual(fields.encode(self.blank,self.sample,self.rect),[1])
        self.sample[2,1] = 0
        self.assertEqual(fields.encode(self.blank,self.sample,self.rect),[])
        self.sample[3,5] = 0
        self.assertEqual(fields.encode(self.blank,self.sample,self.rect),[2])
        self.sample[2,1] = 255
        self.assertEqual(fields.encode(self.blank,self.sample,self.rect),[1,2])

    def test_off_line_and_wrong_marker(self):
        with self.assertRaises(ValueError):
            fields.encode(self.blank,self.sample,(0,0,3,3))
        self.sample[0,4] = 50
        with self.assertRaises(ValueError):
            fields.geometry(self.blank,[self.sample])

    def test_canonical_receptors_and_missing_signal(self):
        a,b = [2,3],[1,2]
        proto = identity.recognize([a,b],5)
        self.assertEqual(proto, identity.recognize([b,a],5))
        self.assertEqual(identity.project("joint",[1],a,proto),[1,6])
        self.assertEqual(identity.project("separate",[1],a,proto),[6])
        self.assertEqual(identity.project("separate",[1],[2,4],proto),[1])
        with self.assertRaises(ValueError):
            identity.recognize([a,a],5)

    def test_pair_reference_has_no_unrequested_channel(self):
        request = dict(pair_inputs=4, probes=[[1],[1,2],[0,2,3]],lessons=[dict(cue=[2,3])])
        expanded = fields.expanded(request)
        self.assertEqual(expanded["probes"],[[1],[1,2,7],[0,2,3,5,6,9]])
        self.assertEqual(expanded["lessons"][0]["cue"],[2,3,9])

    def test_ties_and_no_winner(self):
        for scores in [[12,11.999998],[1e-6,0],[-1,-1.1],[0.,0.]]:
            self.assertIsNone(visual.winner(scores))
        self.assertEqual(visual.winner([12.,11.999]),0)

    def test_changed_measurement_rejected(self):
        req = dict(inputs=3, effects=[[1],[2]],rule="delta",
                   lessons=[dict(cue=[0],effect=[2])],probes=[[0],[1]])
        obs = dict(training=[dict(overlap=[0,1],port=1,before=[0,0],after=[0,1])],
                   probes=[dict(scores=[0,1],port=1),dict(scores=[0,0],port=None)])
        self.assertEqual(visual.verify(req,obs),0.)
        obs["probes"][1]["scores"] = [-.1,0.]
        with self.assertRaises(ValueError):
            visual.verify(req,obs)

    def test_label_exclusion(self):
        rows = [dict(phase="lesson" if i<9 else "blind",arm="x5",net=dict(views=[[],[1],[2]]),
                     expected="SECRET", cue="TOKEN") for i in range(65)]
        req, _ = visual.episode(rows,[[2],[3]],"x5","inverted")
        self.assertNotIn("SECRET",json.dumps(req))
        self.assertNotIn("TOKEN",json.dumps(req))
        self.assertEqual(req["effects"],[[3],[2]])
        with self.assertRaises(ValueError):
            visual.episode(rows[:-1],[[2],[3]],"x5","delta")

    def test_archive_rejects_altered_binary(self):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            (folder/"model").write_bytes(b"frozen")
            model = journal.fingerprint(folder/"model")
            (folder/"report.json").write_text(json.dumps({"binary":model}))
            (folder/"inputs.sha256").write_text("".join(
                f"{journal.fingerprint(Path(v.__file__))}  research/fast_memory/{v.__name__.split('.')[-1]}.py\n"
                for v in (fields,visual)))
            (folder/"SHA256SUMS").write_text("".join(
                f"{journal.fingerprint(folder/k)}  {k}\n" for k in ("model","report.json","inputs.sha256")))
            self.assertEqual(holdout.verify_archive(folder)["binary"],model)
            (folder/"model").write_bytes(b"changed")
            with self.assertRaises(ValueError):
                holdout.verify_archive(folder)


class PathTest(unittest.TestCase):
    def test_pairing_and_independent_summary(self):
        records = {}
        for seed in paths.SEEDS:
            a,b = paths.cases(seed)
            self.assertEqual(a.queries,b.queries)
            self.assertEqual(a.rules[:24],b.rules[:24])
            self.assertEqual(len(set(a.rules)),24)
            self.assertEqual(len(set(b.rules)),26)
            groups = Counter((len(x),x!=y) for x,y in zip(a.reference(),b.reference(),strict=True))
            self.assertEqual(groups, Counter((n,c) for n in paths.LENGTHS for c in (True,False)))
            records[str(seed)] = {r.condition:dict(scores={"perfect":paths.score(r,r.reference())}) for r in (a,b)}
        totals = evaluate.summarize(records)["perfect"]
        self.assertEqual((totals["steps"],totals["correct"],totals["affected_both"],totals["preserved_both"]),
                         (480,128,32,32))

    def test_permissive_score_does_not_consult_expected(self):
        response = "\n".join(f"{n}. aB" for n in range(8))
        self.assertEqual(paths.parse(response,True),["AB"]*8)
        self.assertNotEqual(paths.parse(response),["AB"]*8)
        self.assertEqual(paths.parse("AB"),[""]*8)
        with self.assertRaises(ValueError):
            paths.score(paths.cases(71032)[0],["A"])

    def test_feedback_reuses_actual_answer_and_rejects_malformed_rows(self):
        case = paths.Case(1,"custom",(("A","0","B"),("B","0","A")),(("A","00"),))
        def generate(i,prompt,n):
            self.assertEqual(n,1)
            if i:
                self.assertIn("Queries\nL 0\n",prompt)
            return dict(done=True,model=step_reference.MODEL,response='["L"]' if not i else '["Z"]')
        row = step_reference.rollout(case,generate)
        self.assertFalse(row["history"][-1]["valid"])
        self.assertEqual(row["scores"][0]["output"],"L")
        self.assertFalse(row["scores"][0]["exact"])

    def test_missing_transition_silent_and_stale_state_detected(self):
        case = paths.Case(1,"custom",(),(("A","0"),))
        step = dict(active=[25],scores=[0.]*12,port=None)
        result = dict(training=[],output=[dict(answer="",steps=[step])])
        self.assertEqual(evaluate.verify(case,"delta",result),([""],0.))
        step["active"] = [26]
        with self.assertRaises(ValueError):
            evaluate.verify(case,"delta",result)


class TextTest(unittest.TestCase):
    def test_overlapping_matches(self):
        self.assertEqual(text_audit.longest(b"aaaa",b"baaaac"),4)
        self.assertEqual(text_audit.longest(b"abc",b"z"),0)
        self.assertEqual(text_audit.longest(b"abc",b""),0)

    def test_prequential_order_and_causal_counts(self):
        prior = [1/256]*3
        counts, weights = text_audit.train_layer(b"aba",0,prior,[0.]*288)
        self.assertEqual(prior[0],1/256)
        self.assertEqual(prior[1],1/512)
        self.assertAlmostEqual(prior[2],(1+2/256)/4)
        self.assertGreater(weights[0,0][0],0)
        self.assertEqual(counts[b""],[3,{97:2,98:1}])

    def test_reject_incomplete_free_output(self):
        samples = [dict(seed=s,prompt=p,bytes=[65,10],text="A\n",ended=True)
                   for p in ("I ","The ","What ","My ") for s in range(741,745)]
        self.assertEqual(text_audit.audit_samples(b"AB",samples)["complete_copies"],16)
        samples[-1]["ended"] = False
        with self.assertRaises(ValueError):
            text_audit.audit_samples(b"AB",samples)


if __name__ == "__main__":
    unittest.main()
