import unittest
from . import regional_choice as study


def net():
    return dict(prediction=dict(fired=[0,1]),source=dict(prediction=dict(fired=[1]),quiet=dict(connected=False)),
                local=dict(fired=[2]),successor=dict(fired=[3],held=False,quiet=False),quiet=dict(fired=[False,True]))


class Choices(unittest.TestCase):
    def test_selective_interruption(self):
        self.assertEqual(study.drive(net(),["e"],False),((0,1,2,3,4),False))
        self.assertEqual(study.drive(net(),["e"],True),((1,2,3,4),False))
        self.assertEqual(study.drive(net(),["a","quiet"],True),((0,1,2,3),True))

    def test_no_hidden_port(self):
        with self.assertRaises(ValueError):
            study.drive(net(),["unknown"],True)

    def test_tie_and_order(self):
        arrivals=[[0]*29 for _ in range(32)]
        spikes=[[0]*29 for _ in range(32)]
        self.assertEqual(study.decode(spikes,arrivals),({},[]))
        spikes[3][0]=spikes[3][1]=1
        self.assertEqual(study.decode(spikes,arrivals)[1],[])
        arrivals[2][1]=20
        self.assertEqual(study.decode(spikes,arrivals)[1],["d"])
        spikes[3][0]=0
        spikes[2][0]=1
        self.assertEqual(study.decode(spikes,arrivals)[1],["a"])
        spikes[4][1]=1
        self.assertEqual(study.decode(spikes,arrivals)[1],["d"])

    def test_incomplete_prefix(self):
        trial=study.Trial.__new__(study.Trial)
        trial.rows=[dict(net=net())]*17
        trial.compute=lambda commands: commands
        self.assertEqual(len(trial.replay([[]]*10)),10)
        for size in (0,18):
            with self.assertRaises(ValueError):
                trial.replay([[]]*size)

    def test_hidden_suppression_stops_the_replay(self):
        import io
        trial=study.Trial.__new__(study.Trial)
        trial.rows=[dict(sent=[])]*2
        trial.start="{}"
        trial.actual=[((),False)]*2
        trial.memo={}
        trial.arrivals=[[[0]*29 for _ in range(32)]]*2
        reply=study.journal.compact(trial.arrivals[0])+"\n"
        trial.proc=type("Engine",(),{"stdin":io.StringIO(),"stdout":io.StringIO(reply)})()
        first=trial.compute((((),True),((),False)))
        self.assertEqual(len(first),1)
        self.assertEqual(study.outcome(first,"x"),"early")

    def test_motor_source(self):
        self.assertEqual(study.motor_rule(study.SRC.read_text()),study.motor_rule(study.quiet_build.MOTOR))
