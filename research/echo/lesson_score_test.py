import unittest

from .lesson_score import CUES, TARGET, changes, curve, failed, matched, summarize


def observation(**replace):
    return summarize(CUES*2,[replace.get(c,TARGET[c]) for c in CUES*2])


class EvidenceTests(unittest.TestCase):
    def test_silence_never_counts_as_induced_mistake(self):
        missing = observation(x=None)
        self.assertEqual(missing["silent"],2)
        self.assertFalse(failed(missing,"x"))
        self.assertFalse(failed(observation(),"xx"))
        self.assertTrue(failed(observation(xx="a"),"xx"))
        with self.assertRaises(ValueError):
            summarize(CUES,["a"]*6)
        with self.assertRaises(ValueError):
            summarize(CUES*2,["a"]*11+["b"])

    def test_first_success_is_not_retention(self):
        good,bad = observation(),observation(x="d")
        track = curve(bad,[bad,good,bad,good,bad])
        self.assertEqual(track["known"],dict(first=2,lost_after=[3,5]))
        self.assertEqual(track["per_cue"]["xx"]["first"],0)
        self.assertIsNone(curve(bad,[bad])["known"]["first"])
        evidence = changes(good,bad,good,bad)
        self.assertTrue(evidence["cues"]["x"]["corrected"])
        self.assertFalse(evidence["cues"]["x"]["sustained"])
        self.assertIsNone(evidence["cues"]["xx"]["corrected"])
        self.assertFalse(evidence["retained"]["known"])
        self.assertTrue(evidence["retained"]["transfer"])

    def test_recovery_requires_an_intervening_error(self):
        good,poor = observation(),observation(a="d")
        result = changes(good,good,poor,good)["cues"]
        self.assertTrue(result["a"]["own_revision"])
        self.assertIsNone(result["d"]["own_revision"])
        self.assertIsNone(changes(good,poor,poor,good)["cues"]["a"]["own_revision"])

    def test_matching_includes_all_four_early_probes(self):
        sample = dict(seed=1,binary="silent",layout="normal",baseline=observation(),
                      calibration="abc",mislead=4,exposure=dict(states=[observation()]*4))
        long = dict(sample,mislead=12,exposure=dict(states=[observation()]*12))
        self.assertTrue(matched(sample,long))
        for changed in [dict(long,calibration="changed"),dict(long,seed=5)]:
            with self.assertRaises(ValueError):
                matched(sample,changed)
        long["exposure"]["states"][2] = observation(x="d")
        with self.assertRaises(ValueError):
            matched(sample,long)
