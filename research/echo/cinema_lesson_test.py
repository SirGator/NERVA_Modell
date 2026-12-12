"""E8 timing, actor attribution, blind scores and counterbalanced layouts."""
from unittest import TestCase

from . import cinema_lesson as video


def demo():
    return dict(i=0, t=10, seen=20, decided=30, captured=40, completed=50, sampled=60,
                arm="wrong", stage="mislead", phase="lesson", misleading=True,
                cue="x", example="d", feedback=None, expected="a", sent="a", system={"cpu": 7.5},
                net=dict(drive=[0.6,0.2],choice=0,views=[[],[1,2],[5]],consequence=[7,8],
                         spikes=[],movement=0,formed=0,synapses=2,end=50000))


def event(t,origin,key):
    return dict(t=t,origin=origin,type="keys",values=[key] if key else [])


def clock(i,t,repeats=0):
    return dict(frame=i,start=0,fps=10,repeated=repeats,captured=t)


class LessonCinemaTests(TestCase):
    actions = [event(12,"demonstration","d"),event(14,"demonstration",None),
               event(33,"neuronal","a"),event(36,"neuronal",None)]

    def test_release_clocks_and_whole_frame_repeat(self):
        frames = video.timeline([clock(0,15),clock(1,20),clock(3,30,1),clock(4,50),clock(5,60)],
                                [demo()],self.actions)
        self.assertEqual(frames[1],frames[2])
        self.assertEqual([(m.seen,m.decided,m.sample,m.resource) for m in frames],
                         [(-1,-1,-1,-1),(0,-1,-1,-1),(0,-1,-1,-1),(0,0,-1,-1),(0,0,0,-1),(0,0,0,0)])

    def test_unavailable_fields_cannot_change_display(self):
        def pixels(row, mark):
            layout = video.Layout(0,dict(seed=1,layout="normal"),[row],self.actions,"ad")
            return layout.draw(layout.panel(mark.sample),mark).tobytes()
        before, seen, chosen, done, sampled = video.timeline(
            [clock(i,t) for i,t in enumerate((15,20,30,50,60))],[demo()],self.actions)
        original = demo()
        changed = demo()
        changed.update(cue="xx",example="a",sent="d",system={"cpu": 99.})
        changed["net"]["drive"] = [0.2,0.6]
        self.assertEqual(pixels(original,before),pixels(changed,before))
        self.assertNotEqual(pixels(original,seen),pixels(changed,seen))
        changed.update(cue="x",example="d")
        self.assertEqual(pixels(original,seen),pixels(changed,seen))
        self.assertNotEqual(pixels(original,chosen),pixels(changed,chosen))
        changed["sent"] = "a"
        self.assertEqual(pixels(original,chosen),pixels(changed,chosen))
        self.assertNotEqual(pixels(original,done),pixels(changed,done))
        changed["net"] = original["net"]
        self.assertEqual(pixels(original,done),pixels(changed,done))
        self.assertNotEqual(pixels(original,sampled),pixels(changed,sampled))

    def test_no_early_or_mislabelled_motor_action(self):
        video.verify_actions(self.actions,[demo()])
        for t,origin in ((26,"neuronal"),(33,"spontaneous")):
            with self.assertRaises(ValueError):
                video.verify_actions(self.actions[:2] + [event(t,origin,"a")],[demo()])

    def test_unknown_dose_and_incomplete_camera(self):
        with self.assertRaises(ValueError):
            video.validate([], "normal", 8)
        with self.assertRaises(ValueError):
            video.timeline([clock(0,55)],[demo()],self.actions)

    def test_small_positive_potential_and_no_new_noise(self):
        self.assertEqual(video.potential(0), "0.000")
        self.assertEqual(video.potential(0.001), "0.001")
        self.assertEqual(video.potential(3.924396188269928e-27), "3.92e-27")
        self.assertEqual(video.potential(0.0001884683151729405), "1.88e-04")
        free = dict(phase="free",noise=dict(arrivals=[]))
        self.assertEqual(video.drive_note(free), "No new noise pulses")
        self.assertEqual(video.feedback_line(free | dict(feedback=None))[1], "Equal noise rates on both motors")
        free["noise"]["arrivals"].append([123,0])
        self.assertEqual(video.drive_note(free), "1 noise pulse")

    def test_both_doses_and_layouts(self):
        for dose,layout,table in ((4,"normal","ad"),(12,"reverse","da")):
            rows = []
            for arm,stage,phase,n,_,_ in video.units(dose):
                for i in range(n):
                    cue = video.CUES[i%6] if phase == "blind" else None
                    rows.append(dict(arm=arm,stage=stage,phase=phase,cue=cue,example=None,feedback=None,
                                     expected=video.TARGET.get(cue),sent=table[0],net=dict(
                                         drive=[1.,0.],choice=0,neurons=1156,views=[[],[],[]],
                                         formed=0,removed=0,increase=0,decrease=0,movement=0)))
            self.assertEqual(len(rows),532+dose)
            self.assertEqual(video.validate(rows,layout,dose),table)
            first = next(r for r in rows if r["phase"] == "blind" and r["expected"]==r["sent"])
            first["sent"] = None
            self.assertEqual(sum(pair[0] for pair in video.blind_results(rows)["base"]["before"].values()),5)
