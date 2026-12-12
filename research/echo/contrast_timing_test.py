"""E11. Reject wrong test positions, hidden learning, response mismatches and invalid timing."""
from copy import deepcopy
from types import SimpleNamespace
import unittest

from . import contrast_timing as timing
from .transfer_audit import FROZEN, WINDOW


class TransferTiming(unittest.TestCase):
    def test_first_all_a_can_be_temporary(self):
        rows = [dict(fresh=20,fresh_a=10),dict(fresh=19,fresh_a=11),dict(fresh=12,fresh_a=28),
                dict(fresh=13,fresh_a=27)]+[dict(fresh=12,fresh_a=28)]*53
        self.assertEqual(timing.passage(rows),dict(first_drop=1,first_all_a=2,last_other=3))
        with self.assertRaises(ValueError):
            timing.passage(rows[:-1])
        self.assertEqual(timing.passage([rows[0]]*57),
                         dict(first_drop=None,first_all_a=None,last_other=56))

    def test_forecast_does_not_change_the_graph(self):
        state = SimpleNamespace(end=50000,edges={(1,0):3.,(2,1):3.})
        patterns = {"c":[(0,1)],"cs":[(0,2)]}
        previous = deepcopy(state)
        result = timing.predict(state,patterns,"da",[])
        self.assertEqual(state,previous)
        self.assertEqual([r["sent"] for r in result.values()],["d","a"])
        rows = []
        for j,cue in enumerate(patterns):
            first = state.end+1+j*WINDOW
            net = dict(start=first,end=first+WINDOW-1,drive=result[cue]["drive"],
                       spikes=[(first+300,j+1)],**dict.fromkeys(FROZEN,0))
            rows.append(dict(cue=cue,sent=result[cue]["sent"],net=net))
        stats = dict(replies={"c":"d","cs":"a"})
        timing.verify(rows,patterns,result,stats,state.end+1)
        for k,bad in (("start",0),("drive",[1.,0.]),("spikes",[]),("formed",1)):
            broken = deepcopy(rows)
            broken[1]["net"][k] = bad
            with self.assertRaises(ValueError):
                timing.verify(broken,patterns,result,stats,state.end+1)
        with self.assertRaises(ValueError):
            timing.verify(rows[::-1],patterns,result,stats,state.end+1)
