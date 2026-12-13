import unittest

import numpy as np

from . import copy_pause as p


class CopyPauseTests(unittest.TestCase):
    def test_silence_ties_and_a_change_in_one_rank(self):
        events = np.zeros((32,29),dtype=int)
        arrivals = np.ones_like(events)
        self.assertEqual(p.leaders(p.ranks(events,arrivals)),[])
        events[2,:2] = 1
        self.assertEqual(p.leaders(p.ranks(events,arrivals)),[0,1])
        self.assertIsNone(p.m.decode(events,arrivals))
        events[2,0] = 0
        self.assertEqual(p.leaders(p.ranks(events,arrivals)),[1])

    def test_rank_agrees_with_decoder(self):
        rng = np.random.default_rng(208)
        for _ in range(100):
            events = rng.integers(0,2,(32,29))
            arrivals = rng.integers(0,10,events.shape)
            leaders = p.leaders(p.ranks(events,arrivals))
            key = p.k.PORTS[leaders[0]] if len(leaders)==1 else None
            self.assertEqual(p.m.decode(events,arrivals),key)

    def test_only_the_copied_cell_can_be_released(self):
        for size in (7,8,135):
            mask = np.ones((1,size),bool)
            observed = dict(drive=[size-128],fired=[])
            self.assertEqual(p.release(mask,list(range(size)),0,observed),
                             (size-128,[0] if size>=8 else []))
        mask = np.zeros((2,12),bool)
        self.assertEqual(p.release(mask,[],None,dict(drive=[0,0],fired=[])),(None,[]))

    def test_rejects_already_firing_or_changed_observation(self):
        with self.assertRaises(ValueError):
            p.release(np.ones((1,136),bool),list(range(136)),0,dict(drive=[8],fired=[0]))
        with self.assertRaises(ValueError):
            p.release(np.zeros((1,2),bool),[],0,dict(drive=[0],fired=[]))
