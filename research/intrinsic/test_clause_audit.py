from collections import Counter
from itertools import product
import unittest
from unittest.mock import patch

from . import clause_audit as audit
from .clause_desk import TASKS


class ClauseAudit(unittest.TestCase):
    def group(self,sequence):
        return [dict(arm="current-matched",cue="w",trial=i,task=i+34,once=v=="C",silent=v=="S")
                for i,v in enumerate(sequence)]

    def test_exact_quartets(self):
        for i in audit.NEW:
            self.assertEqual(sorted(TASKS[i]),sorted(TASKS[34]))
        for side,expected in ((0,"first_verb"),(1,"last_verb")):
            choices = ["C" if TASKS[i].split(". ")[side].rstrip(".").endswith("copy") else "S"
                       for i in audit.NEW]
            result = audit.quartet(self.group(choices)[::-1])
            self.assertEqual((result["pattern"],result["hits"]),(expected,2))
        for group,label in (("CSCS","correct"),("SCSC","reverse"),("CCCC","always_copy"),
                            ("SSSS","always_silent"),("CS?S","other")):
            self.assertEqual(audit.quartet(self.group(group))["pattern"],label)
        counts = Counter(audit.quartet(self.group(outcome))["pattern"]
                         for outcome in product("CS?",repeat=4))
        self.assertEqual(counts["other"],75)
        self.assertTrue(all(counts[p]==1 for p in audit.PATTERNS.values()))
        self.assertEqual(audit.quartet(self.group("CS?S"))["correct"],[True,True,False,True])

    def test_quartet_requires_one_shared_treatment_and_cue(self):
        for field,value in (("arm","lag-matched"),("cue","x"),("trial",1),("task",35),("silent",True)):
            group = self.group("CSCS")
            group[0][field] = value
            with self.assertRaises(ValueError):
                audit.quartet(group)

    def test_differences_by_sensor_history(self):
        blank = bytearray(1280*800*3)
        text = blank.copy()
        text[80*1280*3+12] = 3
        text[(135*1280-1)*3] = 4
        altered = text.copy()
        altered[3*(135*1280+17):3*(135*1280+18)] = bytes((7,7,7))
        altered[3*(79*1280+22)] = 9
        frames = dict(blank=blank,text=text,altered=altered)
        def batch(i,screen,keys):
            return None,[dict(trial=i,cue=["w"],slot=0,external=[],sensor="blank",sent=keys),
                         dict(trial=i,cue=["w"],slot=1,external=[],sensor=screen,sent=[])]
        with patch.object(audit.k,"pixels",side_effect=lambda folder,key:frames[key]):
            observed = audit.surface(None,[batch(0,"blank",[]),batch(1,"text",[]),
                                          batch(2,"altered",[]),batch(3,"altered",["w"])])
        self.assertEqual(observed,dict(groups=3,windows=1,variants=[
            dict(cue="w",slot=1,reference=0,baseline_count=2,trials=[2],pixels=2,x=[17,22],y=[79,135])]))

    def test_forecast_does_not_compare_future_screens(self):
        old = [dict(sensor=i) for i in range(6)]
        seq = [dict(sensor=i if i<3 else i+10,role="observe" if i<2 else "own",
                    sent=["w"] if i==2 else [],net=dict(keys=["w"] if i in (1,2) else []))
               for i in range(6)]
        right = [None,"w","w"]
        result = audit.forecast(right,old,seq)
        self.assertTrue(result["screens"] and result["free"] and result["blocked"])
        seq[2]["sensor"] = -1
        self.assertFalse(audit.forecast(right,old,seq)["screens"])
        self.assertFalse(audit.forecast([None,"w",None],old,seq)["free"])
        self.assertFalse(audit.forecast([None,None,"w"],old,seq)["blocked"])
        seq[1]["sent"] = ["w"]
        with self.assertRaisesRegex(ValueError,"forecast horizon"):
            audit.forecast(right,old,seq)
