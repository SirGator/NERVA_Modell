import json
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

from . import dendrite, learning_lag, passive_motor, passive_network


class PassiveMotor(unittest.TestCase):
    def test_explicit_history_boundaries(self):
        for mode,expected in (("original",[1,2,3]),("lag",[0,1,2]),("repeat",[1,1,2]),
                              ("current95",[2,3]),("lag95",[1,2])):
            stream = [passive_motor.sample(mode,i,i,i+1) for i in range(3)]
            self.assertEqual([x for x,update in stream if update],expected)
        with self.assertRaisesRegex(ValueError,"unknown history"):
            passive_motor.sample("other",0,1,2)

    def test_online_contacts_agree_with_fixed_reference(self):
        rng = np.random.default_rng(165)
        frames = rng.integers(0,256,(17,4096),dtype=np.int64)
        z = rng.integers(0,1025,(16,29),dtype=np.int64)
        frozen = learning_lag.histories(frames[0],frames[1:],z)
        for mode in passive_motor.MODES:
            d = dendrite.Dendrites()
            for i,excitation in enumerate(z):
                x,update = passive_motor.sample(mode,i,frames[i],frames[i+1])
                old = d.n
                result = d.advance(x,excitation,update)
                self.assertEqual((result["n"],d.n),(old,old+int(update)))
            r = frozen[mode]
            self.assertEqual(r.current(frames[-1]),d.advance(frames[-1],z[-1],False)["current"])

    def test_checked_upstream_fields(self):
        def net(**changes):
            tick = dict(us=0,core=[4],current=[3],relay=[8],motor=[0],motor_arrivals=[1],copy=[False])
            return dict(keys=[],motor=[0],bins=[dict(tick,**changes)],
                        local=dict(fired=[]),dendritic=dict(excitation=[5],current=[1]))
        strip = passive_network.upstream
        self.assertEqual(strip(net()),strip(net(us=1,motor=[1],current=[1],relay=[2])))
        for field in ("copy","core","motor_arrivals"):
            self.assertNotEqual(strip(net()),strip(net(**{field:[2]})))
        self.assertNotEqual(strip(net()),strip(dict(net(),dendritic=dict(excitation=[2]))))

    def test_checkpoint_compares_cells_and_previous_image(self):
        with TemporaryDirectory() as tmp, patch.object(passive_network,"N",2):
            path = Path(tmp)/"checkpoint"
            def fields(image=1,motor=0,raw=bytes(88)):
                head = json.dumps(dict(n=2,seed=71,prev_gray=[image],motor=[motor],
                                       dendrite={},tail=[])).encode()
                path.write_bytes(struct.pack("<8sI",b"NV156P01",len(head))+head+raw+bytes(8))
                return passive_network.unchanged(path)
            self.assertEqual(fields(),fields(motor=1000))
            self.assertNotEqual(fields(),fields(image=2))
            self.assertNotEqual(fields(),fields(raw=bytes(87)+b"x"))
            with self.assertRaisesRegex(ValueError,"H156 state layout"):
                fields(raw=bytes(87))
