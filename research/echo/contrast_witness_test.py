"""Small independent checks on the E11 voltage accounting, with no simulator."""
from copy import deepcopy
import math
import unittest

from . import contrast_witness as witness
from .field_audit import COPY, EXTRA
from .lesson_audit import potential


def fixture():
    # The second sensor selected by the cue is still refractory on the example.
    # The motor copy and the answer effect follow the readout.
    start = 10_400_001
    spikes = [[start+dt,cell] for dt,cell in ((300,2),(300,3),(310,EXTRA),
                                               (600,4),(600,5),(610,EXTRA+1),
                                               (720,COPY),(8000,2))]
    drive = [potential({310:[1.],320:[.5]},620),potential({610:[.25],620:[.125]},620)]
    net = dict(start=start,spikes=spikes,drive=drive,active=[2,3],views=[[],[2,3],[3,4,5]],
               neurons=EXTRA+2,choice=0)
    row = dict(i=8,phase="lesson",cue="gl",example="d",port=0,sent="a",net=net)
    edges = {(2,0):1.,(EXTRA,0):.5,(4,1):.25,(EXTRA+1,1):.125}
    return row,edges


class WitnessTest(unittest.TestCase):
    def test_arrival_time_split_and_physical_order(self):
        row,edges = fixture()
        frozen = deepcopy((row,edges))
        result = witness.split(row,edges,"ad")
        self.assertEqual((row,edges),frozen)
        self.assertEqual((result["slot"],result["overlap"]),(2,1))
        self.assertEqual(result["paths"]["example_sensor"]["spikes"],2)
        effects = result["contrast"]
        self.assertAlmostEqual(effects["cue_sensor"],-math.exp(-310/300))
        self.assertAlmostEqual(effects["cue_field"],-.5*math.exp(-1))
        self.assertAlmostEqual(effects["example_sensor"],.25*math.exp(-10/300))
        self.assertEqual(effects["example_field"],.125)
        self.assertGreater(effects["example"],0)
        self.assertLess(result["margin"],0)
        reverse = witness.split(dict(row,sent="d"),edges,"da")
        self.assertEqual(reverse["margin"],-result["margin"])
        for k,v in effects.items():
            self.assertEqual(reverse["contrast"][k],-v)

    def test_connected_zero_changes_rounding(self):
        row,_ = fixture()
        edges = {(2,0):.75,(4,0):0.}
        drive = potential({310:[.75],610:[0.]},620)
        self.assertNotEqual(drive,potential({310:[.75]},620))
        row["net"]["drive"] = [drive,0.]
        data = witness.split(row,edges,"ad")
        self.assertEqual(data["paths"]["example_sensor"]["connected"]["a"],1)
        self.assertEqual(data["contrast"]["example"],0.)
        with self.assertRaises(ValueError):
            witness.split(row,{(2,0):.75},"ad")

    def test_reject_early_copy_duplicate_and_late_sensor_reuse(self):
        for lag,cell in ((300,COPY),(310,EXTRA+2),(309,EXTRA),(610,EXTRA),(600,3),(600,6)):
            row,edges = fixture()
            row["net"]["spikes"].append([row["net"]["start"]+lag,cell])
            with self.subTest(lag=lag,cell=cell),self.assertRaises(ValueError):
                witness.split(row,edges,"ad")
        row,edges = fixture()
        row["net"]["spikes"].pop(4)  # silent omission on a disconnected retinal cell
        with self.assertRaises(ValueError):
            witness.split(row,edges,"ad")

    def test_reject_undeclared_help_or_modified_readout(self):
        row,edges = fixture()
        for changes in (dict(example=None),dict(sent="d"),dict(port=1),dict(example="a")):
            with self.subTest(changes=changes),self.assertRaises(ValueError):
                witness.split(dict(row,**changes),edges,"ad")
        row["net"]["drive"][0] += 2**-23
        with self.assertRaises(ValueError):
            witness.split(row,edges,"ad")

    def test_unaided_repetitions_do_not_count_as_examples(self):
        row,edges = fixture()
        assisted = witness.split(row,edges,"ad")
        row["net"].update(views=[[],[2,3],[]],spikes=row["net"]["spikes"][:3],drive=[row["net"]["drive"][0],0.])
        unaided = witness.split(dict(row,example=None),edges,"ad")
        early = witness.split(dict(row,example=None,sent="d"),edges,"da")
        missed = [unaided]+[assisted]*5+[early]
        hit = [early]*6+[unaided]
        result = witness.summary([missed,hit])
        self.assertEqual((result["groups"],result["aided"],result["regained"],result["lost"]),(2,1,1,1))
        self.assertEqual(result["examples"]["d_example_but_a"],5)
        self.assertEqual(result["first_example"]["n"],1)
        self.assertEqual(result["last_example"]["n"],1)
        self.assertEqual(witness.summary([hit])["examples"],dict(n=0))
        with self.assertRaises(ValueError):
            witness.summary([[early]+missed[1:]])


if __name__=="__main__":
    unittest.main()
