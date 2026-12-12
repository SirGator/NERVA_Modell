"""Controls for the matched H139 guest comparisons, without a guest or any data files."""
from copy import deepcopy
import unittest

from . import drive_audit as audit, drive_build as build, drive_replay as replay, drive_study as lab
from .terminal_audit import PORTS


def cohorts():
    result = []
    for _ in range(4):
        result.append([dict(cue=cue, slots=[None]*4, once=False, first=False, silent=True)
                       for cue in (*PORTS[:26], None)])
    return result


def tap(record, key):
    record.update(slots=[key, None, None, None], once=key == record["cue"],
                  first=key == record["cue"], silent=False)


class DriveChecks(unittest.TestCase):
    def test_matched_success_requires_fulfilling_both_requests(self):
        groups = cohorts()
        _, active, quiet, _ = groups
        tap(active[0], "a")
        tap(quiet[0], "a")
        tap(active[1], "d")
        tap(quiet[2], "c")
        out = audit.compare(*groups, set(PORTS[:9]))
        self.assertEqual(out["all"]["n"], 26)
        self.assertEqual(out["all"]["joint"], 1)
        self.assertEqual(out["all"]["active"], 2)
        self.assertEqual(out["all"]["quiet"], 24)
        self.assertEqual(out["all"]["same"], 24)
        self.assertEqual(out["rest"]["joint"], 0)
        quiet[0], quiet[1] = quiet[1], quiet[0]
        with self.assertRaisesRegex(ValueError, "misaligned cue"):
            audit.compare(*groups, set(PORTS[:9]))

    def test_unexplained_pixels_during_or_between_pauses(self):
        rows = [dict(sent=[], external=[], image="initial", after="initial") for _ in range(5)]
        audit.continuity(rows)
        rows[-1]["after"] = "changed"
        with self.assertRaisesRegex(ValueError, "pause"):
            audit.continuity(rows)
        rows[-1]["image"] = "changed"
        with self.assertRaisesRegex(ValueError, "between"):
            audit.continuity(rows)

    def test_schedule_and_motor_only_intervention(self):
        conditions = list(lab.schedule())
        self.assertEqual((len(conditions), replay.COUNT), (81, 81))
        self.assertEqual([x[2] for x in conditions], list(range(81)))
        self.assertEqual([x[4] for x in conditions[54:]], [x[4] for x in conditions[:27]])
        self.assertEqual(build.program("damped"), build.program("quiet"))
        self.assertNotEqual(build.program("damped"), build.program("muted"))
        ref = dict(local=dict(coupled=True, fired=[2]), bins=[dict(motor=[1], relay=[0]*29, core=[12], us=5)],
                   keys=["a"], motor=[1], visual_trace=[[3]])
        test = deepcopy(ref)
        test.update(keys=[], motor=[0])
        test["bins"][0].update(motor=[0], us=8)
        build.projection(test, ref, True)
        test["bins"][0]["core"][0] += 1
        with self.assertRaisesRegex(ValueError, "upstream"):
            build.projection(test, ref, True)

    def test_activity_stops_at_first_different_action(self):
        base = dict(local={}, visual_trace=[[]]*32,
                    bins=[dict(core=[2], motor_arrivals=[1], relay=[0], motor=[0]) for _ in range(32)])
        left = [dict(executed=[], slot=i, net=deepcopy(base)) for i in range(5)]
        right = deepcopy(left)
        right[1]["net"]["bins"][7]["motor"] = [1]
        right[2]["executed"] = ["w"]
        data = audit.paired_activity(left, right, 1)
        self.assertEqual(len(data), 2)
        self.assertEqual((data[1]["motor"], data[1]["motor_arrivals"]), (1, 0))
        with self.assertRaisesRegex(ValueError, "divergent inputs"):
            audit.paired_activity(left, right, None)
