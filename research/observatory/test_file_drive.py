import math
from pathlib import Path
import tempfile
import unittest

from . import file_choice as choice, file_drive as fd, journal


def row(active, signals, layout="normal"):
    keys = choice.ports(layout)
    drive = [signals.get(k, 0.) for k in keys]
    port = fd.e7.select(drive)
    net = dict.fromkeys(fd.e7.FROZEN, 0)
    net.update(start=1, spikes=[[1, i] for i in active], active=active, drive=drive, choice=port, context_edges=0)
    return dict(layout=layout, condition="initial", trial=0, slot=0, copy=None, port=port,
                sent=None if port is None else keys[port], net=net, before="empty")


class FirstDriveTest(unittest.TestCase):
    def test_reverse_mapping_per_source_sign_and_unconnected_receptor(self):
        l, p = [choice.ports("reverse").index(key) for key in "lp"]
        g = {(1, l): .5, (2, l): .1, (2, p): .1, (3, p): .4}
        a = row([1, 2], {"l": .6*fd.DECAY, "p": .1*fd.DECAY}, "reverse")
        b = row([2, 3, 4], {"l": .1*fd.DECAY, "p": .5*fd.DECAY}, "reverse")
        r = fd.compare(a, b, (1, g))
        self.assertEqual(r["choices"], ["l", "p"])
        self.assertEqual(r["common"], 1)
        self.assertEqual(r["sensor_delta"], 3)
        self.assertEqual(r["without_path"], [4])
        self.assertEqual(set(r["changed_keys"]), {"l", "p"})
        for key, counts, source, weight in (("l", [2, 1], 1, -.5), ("p", [1, 2], 3, .4)):
            motor = r["motors"][key]
            self.assertEqual(motor["active_paths"], counts)
            self.assertEqual(motor["contributions"], {source: weight*fd.DECAY})
            self.assertAlmostEqual(motor["estimated_delta"], motor["delta"])

    def test_null_effect_disconnected_or_balanced(self):
        p = choice.ports("normal").index("p")
        a = row([5, 6], {"p": .2*fd.DECAY})
        b = row([7, 8], {"p": .2*fd.DECAY})
        r = fd.compare(a, b, (1, {(5, p): .2, (7, p): .2, (8, p): 0.}))
        self.assertTrue(r["same_drive"])
        self.assertEqual(r["choices"], [None, None])
        self.assertEqual(r["without_path"], [6, 8])
        self.assertEqual(len(r["motors"]["p"]["contributions"]), 2)
        self.assertEqual(r["motors"]["p"]["estimated_delta"], 0)
        self.assertEqual(r["motors"]["l"]["active_paths"], [0, 0])
        self.assertIsNone(fd.compare(a, b)["without_path"])

    def test_tied_peak_and_small_measured_difference(self):
        a = row([1], {"l": .4, "p": .4})
        b = row([2], {"l": math.nextafter(.4, 1), "p": .4})
        r = fd.compare(a, b)
        self.assertEqual(r["choices"], [None, "l"])
        self.assertEqual(r["changed_keys"], ["l"])

    def test_invalid_firing_feedback_or_weights(self):
        a = row([2], {"p": .3})
        with self.assertRaisesRegex(ValueError, "unexplained"):
            fd.compare(a, a, (1, {}))
        with self.assertRaisesRegex(ValueError, "model time"):
            fd.compare(a, a, (2, {}))
        with self.assertRaisesRegex(ValueError, "copy-free"):
            fd.compare(a, dict(a, copy=0))
        with self.assertRaisesRegex(ValueError, "key mapping"):
            fd.compare(a, dict(a, sent="l"))
        with self.assertRaisesRegex(ValueError, "first spikes"):
            fd.compare(a, dict(a, net=dict(a["net"], spikes=[[2, 2]])))

    def test_completed_journal_by_task_instead_of_position(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            log = folder/"journal.jsonl"
            rows = []
            for trial, (layout, condition, task) in enumerate(choice.schedule()):
                start = row([1 if "contents" in task else 2], {}, layout)
                for slot in range(choice.SLOTS):
                    rows.append(dict(start, i=len(rows), phase="test", condition=condition,
                                     trial=trial, slot=slot, task=task))
            log.write_text("".join(journal.compact(r)+"\n" for r in rows))
            journal.store(folder/"meta.json", dict(completed=True, hashes={"journal.jsonl": journal.fingerprint(log)},
                          states={}, protocol="D01", frozen=True, teacher=False, preopened=True, span=choice.WINDOW))
            report = fd.audit(log)
            self.assertFalse(report["inspected"])
            self.assertEqual(len(report["pairs"]), 8)
            self.assertEqual(report["summary"]["changed_sensors_same_drive"], 8)
            self.assertEqual(report["summary"]["changed_choices"], 0)
            for r in report["pairs"]:
                self.assertEqual(r["only_contents"], [1])
                self.assertEqual(r["only_location"], [2])
                self.assertTrue(r["same_drive"])
            log.write_text(log.read_text()+"\n")
            with self.assertRaisesRegex(ValueError, "changed D01"):
                fd.audit(folder)
