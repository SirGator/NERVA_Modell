"""E9f. Test stopping, elapsed controls, separate probe sets and stable frame provenance."""
import gzip
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from . import stop_score as score


def choice(cue="xx",sent="d",example=None,feedback=None):
    return dict(cue=cue,sent=sent,example=example,feedback=feedback)


class StopScoreTests(TestCase):
    def test_equal_age_probe_restarts_from_the_end_of_teaching(self):
        def teach(rec,texts,source,target,run,arm):
            steps = dict(S=35,K=32,L=48)[arm]
            target.write_text(str(steps))
            return [choice(sent=None)]*(steps-3)+[choice("x ","a"),choice(),choice(" x","a")]
        def advance(rec,source,target,count,*,run):
            start = int(source.read_text())
            target.write_text(str(start+count))
            return list(range(start,start+count))
        def probe(rec,state,view,run):
            return int(state.read_text()),[]
        with TemporaryDirectory() as temp, patch.object(score,"teach",teach), \
                patch.object(score,"probe",probe),patch.object(score.mixed_score,"free",advance):
            folder = Path(temp)
            source = folder/"x0.nvm"
            source.write_text("0")
            for arm,steps in (("S",35),("K",32),("L",48)):
                data,_ = score.measure((None,)*4,(4096,101),source,score.journal.fingerprint(source),arm,folder)
                self.assertEqual(data["tests"],{str(t):steps+t for t in (0,32,128,512)})
                self.assertEqual(data["aligned"],48)
                raw = json.loads(gzip.decompress((folder/(arm+".json.gz")).read_bytes()))
                if steps==48:
                    self.assertIsNone(raw["aligned"])
                    self.assertFalse((folder/"L-aligned.nvm").exists())
                else:
                    self.assertEqual(raw["aligned"]["free"],list(range(steps,48)))
                    self.assertEqual(raw["aligned"]["step"],48-steps)

    def test_shared_prefix_includes_neural_record(self):
        a = dict(choice(),net={"drive":[0,1]})
        b = dict(choice(),net={"drive":[0,2]})
        with self.assertRaisesRegex(ValueError,"learning prefixes"):
            score.report((None,)*4,None,None,None,None,{"S":({},[a]),"L":({},[b,a])})

    def test_exact_budget_can_end_with_or_without_mastery(self):
        full = [choice(sent=None)]*45+[choice("x ","a"),choice(),choice(" x","a")]
        self.assertTrue(score.mastery("S",full))
        self.assertFalse(score.mastery("S",full[:-1]+[choice(" x","d")]))
        self.assertFalse(score.mastery("L",full))
        with self.assertRaisesRegex(ValueError,"premature"):
            score.mastery("S",full[:-1])

    def test_only_first_choices_set_and_reset_evidence(self):
        start = [choice("x ","a"),choice()]
        self.assertTrue(score.mastery("S",start+[choice("xx",None,feedback={"text":"p"}),choice(" x","a")]))
        for row in (choice(" x","a","a"),choice(" x","a",feedback={"text":"q"})):
            with self.assertRaisesRegex(ValueError,"premature"):
                score.mastery("S",start+[row])
        with self.assertRaisesRegex(ValueError,"premature"):
            score.mastery("S",start+[choice(sent=None),choice(" x","a")])
        with self.assertRaisesRegex(ValueError,"continued"):
            score.mastery("S",start+[choice(" x","a"),choice()])

    def test_independent_old_and_novel_probe_sets(self):
        replies = dict.fromkeys(score.stop.DISPLAYS,"d")
        result = score.scores(replies)
        self.assertEqual((len(replies),result["old"],result["new"]),(84,16,16))
        self.assertEqual(result["hits"]["novel_mixed"],12)
        for c in score.stop.NEW+score.stop.MIXED:
            replies[c] = score.stop.expected(c)
        changed = score.scores(replies)
        self.assertEqual((changed["old"],changed["new"]),(16,28))
        self.assertTrue(changed["complete"])
        replies["h "] = None
        self.assertEqual(score.scores(replies)["new"],27)
        del replies["t"]
        with self.assertRaises(ValueError):
            score.scores(replies)

    def test_provenance_ignores_later_appends_but_rejects_unstable_frames(self):
        with TemporaryDirectory() as temp:
            path = Path(temp)
            rows,samples = [],[]
            for j,cue in enumerate(score.stop.probes(7811)):
                rows.append(dict(i=j,j=j,arm="S",phase="blind",feedback=None,example=None,cue=cue,
                                 before="",after="",stimulus=cue,demonstration=cue,t=0,shown=3,
                                 net=dict.fromkeys(score.FROZEN,0)))
                if cue in score.stop.NEW+score.stop.MIXED:
                    samples.append(dict(cue=cue,samples=[[n,cue] for n in (1,2,3)]))
            prefix = "".join(json.dumps(r)+"\n" for r in rows)
            log = path/"journal.jsonl"
            log.write_text(prefix)
            self.assertEqual(score.first_probe(path,7811)[0],rows)
            log.write_text(prefix+'{"arm":"K"')
            self.assertEqual(score.first_probe(path,7811)[1],score.sha256(prefix.encode()).hexdigest())
            stable = path/"stable.jsonl"
            stable.write_text("\n".join(map(json.dumps,samples)))
            self.assertEqual(score.stable_images(path,rows),score.journal.fingerprint(stable))
            samples[0]["samples"][1][1] = "incorrect"
            stable.write_text("\n".join(map(json.dumps,samples)))
            with self.assertRaisesRegex(ValueError,"stable"):
                score.stable_images(path,rows)
