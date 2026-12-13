"""Synthetic replay checks. No recordings, VM or Rust binary required."""
from contextlib import contextmanager
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from . import replay as r
from .__main__ import audit, summary


def classroom():
    rgb = np.full((800, 1280, 3), 255, np.uint8)
    for j in range(4):
        y = 206 + 66*j
        rgb[y:y+55, 36:852] = r.BACKGROUND if j % 2 else (230, 245, 244)
        rgb[y+16:y+30, 52:90] = (98, 66, 141) if j % 2 else (0, 111, 120)
        rgb[y+16:y+30, 204:250] = (16, 43, 60)
    rgb[700:728, 178:836] = 15
    return rgb


class ReplyPixels(unittest.TestCase):
    def test_isolate_latest_body_and_keep_mirror_histogram(self):
        rgb = classroom()
        original = rgb.copy()
        blank, mirror = list(r.variants(rgb))
        target = np.s_[404:459, 178:836]
        self.assertEqual(blank[0], "blank")
        self.assertEqual(mirror[0], "mirror")
        self.assertEqual(blank[2], 14*46)
        self.assertEqual(mirror[2], 2*blank[2])
        self.assertTrue(np.all(blank[1][target] == r.BACKGROUND))
        np.testing.assert_array_equal(mirror[1][target][:, ::-1], original[target])
        np.testing.assert_array_equal(rgb, original)
        for _, changed, _ in (blank, mirror):
            changed[target] = original[target]
            np.testing.assert_array_equal(changed, original)

    def test_reject_clipped_or_missing_text(self):
        for region, value in [(np.s_[405:425, 178], 0), (np.s_[420:434, 204:250], r.BACKGROUND)]:
            rgb = classroom()
            rgb[region] = value
            with self.assertRaises(ValueError):
                r.reply_body(rgb)


def turn(n, submitted, index):
    return dict(id=n, submitted=submitted, visible_index=index, fallback=None,
                display_status="cutoff" if index is None else "guest_then_reply")


class Windows(unittest.TestCase):
    def test_cutoff_and_zero_based_inclusive_last_decision(self):
        events = list(r.trials([turn(1, 4, 5), turn(2, 9, 12), turn(3, 13, None)], 13))
        self.assertEqual([(t["journal_index"], t["stop_exclusive"]) for t in events],
                         [(5, 9), (12, 13), (None, 13)])
        self.assertEqual(list(r.trials([turn(1, 44, 46)], 48))[0]["stop_exclusive"], 48)
        for i in [3, 9]:
            with self.assertRaises(ValueError):
                list(r.trials([turn(1, 4, i), turn(2, 9, None)], 12))

    def test_missing_is_neither_a_match_nor_a_change(self):
        events = list(r.trials([turn(1, 4, 5), turn(2, 8, None)], 8))
        events[0]["blank"] = dict(first_motor=5, first_choice=6, sensory_changed=True, core_changed=True)
        events[0]["mirror"] = dict(first_motor=5, first_choice=5, sensory_changed=True, core_changed=False)
        report = summary(events)
        self.assertEqual((report["tested"], report["missing"]), (1, 1))
        self.assertEqual(report["blank"]["motor"], 1)
        self.assertEqual(report["blank"]["choice"], 0)
        self.assertEqual(report["blank"]["through_next_post"], 1)
        self.assertEqual(report["mirror"]["choice"], 1)
        self.assertEqual(summary([events[1]])["blank"]["choice"], 0)

    def test_reject_duplicate_sources(self):
        with self.assertRaisesRegex(ValueError, "distinct"):
            audit(["."]*5)


class Replay(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.path = Path(work.name)
        self.rows = [
            dict(i=i, start=i*r.paced_test.WIDTH+1, end=(i+1)*r.paced_test.WIDTH,
                 keys=["a"], sent=["a"], motor=[2, 1], executed=["d"] if i == 5 else ["a"],
                 regions=[[2]]*9+[[3], [2]], image=str(i), identical=True, spikes=23, copies=1, feedback=1)
            for i in range(5, 8)]
        self.requests = []
        self.results = [dict(row) for row in self.rows]
        for result in self.results:
            t = result["start"]
            result.update(events=[(t, 18), (t+2, 19), (t+15, 18)], regions=result["regions"].copy())

    @contextmanager
    def observer(self, config, load_model, save_model):
        def query(request):
            response = self.results[len(self.requests)]
            self.requests.append((request, Path(request["frame"]).read_bytes()))
            return response
        self.assertEqual(load_model, self.path/"state")
        self.assertEqual(config, r.paced_test.CONFIG)
        yield dict(keys=["a", "d"], offset=5, window_us=r.paced_test.WIDTH,
                   cells=[[18, 9], [19, 9]], groups=[2]*11), query, 0

    def run_trial(self, original=False):
        def restore(folder, key, filename):
            filename.write_bytes(key.encode())
        with patch.object(r.journal, "process", self.observer), patch.object(r.journal, "restore_frame", restore):
            kwargs = dict(save=self.path/"next") if original else dict(substitute=classroom())
            return r.run_segment(self.path, self.rows, self.path/"state", self.path/"frame", **kwargs)

    def test_first_change_can_be_silence_and_stops_before_next_copy(self):
        self.results[0].update(motor=[2, 0], events=self.results[0]["events"][::2],
                               regions=[[2]]*11)
        self.results[1].update(keys=[], motor=[0, 0], events=[], regions=[[2]]*9+[[0], [2]])
        result = self.run_trial()
        self.assertEqual((result["first_motor"], result["first_choice"]), (5, 6))
        self.assertEqual(result["alternative"], dict(counts=[0, 0], first_us=[None, None], keys=[]))
        self.assertEqual(len(self.requests), 2)
        self.assertEqual([req["feedback"] for req, _ in self.requests], [["d"], ["a"]])
        self.assertTrue(all(set(req) == {"frame", "feedback"} for req, _ in self.requests))
        self.assertEqual(self.requests[0][1], b"P6\n1280 800\n255\n"+classroom().tobytes())
        self.assertEqual(self.requests[1][1], b"6")

    def test_unchanged_choice_allows_replay_to_boundary(self):
        self.results[0]["regions"][0] = [3]
        result = self.run_trial()
        self.assertTrue(result["sensory_changed"])
        self.assertFalse(result["core_changed"])
        self.assertIsNone(result["first_choice"])
        self.assertEqual(len(self.requests), 3)

    def test_reference_and_clock_and_twin_must_agree(self):
        original = self.results[0]
        self.assertEqual(len(self.run_trial(original=True)[0]), 3)
        for field, value in [("keys", []), ("motor", [3, 1]), ("end", 12), ("identical", False),
                             ("spikes", 31), ("copies", 0), ("feedback", 2)]:
            self.requests.clear()
            self.results[0] = dict(original, **{field: value})
            with self.assertRaises(ValueError):
                self.run_trial(original=True)

    def test_cannot_save_a_fork(self):
        with self.assertRaises(ValueError):
            r.run_segment(self.path, self.rows, self.path/"state", self.path/"frame",
                          save=self.path/"next", substitute=classroom())

    def test_schedule_uses_absolute_indices_and_rejects_bad_intervals(self):
        image = classroom()
        second = np.zeros_like(image)
        def run(schedule):
            return r.sequence(self.path, self.rows, self.path/"state", self.path/"frame",
                              config=r.paced_test.CONFIG, pending=(), replacements=schedule)

        def restore(folder, key, filename):
            filename.write_bytes(key.encode())

        with patch.object(r.journal, "process", self.observer), patch.object(r.journal, "restore_frame", restore):
            for invalid in [{}, {6: image}, {5: image, 8: second}, {5: image[:-1]}]:
                with self.assertRaises(ValueError):
                    run(invalid)
            self.assertFalse(self.requests)
            choices, _, _, _ = run({5: image, 7: second})
        self.assertEqual(len(choices), 3)
        self.assertEqual([pixels for _, pixels in self.requests],
                         [b"P6\n1280 800\n255\n"+image.tobytes(), b"6", b"P6\n1280 800\n255\n"+second.tobytes()])


class MotorDecoder(unittest.TestCase):
    def test_arrival_after_window_belongs_to_next_decision(self):
        first = dict(start=1, end=50, events=[(2, 19), (50, 18)], regions=[[0]]*9+[[2]],
                     motor=[0, 1], keys=["d"])
        choice, pending = r.motor.decode([18, 19], first, ())
        self.assertEqual(choice["first_us"], [None, 2])
        self.assertEqual(pending, (18,))
        second = dict(start=51, end=100, events=[(51, 19)], regions=[[0]]*9+[[1]],
                      motor=[1, 1], keys=["a"])
        choice, pending = r.motor.decode([18, 19], second, pending)
        self.assertEqual(choice["first_us"], [0, 1])
        self.assertEqual(pending, ())
        with self.assertRaisesRegex(ValueError, "pulse counts"):
            r.motor.decode([18, 19], second, ())

    def test_timing_can_flip_at_constant_counts_or_produce_silence(self):
        for t, keys in [(8, ["a"]), (10, []), (12, ["d"])]:
            step = dict(start=1, end=50, events=[(t, 18), (10, 19)], regions=[[0]]*9+[[2]],
                        motor=[1, 1], keys=keys)
            choice, _ = r.motor.decode([18, 19], step, ())
            self.assertEqual(choice["keys"], keys)
            with self.assertRaisesRegex(ValueError, "reconstructed choice"):
                r.motor.decode([18, 19], dict(step, keys=[] if keys else ["a"]), ())

    def test_count_beats_earlier_pulse_and_truncation_is_rejected(self):
        step = dict(start=1, end=50, events=[(1, 19), (12, 18), (32, 18)],
                    regions=[[0]]*9+[[3]], motor=[2, 1], keys=["a"])
        self.assertEqual(r.motor.decode([18, 19], step, ())[0]["keys"], ["a"])
        step["regions"][9] = [4]
        with self.assertRaisesRegex(ValueError, "missing motor events"):
            r.motor.decode([18, 19], step, ())


class CheckpointChain(unittest.TestCase):
    def test_skip_missing_and_resume_from_original_before_each_reply(self):
        turns = [turn(1, 4, 5), turn(2, 8, None), turn(3, 12, 13)]
        meta = dict(social={"midpoint": 16}, journal_sha256="journal", dialogue_sha256="dialogue",
                    native={"sha256": "24"})
        rows = [dict(i=i, t=i*10, image=str(i)) for i in range(24)]
        segments = []

        def segment(folder, part, state, frame, *, pending, save=None, substitute=None):
            self.assertEqual(pending, (part[0]["i"],))
            segments.append((state.name, part[0]["i"], part[-1]["i"], save.name if save else None))
            if save:
                return [{}]*len(part), (part[-1]["i"]+1,)
            return dict(first_motor=None, first_choice=None)

        def replay():
            return r.replay(Path("B"), "B", Path("parent"), {})

        with (patch.object(r.sensory_test, "continuation", return_value=(meta, {})),
              patch.object(r.journal, "native_input"),
              patch.object(r.motor, "initial_pending", return_value=(0,)),
              patch.object(r.teaching_audit, "session", return_value=dict(turns=turns)),
              patch.object(r.journal, "entries", return_value=rows),
              patch.object(r.journal, "fingerprint", side_effect=lambda path: path.stem),
              patch.object(r.rate_audit, "frame", return_value=classroom()),
              patch.object(r, "run_segment", side_effect=segment)):
            report = replay()
            self.assertEqual(segments, [
                ("model.nvm", 0, 4, "5.nvm"),
                ("5.nvm", 5, 12, "13.nvm"),
                ("13.nvm", 13, 23, "24.nvm"),
                ("5.nvm", 5, 7, None), ("5.nvm", 5, 7, None),
                ("13.nvm", 13, 15, None), ("13.nvm", 13, 15, None)])
            self.assertEqual(report["events"][0]["display_window"], 6)
            self.assertNotIn("blank", report["events"][1])
            meta["native"]["sha256"] = "different"
            with self.assertRaisesRegex(ValueError, "live state"):
                replay()
