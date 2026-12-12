"""Small timing and drawing tests with no VM, archive, font or encoder dependencies."""
from dataclasses import replace
from unittest import TestCase
from unittest.mock import patch

from PIL import Image, ImageDraw

from . import cinema_effect as ce
from .cinema import Mark


def example():
    rows = [dict(phase="practice",trial=0,t=0)] * ce.PRACTICE
    actions = [dict(type="snapshot",values=[name]) for name in ce.SNAPSHOTS.values()]
    marks = [Mark(0,ce.PRACTICE-1,0,0)]
    for action, phase in enumerate(ce.DIRECTORIES):
        for trial in range(8 if phase=="var" else 1):
            for slot, key in enumerate(("l","s","ret",None,None,None)):
                i = len(rows)
                t = 10*i
                rows.append(dict(i=i,phase=phase,trial=trial,slot=slot,sent=key,copy=26 if slot==3 else None,
                                 t=t,decided=t+2,captured=t+6,net=dict(active=list(range(ce.ACTIVE)))))
                marks += [Mark(t+1,i-1,action,0), Mark(t+2,i,action,0), Mark(t+2,i,action,0)]
    return marks,rows,actions


class DisclosureTest(TestCase):
    def test_decisions_observations_and_repeated_frames(self):
        marks,rows,actions = example()
        first,views = ce.timeline(marks,rows,actions)
        self.assertEqual(first,1)
        self.assertEqual(len(views),len(marks)-1)
        self.assertIsNone(views[0].choice)
        i = ce.PRACTICE
        self.assertEqual(views[1].choice,i)
        self.assertIsNone(views[6].enter)
        self.assertEqual(views[7].enter,i+2)
        self.assertEqual(views[7],views[8])
        self.assertIsNone(views[9].response)
        self.assertEqual(views[10].response,i+3)
        self.assertEqual(views[17].response,i+3)
        self.assertIsNone(views[18].response)  # /usr restore
        self.assertIsNone(views[18].choice)

    def test_score_waits_for_each_complete_block(self):
        marks,rows,actions = example()
        _,views = ce.timeline(marks,rows,actions)
        for block in (1,2):
            pos = ((2+4*block-1)*6+3)*3+1
            self.assertEqual(views[pos-1].scored,block-1)
            self.assertEqual(views[pos].scored,block)
            self.assertEqual(views[pos+1].scored,block)

    def test_early_or_skipped_decision(self):
        marks,rows,actions = example()
        for bad in (replace(marks[2],captured=marks[2].captured-1),
                    replace(marks[2],sample=ce.PRACTICE+1)):
            with self.assertRaisesRegex(ValueError,"decision"):
                ce.timeline(marks[:2]+[bad]+marks[3:],rows,actions)

    def test_bad_feedback_rejected(self):
        for change in (dict(copy=0),dict(net={"active":[]}),dict(trial=4)):
            marks,rows,actions = example()
            rows[ce.PRACTICE+3].update(change)
            with self.assertRaisesRegex(ValueError,"observation"):
                ce.timeline(marks,rows,actions)

    @patch("echo.cinema_effect.label")
    def test_render_pending_without_access_to_future_data(self,mock_label):
        marks,rows,actions = example()
        _,views = ce.timeline(marks,rows,actions)
        pending = next(v for v in views if v.phase=="var" and v.enter is not None)
        # Truncate the journal at the decision. Remove every result and every later forecast.
        layout = ce.Layout(dict(seed=1,layout="normal"),rows[:pending.choice+1],actions,
                           {pending.enter:dict(drive=[0.0]*ce.SIZE,at=123)},
                           {ce.effect.PRIMARY:{}, "n0":{}})
        layout.panel(pending)
        labels = [str(c.args[3]) for c in mock_label.call_args_list]
        self.assertIn("Next observation pending",labels)
        self.assertEqual(labels.count("Pending"),4)


class PredictionTest(TestCase):
    def setUp(self):
        self.rows = [None]*ce.PRACTICE
        trace = []
        for i in range(3):
            row = ce.PRACTICE+i
            self.rows.append(dict(i=row,net={},port=0))
            trace.append(dict(row=row,sent_ns=100*i,received_ns=100*i+99,motor={},
                              forecast=dict(copy=0,drive=[0.]*ce.SIZE,observed=50000*i,
                                            at=50000*(i+1)-ce.LEAD)))
        self.raw = dict(training=trace[:2],tests=dict(home=["later replay"],usr=[],var=trace[2:]))

    def test_learning_then_frozen_transfer_only(self):
        result = ce.chronological(self.raw,self.rows)
        self.assertEqual(len(result),3)
        self.assertIs(result[ce.PRACTICE],self.raw["training"][0]["forecast"])
        self.assertIs(result[ce.PRACTICE+2],self.raw["tests"]["var"][0]["forecast"])

    def test_future_observation_or_wrong_model_time(self):
        item = self.raw["training"][0]
        item["received_ns"] = 100
        with self.assertRaisesRegex(ValueError,"precede"):
            ce.chronological(self.raw,self.rows)
        item["received_ns"] = 99
        item["forecast"]["at"] += 1
        with self.assertRaisesRegex(ValueError,"precede"):
            ce.chronological(self.raw,self.rows)

    def test_wrong_motor_record(self):
        self.raw["tests"]["var"][0]["motor"]["choice"] = 1
        with self.assertRaisesRegex(ValueError,"Inconsistent"):
            ce.chronological(self.raw,self.rows)

    def test_layers_and_no_clipping(self):
        img = Image.new("RGB",(98,98))
        for sign in (0,1):
            ce.retina(ImageDraw.Draw(img),0,0,96,sign,active=[25,576+26])
            self.assertEqual(img.getpixel((4+4*sign,4)),ce.rgb(ce.MINT))
            self.assertEqual(img.getpixel((8-4*sign,4)),ce.rgb(ce.BG))
        self.raw["training"][0]["forecast"]["drive"][0] = ce.MAP_MAX+1
        with self.assertRaisesRegex(ValueError,"Inconsistent"):
            ce.chronological(self.raw,self.rows)
