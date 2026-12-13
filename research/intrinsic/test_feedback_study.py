import unittest
from unittest.mock import Mock,patch

from . import feedback_audit as audit, feedback_study as lab, feedback_desk as desk


def lesson(arm,last):
    rows = [dict(arm=arm,image="empty") for i in range(17)]
    rows[15].update(sent=last,after="typed")
    frame = "typed" if arm=="view" else "empty"
    rows[-1].update(trial=0,task=8,role="feedback",sent=[],external=[],executed=last,
                    image=frame,after=frame,net=dict(keys=["s"]))
    return rows


class FeedbackStudy(unittest.TestCase):
    def test_schedule(self):
        train = list(lab.schedule(False))
        tests = list(lab.schedule(True))
        self.assertEqual(len(train),4)
        self.assertEqual(len(tests),24)
        self.assertEqual([i for _,_,batch in train for i,_,_ in batch],list(range(16)))
        self.assertEqual([t for _,_,batch in train for _,_,t in batch],[8,9,9,8]*4)
        self.assertEqual([i for _,_,batch in tests for i,_,_ in batch],list(range(24)))
        self.assertEqual([t for _,_,batch in tests for _,_,t in batch],[8,9,12,13,14,15]*4)
        self.assertEqual(desk.TASKS[14:],("Print the contents of this folder.",
                                          "Print the location of this folder."))
        self.assertEqual(len(set(desk.name(i) for i in range(16))),16)

    def test_equal_opportunities(self):
        for arm in lab.TRAIN:
            steps = [lab.phase_at(False,arm,i) for i in range(17)]
            self.assertEqual([r for r,_ in steps],["observe"]*6+["own"]*10+["feedback"])
            self.assertEqual([i for i,(_,v) in enumerate(steps) if v],
                             [0,6]+([16] if arm=="reset" else []))
        for arm in lab.TEST:
            self.assertEqual([lab.phase_at(True,arm,i) for i in range(17)],
                             [("preview",True)]+[("own",False)]*16)
        with self.assertRaises(ValueError):
            lab.phase_at(False,"view",17)

    def test_feedback_requires_real_copy_and_correct_screen(self):
        for arm in lab.TRAIN:
            for last in ([],["l"],["ret"]):
                rows = lesson(arm,last)
                report = audit.feedback(rows)
                self.assertEqual(report["actual"],arm=="view")
                self.assertEqual(report["copy"],last)
                self.assertEqual(report["proposal"],["s"])
                for key in ("executed","sent","external","image","after"):
                    bad = lesson(arm,last)
                    bad[-1][key] = ["z"]
                    with self.assertRaises(ValueError):
                        audit.feedback(bad)

    def test_blocked_proposal_has_no_motor_or_teacher_action(self):
        net = dict(keys=["s"],neurons=1012375,synapses=52044805,local={},bins=[{}]*32,
                   visual_trace=[0]*32,start=320001,end=640000)
        model,device,take = Mock(return_value=net),Mock(),Mock(return_value=20)
        path = lab.Path("/temporary")
        with patch("intrinsic.local_study.filter_frame"),patch.object(lab.journal,"save_frame"), \
                patch.object(lab.time,"sleep"):
            row = lab.capture_turn(device,take,path,path,model,["l"],"feedback",-1,16,32)
        model.assert_called_once_with(path/"sensor.ppm",["l"])
        device.tap.assert_not_called()
        self.assertEqual((row["executed"],row["sent"],row["external"]),(["l"],[],[]))
