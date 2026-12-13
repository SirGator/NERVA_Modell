import unittest

import numpy as np

from . import feedback_contacts as f


class ContactAuditTest(unittest.TestCase):
    def test_only_final_recorded_view_is_exchanged(self):
        trial = [dict(image=f"x{i}", after=f"y{i}") for i in range(17)]
        self.assertEqual(f.substitute("view", trial), "x6")
        self.assertEqual(f.substitute("reset", trial), "y15")
        with self.assertRaises(ValueError):
            f.substitute("reset", trial[:-1])

    def test_read_before_update_and_same_key_history(self):
        blank = np.zeros((5, 5), np.int16)
        glyph = blank.copy()
        glyph[2, 2] = 100
        fields = f.patterns(blank, glyph)
        shown, reset = f.Pathway(), f.Pathway()
        for path in (shown, reset):
            path.sample(blank, [])
        shown.sample(glyph, ["a"])
        reset.sample(blank, ["a"])
        self.assertEqual(shown.model.copies, reset.model.copies)
        self.assertEqual(shown.events[1]["used"], 0)
        self.assertFalse(shown.used.any())
        self.assertEqual(shown.events[1]["formed"], len(fields))
        self.assertNotEqual(shown.events[1]["weights"], reset.events[1]["weights"])
        shown.sample(blank, [])
        for _ in range(2):
            shown.sample(glyph, [])
            shown.sample(blank, [])
        entry = shown.snapshot({"a":fields})
        self.assertEqual(entry["hits"], 1)
        self.assertEqual(entry["used"], len(fields))
        self.assertEqual(entry["hits_with_repeats"], 2*len(fields))

    def test_proposal_blocked_in_feedback(self):
        row = dict(arm="view", episode=1, slot=16, task=9, role="feedback",
                   executed=["a"], sent=[], external=[], net=dict(keys=["z"]))
        f.validate(row, "view", 1, 16, ["a"])
        with self.assertRaises(ValueError):
            f.validate(row, "view", 1, 16, [])
        row["sent"] = ["z"]
        with self.assertRaises(ValueError):
            f.validate(row, "view", 1, 16, ["a"])

    def test_first_difference_counts_arm_relative_positions(self):
        a = [dict(key=None) for _ in range(34)]
        b = a.copy()
        b[19] = dict(key=["p"])
        b[31] = dict(key=["z"])
        result = f.first_equalities(a, b, ("key",))["key"]
        self.assertEqual(result["different"], 2)
        self.assertEqual(result["first"], dict(index=19, episode=1, slot=2, left=None, right=["p"]))
        self.assertIsNone(f.first_equalities(a, a, ("key",))["key"]["first"])

    def test_exclude_clock_only(self):
        a = dict(keys=["s"], bins=[dict(us=1, spikes=42)])
        b = dict(keys=["s"], bins=[dict(us=2, spikes=42)])
        self.assertEqual(f.neural_identity(a), f.neural_identity(b))
        b["bins"][0]["spikes"] = 41
        self.assertNotEqual(f.neural_identity(a), f.neural_identity(b))

    def test_timing_of_relay(self):
        zeros = [0]*len(f.k.PORTS)
        ticks = [dict(relay=zeros.copy(), copy=[False]*len(zeros)) for i in range(32)]
        for tick in ticks[1:9]:
            tick["relay"][0] = 1
        ticks[0]["copy"][0] = True
        obs = dict(fired=[0])
        net = dict(local=dict(obs, coupled=True), bins=ticks)
        f.verify_response(net, obs, ["a"])
        ticks[9]["relay"][0] = 1
        with self.assertRaises(ValueError):
            f.verify_response(net, obs, ["a"])


if __name__ == "__main__":
    unittest.main()
