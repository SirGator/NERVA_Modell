"""Measured input order, empty activation and distinct motor responses."""
from unittest import TestCase

from .context_bound import ordered_inputs, sampled, EXTRA
from .context_direction_audit import predict, verify_pairs
from .context_order import fragments
from .context_scale import schedule
from .run import KEYS


class OrderTests(TestCase):
    def test_strong_input_completes_the_pair(self):
        cells = [(1,0,2),(0,1,3),(2,0,1)]
        self.assertEqual(predict(cells,0,1,True), [EXTRA])
        self.assertEqual(predict(cells,1,0,True), [EXTRA+1])
        self.assertEqual(predict(cells,0,1,False), [EXTRA, EXTRA+1, EXTRA+2])
        with self.assertRaises(ValueError):
            predict(cells,0,0,True)

    def test_order_preserves_unordered_calibration(self):
        for seed in [91,92,93]:
            groups = list(ordered_inputs(256,seed))
            self.assertTrue(all(len(set(p)) == 3 for p in groups))
            self.assertEqual(list(map(set,groups)), list(sampled(256,seed)))
            self.assertEqual(groups, list(ordered_inputs(1024,seed))[:256])

    def test_training_epoch_only(self):
        rows = [dict(phase=p,trial=t,slot=s) for p,t,s,*_ in schedule(7621)]
        self.assertEqual(len(fragments(rows)),8)
        with self.assertRaises(ValueError):
            fragments(rows[4:])

    def test_two_empty_sets_cannot_separate_even_when_outputs_differ(self):
        a,b,c = KEYS[:3]
        triple = [dict(sent=k,port=i,i=i) for i,k in enumerate([a,b,c])]
        def reading(order, answer):
            return dict(order=order,response=answer,drive=[float(k==answer) for k in KEYS],ids=[])
        pair = dict(original=reading(a+b,c),swapped=reading(b+a,b))
        record = {"rows":[0,1],"third":c,"600":pair,"1200":pair}
        args = ([record]*8,[triple]*8,KEYS,[],True)
        values = verify_pairs(*args)
        self.assertEqual((values["same_choice"],values["disjoint"],values["distinguishable"]),(0,8,0))
        pair["original"]["ids"].append(EXTRA)
        with self.assertRaisesRegex(ValueError,"active cells"):
            verify_pairs(*args)
