"""Exercise onset tissue at the real simulation boundary, including retrieval copies."""

from unittest import TestCase, skipUnless

from sensory_organization.temporal import inspect, simulate

from .clock_replay import split
from .model import executable
from .onset_replay import Tissue
from .pacing import CLOCK, request, variant
from .retention import verify_limits
from .time_gate import designs


@skipUnless(executable().is_file(), "build the sensory_organization example for native tests")
class Onset(TestCase):
    def test_paired_relay_learns_without_a_demonstration_and_replays_every_relay(self):
        config = designs()["tissue"]["config"]
        config["clock"]["onset"]["paired_relay"] = True
        setup = {
            "seed": 31440,
            "timed_visual": config,
            "lessons": [
                {
                    "cue": list(range(10)),
                    "frames": [{"at": 180, "cue": list(range(10, 20))}],
                    "effect": None,
                }
            ],
            "probes": [{"cue": []}],
        }
        result = simulate(executable(), setup)["response"]
        inspect(setup, result)
        region = Tissue(31440, config)
        trial = result["training"][0]
        _, inside = split(trial, config["clock"], region, practice=True)
        self.assertEqual(inside, {1: 1 << 674})
        self.assertEqual(trial["changes"][:3], [0, 0, 0])
        self.assertTrue(all(x > 0 for x in trial["changes"][3:]))
        region.verify(result)
        event = next(e for e in trial["events"] if int(e[1], 16) >> 1321)
        event[1] = format(int(event[1], 16) ^ (1 << 1321), "x")
        with self.assertRaisesRegex(ValueError, "unexpected activity"):
            split(trial, config["clock"], Tissue(31440, config), practice=True)

    def test_inhibitory_senders_cannot_strengthen_even_with_ordered_pairings(self):
        setup = {"seed": 31440, "timed_visual": designs()["tissue"]["config"]}
        setup["lessons"] = [
            {
                "cue": list(range(10)),
                "frames": [{"at": 180, "cue": list(range(10, 20))}],
                "effect": None,
            }
        ]
        setup["probes"] = [{"cue": []}]
        result = simulate(executable(), setup)["response"]
        inspect(setup, result)
        region = Tissue(31440, setup["timed_visual"])
        trial = result["training"][0]
        split(trial, setup["timed_visual"]["clock"], region, practice=True)
        self.assertGreater(trial["changes"][3], 0)
        self.assertEqual(trial["changes"][4], 0)
        region.verify(result)

    def test_only_the_enabled_banks_can_learn_and_the_copy_is_immutable(self):
        for incoming in (True, False):
            with self.subTest(incoming=incoming):
                onset = {
                    "parts": 16,
                    "bridges": 3,
                    "shape": "layers",
                    "drive": 0.9,
                    "threshold": 0.95,
                    "recurrent": 0.04,
                    "integration": 400.0,
                    "learn_inner": not incoming,
                    "learn_input": incoming,
                }
                clock = CLOCK | {"onset": onset, "threshold": 95.0}
                j = request(30960, 0, variant(clock, ("nominal",)))
                j["probes"] = [j["probes"][0], j["probes"][-1]]
                j["lessons"] = j["lessons"][:6]
                j["retrieval"] = {"code": 0.05}
                z = simulate(executable(), j)["response"]
                verify_limits(j, z)
                self.assertEqual(inspect(j, z)[-1], 0)
                plastic, frozen = (3, 4) if incoming else (4, 3)
                for t in z["training"]:
                    self.assertGreater(t["changes"][plastic], 0)
                    self.assertEqual(t["changes"][frozen], 0)
                z["retrieval"]["weights"][frozen][0] = 0.6
                with self.assertRaises(ValueError):
                    verify_limits(j, z)
                z["weights"][frozen][0] = 0.6
                with self.assertRaises(ValueError):
                    inspect(j, z)
