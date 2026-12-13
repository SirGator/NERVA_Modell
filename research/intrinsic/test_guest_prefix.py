"""Decoder controls for the distinction between no activity and a tied rank."""
import unittest

from .guest_prefix import PORTS, TICKS, pause


def sample(ports):
    hits = [int(k in ports) for k in PORTS]
    bins = [dict(copy=[False]*len(PORTS), relay=[0]*len(PORTS), motor_arrivals=[1]*len(PORTS),
                 motor=hits.copy() if t==4 else [0]*len(PORTS), increase=0, decrease=0, movement=0)
            for t in range(TICKS)]
    return dict(i=1, arm="exact", task=8, slot=1, role="own", sent=[], executed=[],
                net=dict(keys=[], prediction=dict(relay=[]), motor=hits, bins=bins))


class TestGuestPrefix(unittest.TestCase):
    def test_silent_without_spikes(self):
        row = pause(sample([]))
        self.assertEqual((row["reason"],row["active"],row["leaders"]),("silent",0,{}))

    def test_tied_motor_spikes(self):
        row = pause(sample(["e","q"]))
        self.assertEqual((row["reason"],row["impulses"],row["active"]),("tie",2,2))
        self.assertEqual(row["leaders"],{"e":[1,4,32],"q":[1,4,32]})

    def test_last_criterion_breaks_tie(self):
        row = sample(["e","q"])
        row["net"]["bins"][0]["motor_arrivals"][PORTS.index("e")] += 1
        with self.assertRaises(ValueError):
            pause(row)

    def test_preview_excluded(self):
        row = sample([])
        row["role"] = "preview"
        with self.assertRaises(ValueError):
            pause(row)


if __name__=="__main__":
    unittest.main()
