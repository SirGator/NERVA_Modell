import unittest
from unittest.mock import patch

from . import variety_rates as app


class VarietyRates(unittest.TestCase):
    def test_exact_partition_and_first_choice_cutoff(self):
        # Fabricate only motor ticks. A slow middle window gives W a spike on
        # the first free turn, independent of all other profile bits.
        port = app.k.PORTS.index("w")
        def ticks(active):
            bins = [dict(motor=[0]*29, current=[0]*29, relay=[0]*29, motor_arrivals=[0]*29)
                    for _ in range(32)]
            bins[0]["motor"][port] = int(active)
            return bins
        paths = [[ticks(False),ticks(False),ticks(h[1] == 0)] for h in app.rates.PROFILES]
        case = app.lab.Case("varied",0,38,"w",1,1)
        batch = [dict(arm=case.arm,trial=0,task=case.task,executed=[],sent=keys,
                      net=dict(keys=keys,bins=bins,dendritic=dict(current=[0]*29)))
                 for keys,bins in zip(([],[],["w"]),paths[0],strict=True)]
        batch.extend([dict(executed=["w"])]*3)
        with patch.object(app.rates,"replay",return_value=paths) as replay:
            result = app.counterfactual(None,None,case,batch)
            replay.assert_called_once_with(None,None,batch[:3])
        self.assertEqual((result["observed"],result["flipped"]),("w",None))
        self.assertEqual(result["slow"]["winners"][port]+result["fast"]["quiet"],2**87)
        self.assertEqual(app.summarize([result]),dict(trials=1,sufficient=1,switches=1,fast_quiet=1,with_ties=0))
        batch[2]["executed"] = ["w"]
        with self.assertRaisesRegex(ValueError,"feedback"):
            app.counterfactual(None,None,case,batch)

    def test_silence_from_a_tie_is_distinct_from_no_spikes(self):
        record = dict(observed=None,flipped="x",sufficient=True,
                      fast=dict(quiet=0,ties=2**86),slow=dict(ties=0))
        self.assertEqual(app.summarize([record])["fast_quiet"],0)
        self.assertEqual(app.summarize([record])["with_ties"],1)
