"""E9f starting graphs. Use synthetic records, no guest or executable."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from observatory import journal
from . import stop_birth as birth
from .transfer_audit import FROZEN


class StopBirthTests(TestCase):
    def test_population_grid_and_labels(self):
        self.assertEqual(len(set(birth.PAIRS)),9)
        self.assertEqual(birth.label(*birth.GUEST),"n32768-s101")
        self.assertEqual({p[0] for p in birth.PAIRS},{4096,16384,32768})
        self.assertEqual({p[1] for p in birth.PAIRS},{101,102,103})
        for pair in ((16384,91),(0,0),(4096.,102)):
            with self.assertRaises(ValueError):
                birth.label(*pair)
        with self.assertRaises(ValueError):
            birth.folder(Path("lab"),"7811-reverse",birth.GUEST)

    def test_x0_uses_original_spacing_and_refractory_sensors(self):
        check = birth.Numerical("ad","echo",{}, {},width=0,wiring=101)
        check.changes = {("",""):[],("","x"):[7],("x","xa"):[7,8]}
        original = [dict(cue="x",example="a")]
        net = dict(start=1,end=50000,active=[7],views=[[],[7],[7,8]],consequence=[],choice=None,
                   spikes=[[151,7],[601,8]],drive=[0.,0.],edges=[0,0],neurons=1156,synapses=2,
                   **dict.fromkeys(FROZEN,0))
        def evaluate(**changes):
            return birth.audit_batch(check,birth.field.Plasticity(),[],"x0",
                                     [dict(net=dict(net,**changes),sent=None)],original)
        self.assertEqual(evaluate(),[])
        self.assertEqual(check.totals["potentials"],2)
        for changed in (dict(spikes=[[301,7],[601,8]]),dict(spikes=[[151,7],[601,7],[601,8]]),
                        dict(neurons=17540),dict(drive=[.1,.1]),dict(consequence=[1])):
            with self.subTest(change=changed),self.assertRaises(ValueError):
                evaluate(**changed)

    def test_changed_background_is_rejected(self):
        def row(port):
            return dict(net=dict(start=1),noise=dict(arrivals=[[123,port]]))
        with self.assertRaisesRegex(ValueError,"background"):
            birth.audit_batch(None,None,[],"base",[row(0)],[row(1)])

    def test_verify_every_branch_and_refuse_changed_trace_on_resume(self):
        with TemporaryDirectory() as temp:
            lab,name,pair = Path(temp),"7811-normal",birth.GUEST
            path = birth.folder(lab,name,pair)
            sources = [lab/"09/echo-stop",lab/"09"/name/"journal.jsonl",lab/"08/long"/name/"journal.jsonl"]
            for source in sources:
                source.parent.mkdir(parents=True,exist_ok=True)
                source.write_text("test")
            def build(context,pair,dest):
                digests,arms,end = {},{},0
                for arm,n,lag in birth.STAGES:
                    state,trace = dest/(arm+".nvm"),dest/(arm+"-learn.json.gz")
                    state.write_text(arm)
                    trace.write_text(arm)
                    digests[arm] = journal.fingerprint(state)
                    end += n*50000
                    graph = dict(fixed=pair[0]*3+2,next=end+1,plastic=0,sha256=digests[arm])
                    arms[arm] = dict(graph=graph,training=dict(replies=[None]*n,plastic=0),
                                     lag=lag,trace=journal.fingerprint(trace))
                sha = journal.fingerprint(sources[0])
                journal.store(dest/"results.json",dict(seed=7811,layout="normal",hidden=pair[0],wiring=pair[1],
                              binary=sha,journal=sha,calibration=sha,branches=arms,checkpoints=digests))
            with patch.object(birth,"build",side_effect=build) as called:
                first = birth.publish(lab,name,pair,None)
                self.assertEqual(first,(path/"x0.nvm",journal.fingerprint(path/"x0.nvm")))
                self.assertEqual(first,birth.publish(lab,name,pair,None))
                (path/"wrong-learn.json.gz").write_text("different")
                with self.assertRaisesRegex(ValueError,"wrong"):
                    birth.publish(lab,name,pair,None)
                called.assert_called_once()
