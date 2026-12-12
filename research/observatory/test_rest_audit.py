"""Small journals with motor emissions exactly at both kinds of boundary."""
import json
from pathlib import Path
import tempfile
import unittest

from . import journal, rest_audit as ra
from .test_delay_pixels import fixture
from .test_social_test import rewrite

A, D = 4352, 4353


def save_rows(folder, meta, rows):
    rewrite(folder/"journal.jsonl", rows)
    meta["journal_sha256"] = journal.fingerprint(folder/"journal.jsonl")
    journal.store(folder/"meta.json", meta)


def emit(folder, row, events):
    row["regions"] = [[0] for _ in range(11)]
    row["regions"][9][0] = len(events)
    journal.store(folder/"windows"/f"{row['i']}.json.gz", dict(events=events))


def trial(root, period=4, scale=.1):
    source, test = root/"practice", root/"transfer"
    header = dict(keys=["a", "d"], window_us=50000, groups=[4096, 256]+[0]*7+[2, 2],
                  cells=[[A, 9], [D, 9]])
    fixture(source, "Explore the keyboard.")
    meta = journal.validated(source)
    meta["config"]["motor_scale"] = scale
    parent = list(journal.entries(source))
    (source/"windows").mkdir()
    journal.store(source/"header.json.gz", header)
    # Previous *action* is A, while D emitted at the checkpoint is still travelling.
    emit(source, parent[-1], [[parent[-1]["end"], D]])
    save_rows(source, meta, parent)
    fixture(test, "Write four letters with equal numbers of each kind", source)
    meta = journal.validated(test)
    meta["config"]["motor_scale"] = scale
    meta["act_every"] = period
    rows = list(journal.entries(test))
    (test/"windows").mkdir()
    journal.store(test/"header.json.gz", dict(header, offset=720, structure_at=720))
    events = map(json.loads, (test/"actions.jsonl").read_text().splitlines())
    actions = [e for e in events if e["origin"] == "extern"]
    previous = ["a"]
    for n, row in enumerate(rows, 1):
        start, end = row["start"], row["end"]
        pulses, counts, keys = {
            1: ([[start, A], [end, A]], [1, 1], ["d"]),
            2: ([[start, D]], [1, 1], ["a"]),
            3: ([], [0, 0], []),
            4: ([[start, A], [start, D]], [1, 1], []),
            8: ([[start, D], [start+2, A]], [1, 1], ["d"]),
            24: ([[start, A], [end, D]], [1, 0], ["a"]),
        }.get(n, ([[start, A]], [1, 0], ["a"]))
        emit(test, row, pulses)
        sent = [] if n % period else keys
        row.update(executed=previous, keys=keys, sent=sent, motor=counts)
        previous = sent
        for i, codes in enumerate([sent, []] if sent else [[]], 1):
            actions.append(dict(type="keys", values=codes, t=row["decided"]+i, origin="neuronal"))
    rewrite(test/"actions.jsonl", actions)
    save_rows(test, meta, rows)
    return test


class RestTests(unittest.TestCase):
    def test_decision_classes(self):
        for pulses, kind, expected in [
            ([[], []], "no_pulses", []),
            ([[1, 3], [1, 4]], "exact_tie", []),
            ([[2], [1]], "earlier_first", ["d"]),
            ([[2, 3], [1]], "strict_win", ["a"]),
        ]:
            decision = ra.decision(pulses)
            self.assertEqual((decision["kind"], decision["keys"]), (kind, expected))

    def test_checkpoint_boundary_gate_and_strict_prefix(self):
        with tempfile.TemporaryDirectory() as work:
            result = ra.audit(trial(Path(work)))
            one, two = result["decisions"][:2]
            self.assertEqual(result["incoming"], ["d"])
            self.assertEqual(result["outgoing"], ["d"])
            self.assertEqual(one["executed"], ["a"])
            self.assertEqual(one["first_us"], [1, 0])
            self.assertEqual(two["first_us"], [0, 1])
            self.assertEqual(result["totals"]["all"], dict(no_pulses=1, exact_tie=1,
                                                           earlier_first=3, strict_win=19))
            self.assertEqual(result["totals"]["released"]["exact_tie"], 1)
            self.assertEqual(result["totals"]["withheld"], 17)
            self.assertEqual(result["strict_candidates"], dict(first_difference=1, observed="d", strict="-"))
            self.assertEqual(result["strict_device"], dict(first_difference=8, observed="-------d", strict="--------"))

    def test_every_window_connected_and_another_scale(self):
        with tempfile.TemporaryDirectory() as work:
            path = trial(Path(work), period=1, scale=.025)
            result = ra.report([path])
            self.assertEqual(result["totals"]["sent"], 22)
            self.assertEqual(result["totals"]["blocked"], 0)
            self.assertEqual(result["trials"][0]["motor_scale"], .025)
            self.assertEqual(result["trials"][0]["strict_device"]["first_difference"], 1)
            self.assertNotIn("decisions", result["trials"][0])

    def test_incomplete_emission_log_and_corrupt_counts(self):
        with tempfile.TemporaryDirectory() as work:
            test = trial(Path(work))
            meta, rows = journal.validated(test), list(journal.entries(test))
            rows[0]["motor"] = [0, 1]
            save_rows(test, meta, rows)
            with self.assertRaisesRegex(ValueError, "window 1 motor"):
                ra.audit(test)
            rows[0]["motor"] = [1, 1]
            save_rows(test, meta, rows)
            journal.store(test/"windows"/"0.json.gz", dict(events=[]))
            with self.assertRaisesRegex(ValueError, "motor emission"):
                ra.audit(test)

    def test_candidate_gate_and_copy_must_each_match(self):
        with tempfile.TemporaryDirectory() as work:
            path = trial(Path(work))
            meta, rows = journal.validated(path), list(journal.entries(path))
            for key, changed in (("keys", ["a"]), ("sent", ["d"]), ("executed", [])):
                altered = [dict(rows[0], **{key: changed}), *rows[1:]]
                save_rows(path, meta, altered)
                with self.subTest(field=key), self.assertRaises(ValueError):
                    ra.audit(path)
