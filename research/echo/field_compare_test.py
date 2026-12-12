from unittest import TestCase

from . import mixed
from .field_compare import check_trace, outcome, physical_match, summarize
from .field_score import CONDITIONS, label
from .mixed_score import scores


class CompareTests(TestCase):
    def test_only_one_empty_control_and_twelve_nested_choices(self):
        self.assertEqual(len(set(CONDITIONS)),13)
        self.assertEqual([w for n,w in CONDITIONS if n==0],[0])
        with self.assertRaises(ValueError):
            label(0,91)
        with self.assertRaises(ValueError):
            summarize({})

    def test_match_neural_data_not_only_answers(self):
        records = [dict(sent="a",net={"drive":[1.,0.]})]
        self.assertTrue(physical_match(records,records))
        self.assertFalse(physical_match(records,[dict(sent="a",net={"drive":[2.,0.]})]))
        self.assertFalse(physical_match(records,[]))

    def test_silence_independent_of_missing_single_or_mixed(self):
        good = scores({k:mixed.expected(k) for k in mixed.DISPLAYS})
        width = scores({k:"a" if len(k)==1 else "d" for k in mixed.DISPLAYS})
        empty = scores(dict.fromkeys(mixed.DISPLAYS))
        report = outcome([good,width,empty],[width,width,width])
        self.assertEqual((report["minimum"],report["maximum"],report["mean"]),(0,28,16))
        self.assertEqual(report["delta"],-4)
        self.assertEqual([report[k] for k in ("better","equal","worse")],[1,1,1])
        self.assertEqual(report["hits"]["mixed"],24)
        self.assertFalse(report["complete"])
        with self.assertRaises(ValueError):
            outcome([good],[good,good])

    def test_no_crossed_calibrations_or_extra_inputs(self):
        net = dict(start=1,end=50000,neurons=1412,synapses=770,edges=[0,0],
                   drive=[.5,0.],choice=0,consequence=[1],views=[[],[1,2],[]],
                   formed=0,removed=0,increase=0,decrease=0,movement=0.)
        rows = [dict(sent="d",net=net)]
        check_trace(rows,1,"blind","da",256,{"d":[1]})
        for table,effects in [("da",{"d":[2]}),("ad",{"a":[1]})]:
            with self.assertRaises(ValueError):
                check_trace(rows,1,"blind",table,256,effects)
        net["views"][2].append(6)
        with self.assertRaises(ValueError):
            check_trace(rows,1,"blind","da",256,{"d":[1]})
