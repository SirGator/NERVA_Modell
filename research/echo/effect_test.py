"""Small causal, timing and negative controls for the offline E7b runner."""
from copy import deepcopy
from io import StringIO
import json
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from .effect import (ARMS, CONTROLS, COPY, DIRECT_DECAY, HIDDEN, OBSERVE, PORTS,
                     PRIMARY, Reference, SAMPLE, START, WINDOW, f32, gate, matching, run, update)


def silence(start=START):
    motor = dict(start=start, end=start+WINDOW-1, drive=[0.]*PORTS, choice=None,
                 active=[4], spikes=[[start,4]])
    row = dict(i=160, copy=None, port=None, net=motor, before="a", after="b")
    forecast = dict(at=start+WINDOW+SAMPLE, observed=start+OBSERVE, copy=None, direct=0, context=0,
                    spikes=[[start+OBSERVE,4]], formed=0, changes=[], drive=[0.]*COPY,
                    neurons=HIDDEN+COPY, synapses=COPY)
    return row, dict(motor=deepcopy(motor), forecast=forecast)


def scores():
    def block(n):
        return dict(complete=True, scored=4, hits=n)
    return {name:dict(scores=dict(var=dict(blocks=[block(3 if name==PRIMARY else 2) for _ in range(2)])))
            for name in ARMS}


class EffectTests(TestCase):
    def test_strict_gate_in_both_blocks_against_every_control(self):
        conditions = scores()
        self.assertTrue(gate(conditions)["passed"])
        for arm in CONTROLS:
            altered = deepcopy(conditions)
            altered[arm]["scores"]["var"]["blocks"][1]["hits"] = 3
            self.assertFalse(gate(altered)["passed"])
        conditions[PRIMARY]["scores"]["var"]["blocks"][0]["hits"] = 2
        conditions[PRIMARY]["scores"]["var"]["blocks"][1]["hits"] = 4
        self.assertFalse(gate(conditions)["passed"])
        conditions = scores()
        conditions["short"]["scores"]["var"]["blocks"][0]["complete"] = False
        self.assertFalse(gate(conditions)["passed"])
        del conditions["n0"]
        with self.assertRaisesRegex(ValueError,"incomplete"):
            gate(conditions)

    def test_causal_reply_and_no_unrecorded_drive(self):
        row, value = silence()
        self.assertEqual(value["forecast"]["observed"]+WINDOW-value["forecast"]["at"],490)
        Reference(0).check(row,value)
        for key in ("at","observed","copy","formed","direct","context","neurons","synapses","changes"):
            with self.subTest(key=key):
                bad = deepcopy(value)
                bad["forecast"][key] = [1] if key=="changes" else (value["forecast"][key] or 0)+1
                with self.assertRaises(ValueError):
                    Reference(0).check(row,bad)
        value["forecast"]["drive"][1111] = .0000001
        with self.assertRaisesRegex(ValueError, "potential"):
            Reference(0).check(row,value)

    def test_sequence_and_input_image_must_match(self):
        row, value = silence()
        for key, altered in (("active",[3]), ("choice",26), ("spikes",[]), ("end",START+WINDOW)):
            with self.subTest(key=key):
                data = deepcopy(value)
                data["motor"][key] = altered
                with self.assertRaisesRegex(ValueError, "motor"):
                    Reference(0).check(row,data)
        value["forecast"]["spikes"][0][0] -= 490
        with self.assertRaisesRegex(ValueError,"spike"):
            Reference(0).check(row,value)

    def test_familiar_image_restarts_at_current_joint_clock(self):
        row, _ = silence()
        _, later = silence(START+96*WINDOW)
        ref = Reference(0).frozen()
        ref.start += 96*WINDOW
        ref.check(row,later)
        self.assertEqual(ref.start,START+97*WINDOW)
        with self.assertRaisesRegex(ValueError, "motor"):
            ref.check(row,later)

    def test_direction_timing_and_nested_cells(self):
        ref = Reference(1)
        ref.prior = 5
        self.assertEqual(ref.sources(10),[COPY+10,HIDDEN])
        ref.prior = 10
        self.assertEqual(ref.sources(5),[COPY+5])
        short = Reference(16384,False)
        short.prior = 5
        self.assertEqual(short.sources(10),[COPY+10])
        self.assertEqual(short.sources(None),[])

    def test_confirmation_updates_after_transmission_and_freezing(self):
        ref = Reference(1)
        ref.previous = [COPY+10,HIDDEN]
        self.assertEqual(ref.confirm([3]),2)
        self.assertEqual((ref.direct,ref.context),(1,1))
        first,changes = ref.transmit(ref.previous)
        self.assertEqual((sum(first),changes),(0,[]))
        self.assertEqual(ref.confirm([3]),0)
        second,changes = ref.transmit(ref.previous)
        weight = update(0.,True)
        self.assertEqual((sum(second),changes),(0,[weight,weight]))
        ref.confirm([3])
        before = deepcopy(ref.edges)
        drive,changes = ref.frozen().transmit(ref.previous)
        cut,disabled = ref.frozen(True).transmit(ref.previous)
        self.assertEqual(drive[3], f32(f32(weight*DIRECT_DECAY)+weight))
        self.assertEqual(cut[3], f32(weight*DIRECT_DECAY))
        self.assertEqual((ref.edges,changes,disabled),(before,[],[]))

    def test_restart_requires_every_neural_value(self):
        _,record = silence()
        original = [dict(record,row=160,sent_ns=100)]
        repeated = deepcopy(original)
        repeated[0]["sent_ns"] = 200
        matching(original,repeated)
        repeated[0]["forecast"]["drive"][9] = 1.
        with self.assertRaisesRegex(ValueError,"restart"):
            matching(original,repeated)

    def test_only_one_rgb_pair_sent_per_reply(self):
        row, example = silence()
        order = []

        class Input(StringIO):
            def flush(self):
                order.append(json.loads(self.getvalue().splitlines()[-1]))

        class Output(StringIO):
            def readline(self):
                order.append("read")
                return super().readline()

        _,later = silence(START+WINDOW)
        data = "\n".join(map(json.dumps,(example,later)))+"\n"
        with patch("echo.effect.subprocess.Popen") as popen:
            proc = popen.return_value.__enter__.return_value
            proc.stdin = Input()
            proc.stdout = Output(data)
            proc.wait.return_value = 0
            images = {"a":Path("0.ppm"),"b":Path("1.ppm")}
            run(Path("dummy"),Path("initial"),[row,dict(row,i=161)],images,Reference(0).frozen())
        packet = dict(before="0.ppm",after="1.ppm")
        self.assertEqual(order,[packet,"read",packet,"read","read"])
