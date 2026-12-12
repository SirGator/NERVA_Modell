import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from . import journal, rest_test, rest_view
from .rest_view import cursor_control, timeline


class PlayerClockTests(unittest.TestCase):
    def setUp(self):
        self.rows = [dict(t=11, decided=25, sent=["d"]), dict(t=58, decided=72, sent=[])]
        self.clock = [dict(captured=i*10, frame=i, fps=10, repeated=0) for i in range(10)]
        self.actions = [dict(origin="neuronal", type="keys", values=keys, t=t)
                        for keys, t in ((["d"], 26), ([], 41), ([], 73))]

    def test_wait_for_release_then_clamp_to_before_next_choice(self):
        self.assertEqual(timeline(self.rows, self.actions, self.clock),
                         dict(boundaries=[5, 8], stops=[2, 7, 9], n=10))

    def test_missing_frame_or_flank(self):
        self.actions[1]["t"] = 71
        with self.assertRaisesRegex(ValueError, "no image"):
            timeline(self.rows, self.actions, self.clock)
        with self.assertRaisesRegex(ValueError, "actuator"):
            timeline(self.rows, self.actions[1:], self.clock)
        self.clock[1]["repeated"] = 1
        with self.assertRaisesRegex(ValueError, "10 Hz"):
            timeline(self.rows, self.actions, self.clock)


class CursorTests(unittest.TestCase):
    def test_require_matched_intervention_in_both_directions(self):
        tests = {}
        for word, before, after in (("a7", ["a"], []), ("d7", [], ["a"])):
            tests[word] = dict(journal=word, outside=[dict(start=21, first_choice=22, matches_other=True,
                                                          original=dict(keys=before), observed=dict(keys=after))])
        checks = {"arms": {"K": dict(first_output_change=22, tests=tests)}}
        pair = dict(split=22, tests=tests, differences=[dict(window=21, outside_roi=18,
                                                            outside_xyxy_exclusive=[368, 86, 369, 104])])
        with tempfile.TemporaryDirectory() as work:
            path = Path(work)/"control.json"
            journal.store(path, {"arms": {"K": pair}})
            self.assertFalse(cursor_control(None, checks))
            self.assertTrue(cursor_control(path, checks))
            tests["a7"]["journal"] = "unrelated"
            with self.assertRaisesRegex(ValueError, "does not match"):
                cursor_control(path, checks)


class TypeViewTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.source = Path(work.name)
        self.films = self.source/"films"
        self.films.mkdir()
        self.study = self.source/"study.json"
        self.sizes = {}
        for size in (10, 28):
            arms = {}
            for arm in "FKZ":
                tests = {w: self.trial(size, arm, w) for w in ("a9", "d9")}
                traces = [t["trace"] for t in tests.values()]
                motor = dict(traces=traces, first_action=2, first_counts=2, first_pulse_train=2)
                arms[arm] = dict(tests=tests, all_glyph_only=True, motor=motor)
            self.sizes[str(size)] = dict(arms=arms)
        self.first = self.sizes["10"]["arms"]["F"]["tests"]["a9"]

    def trial(self, size, arm, word):
        folder = self.source/f"glyphsize{size}{arm}{word}71"
        folder.mkdir()
        rows, actions = [], []
        trace = "a"+word[0]+"-"*22
        for i, key in enumerate(trace):
            t = i*100+11
            keys = [key] if key != "-" else []
            rows.append(dict(i=i, t=t, decided=t+14, sent=keys, motor=[int(key=="a"), int(key=="d")],
                             recording=folder.name))
            for j, values in enumerate(([keys, []] if keys else [[]])):
                actions.append(dict(origin="neuronal", type="keys", values=values, t=t+15+j*10))
        clock = [dict(captured=i*10, frame=i, fps=10, repeated=0) for i in range(240)]
        for name, records in (("journal", rows), ("actions", actions), ("clock", clock)):
            (folder/(name+".jsonl")).write_text("".join(journal.compact(r)+"\n" for r in records))
        digest = journal.fingerprint(folder/"journal.jsonl")
        journal.store(folder/"meta.json", dict(completed=True, journal_sha256=digest, observations=24,
                                               steps=24, apps=["continue"], document=dict(steady_type=size)))
        movie = self.films/(str(len(list(self.films.iterdir()))+1)+"-trial")
        movie.mkdir()
        (folder/"guest.mp4").write_bytes(folder.name.encode())
        (movie/"Full.mp4").write_bytes(movie.name.encode())
        full = dict(sha256=journal.fingerprint(movie/"Full.mp4"), nb_frames="240", avg_frame_rate="10/1")
        video = journal.fingerprint(folder/"guest.mp4")
        journal.store(movie/"Provenance.json", dict(journal_sha256=digest, source_sha256=video, files=dict(Full=full)))
        status, text, match = {"F": ("match", trace[:2], True), "K": ("unreadable", None, None),
                               "Z": ("mismatch", "d", False)}[arm]
        return dict(folder=folder.name, journal=digest, trace=trace, status=status, visible_text=text,
                    matches_sent=match, video_sha256=video, clock_sha256=journal.fingerprint(folder/"clock.jsonl"))

    def render(self):
        journal.store(self.study, dict(sizes=self.sizes))
        rest_view.build(self.source, None, self.films, type_study=self.study)
        return (self.films/"Schriftvergleich.html").read_text()

    def test_twelve_choices_and_visible_outcomes_without_overwriting_rest(self):
        other = self.films/"Vergleich.html"
        other.write_text("REST")
        page = self.render()
        self.assertEqual(other.read_text(), "REST")
        data, _ = json.JSONDecoder().raw_decode(page.split("const data=", 1)[1])
        self.assertEqual(len(data["pairs"]), 6)
        films = {data[k][w]["file"] for k in data["pairs"] for w in ("a9", "d9")}
        self.assertEqual(len(films), 12)
        self.assertEqual(data["10F"]["a9"]["visible_text"], "aa")
        self.assertFalse(data["10Z"]["d9"]["matches_sent"])
        self.assertIsNone(data["28K"]["a9"]["matches_sent"])
        self.assertEqual(data["28K"]["a9"]["stops"][2], 16)
        self.assertNotIn(str(self.source), page)

    def test_existing_rest_mode(self):
        checks = dict(identical_starts=True, arms={"F": dict(glyph_only=True, tests={"a7": self.first})})
        with patch.object(rest_test, "audit", return_value=checks):
            rest_view.build(self.source, self.study, self.films)
        self.assertTrue((self.films/"Vergleich.html").is_file())
        self.assertFalse((self.films/"Schriftvergleich.html").exists())

    def test_reject_modified_media_and_recordings(self):
        folder = self.source/self.first["folder"]
        for path, error in ((self.films/"1-trial"/"Full.mp4", "full film"), (folder/"guest.mp4", "full film"),
                            (folder/"journal.jsonl", "changed journal"), (folder/"clock.jsonl", "changed camera")):
            with self.subTest(path=path):
                original = path.read_bytes()
                path.write_bytes(original+b"x")
                with self.assertRaisesRegex(ValueError, error):
                    self.render()
                path.write_bytes(original)

    def test_reject_bad_evidence(self):
        for field, value, error in (("folder", "../other", "condition"), ("trace", "-"*24, "trace"),
                                    ("visible_text", "dd", "visible result"), ("journal", "unrelated", "journal")):
            with self.subTest(field=field), patch.dict(self.first, {field: value}):
                with self.assertRaisesRegex(ValueError, error):
                    self.render()
        self.sizes["10"]["arms"]["F"]["motor"]["first_counts"] = None
        with self.assertRaisesRegex(ValueError, "pair comparison"):
            self.render()

    def test_reject_ambiguous_or_mistimed_film(self):
        path = self.films/"1-trial"/"Provenance.json"
        rec = json.loads(path.read_text())
        rec["files"]["Full"]["nb_frames"] = 239
        journal.store(path, rec)
        with self.assertRaisesRegex(ValueError, "recording clock"):
            self.render()
        journal.store(self.films/"2-trial"/"Provenance.json", rec)
        with self.assertRaisesRegex(ValueError, "ambiguous journal"):
            self.render()
