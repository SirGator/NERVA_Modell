"""Timing and provenance checks. These clock fixtures never enter a recording."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from . import cinema_command, cinema_sequence
from .cinema import KEYS, ExplorationMark, Layout, Mark, actions_text, timeline, validate_transfer
from .cinema_text import chapters, cues, editions, timestamp, transfer_section


class ClockTests(TestCase):
    def setUp(self):
        self.clock = [dict(start=1, captured=t, frame=i, repeated=n, fps=10)
                      for i, t, n in [(0, 20, 0), (1, 100001, 0), (3, 300100, 1)]]
        self.actions = [dict(t=t, type="keys", values=keys) for t, keys in
                        [(40000, ["q"]), (85000, []), (185000, ["backspace"]), (230000, [])]]
        self.rows = [dict(i=0, t=30000, decided=100001, sampled=275000)]

    def test_device_events_within_a_single_camera_interval(self):
        self.assertEqual(actions_text(self.actions), ["Down Q", "Up Q", "Down BACKSPACE", "Up BACKSPACE"])
        self.assertEqual(timeline(self.clock, self.rows, self.actions), [
            Mark(20, -1, -1, -1), Mark(100001, 0, 1, -1),
            Mark(100001, 0, 1, -1), Mark(300100, 0, 3, 0)])

    def test_resources_without_individual_timestamps_wait_for_next_pair(self):
        del self.rows[0]["sampled"]
        self.rows.append(dict(i=1, t=210000, decided=298000))
        marks = timeline(self.clock, self.rows, self.actions)
        self.assertEqual([m.resource for m in marks], [-1, -1, -1, 1])

    def test_rejects_missing_frame_and_missing_tail(self):
        with self.assertRaises(ValueError):
            timeline(self.clock[:2], self.rows, self.actions)
        self.clock[-1]["repeated"] = 0
        with self.assertRaises(ValueError):
            timeline(self.clock, self.rows, self.actions)

    def test_rejects_invisible_intermediate_pair(self):
        self.rows.append(dict(i=1, t=200000, decided=210000))
        self.rows.append(dict(i=2, t=220000, decided=250000))
        with self.assertRaises(ValueError):
            timeline(self.clock, self.rows, self.actions)

    def test_chapters_use_playback_time(self):
        stages = [(0, "setup"), (11, "practice"), (600, "shift"), (840, "zoom")]
        self.assertEqual(chapters(stages, 15, 1060),
                         "00:00 External setup / Shuffled key practice\n00:40 New position\n00:56 New size")
        self.assertEqual(timestamp(3601005), "01:00:01,005")

    def test_proposal_and_image_response_have_separate_clocks(self):
        self.rows[0].update(phase="practice", noise={}, proposed=100001, seen=150000, decided=180000)
        marks = timeline(self.clock, self.rows, self.actions)
        self.assertEqual([(m.proposal, m.sample) for m in marks], [(-1,-1), (0,-1), (0,-1), (0,0)])
        self.rows[0]["proposed"] = 150001
        with self.assertRaises(ValueError):
            timeline(self.clock, self.rows, self.actions)


class SpontaneousTests(TestCase):
    def setUp(self):
        self.meta = dict(seed=1, layout="reverse", noise=True, restart_at=1)
        net = dict(drive=[0.1]+[0]*25, choice=0, edges=[0]*26, spikes=[], movement=0,
                   start=1, end=50000, neurons=1204, synapses=26, formed=0, removed=0,
                   increase=0, decrease=0, active=[])
        self.rows = [
            dict(phase="practice", port=1, sent="y", expected=None, net=net, system={"cpu": 7},
                 noise=dict(drive=[0,1]+[0]*24, choice=1, arrivals=[[123,1]], at=10001)),
            dict(phase="practice", port=None, sent=None, expected=None, net=net, system={},
                 noise=dict(drive=[0]*26, choice=None, arrivals=[], at=10001)),
            dict(phase="shift", port=0, sent="z", expected="z", net=net, system={}),
            dict(phase="zoom", port=None, sent=None, expected="a", net=net, system={})]

    def test_distinguishes_spontaneous_rest_and_unsent_response(self):
        layout = Layout(0, self.meta, self.rows, [])
        mark = ExplorationMark(123, 0, -1, 0, 1)
        with patch("echo.cinema.label") as label:
            layout.draw(layout.panel(mark.sample), mark)
            labels = [call.args[3] for call in label.call_args_list]
        self.assertIn("Idle · no key", labels)
        self.assertIn("Visual response · unsent", labels)
        self.assertNotIn("7.0%", labels)
        self.rows[0]["port"] = 0
        with self.assertRaises(ValueError):
            Layout(0, self.meta, self.rows, [])

    def test_resume_caption_test_denominators_and_chapter_timing(self):
        frames = [ExplorationMark(i, i, -1, i, min(i,1)) for i in range(4) for _ in range(300)]
        with TemporaryDirectory() as work:
            folder = Path(work)
            _, guide = editions(folder, frames, self.rows, self.meta, 10, 2)
            srt = (folder/"Guide.en.srt").read_text().replace("\n", " ")
        self.assertIn("Poisson", srt)
        self.assertIn("new process", srt)
        self.assertNotIn("external schedule", srt)
        self.assertIn("00:15 Practice from saved state", guide["description"])
        self.assertIn("1 of 26 keys", guide["description"])
        self.assertIn("Zoom gave 0 key matches", guide["description"])


class TransferTests(TestCase):
    def setUp(self):
        self.meta = dict(seed=7311, parent_seed=7211, transfer=True, layout="normal")
        self.rows, self.actions = [], []
        for phase in ("chain", "cursor", "font"):
            for port, letter in enumerate(KEYS.lower()):
                i = len(self.rows)
                start = 31_200_001 + i*50_000
                choice = None if i == 26 else port
                sent = None if choice is None else letter
                net = dict(drive=[0.1 if j == choice else 0 for j in range(26)], choice=choice,
                           edges=[1]*26, spikes=[], movement=0, start=start, end=start+49_999,
                           neurons=1204, synapses=52, formed=0, removed=0, increase=0, decrease=0, active=[])
                self.rows.append(dict(t=100+i*100, phase=phase, port=choice, sent=sent,
                                      expected=letter, net=net, system={}))
                if sent:
                    for values in ([sent], []):
                        self.actions.append(dict(type="keys", values=values, origin="neuronal"))

    def test_setup_times_and_frozen_scores(self):
        layout = Layout(0, self.meta, self.rows, self.actions)
        self.assertEqual(layout.scores[25:27], [(26,26), (0,1)])
        self.assertEqual(layout.scores[51:53], [(25,26), (1,1)])
        self.assertEqual(transfer_section(self.rows, Mark(2650,25,-1,24)), "transfer_chain")
        self.assertEqual(transfer_section(self.rows, Mark(2670,25,-1,25)), "setup_cursor")
        self.assertEqual(transfer_section(self.rows, Mark(2700,25,-1,25)), "transfer_cursor")
        self.assertEqual(transfer_section(self.rows, Mark(5250,51,-1,51)), "setup_font")
        with patch("echo.cinema.label") as label:
            layout.draw(layout.panel(-1), Mark(0,-1,-1,-1))
            layout.draw(layout.panel(26), Mark(2750,26,-1,25))
            labels = [str(call.args[3]) for call in label.call_args_list]
        self.assertIn("31.2000 s", labels)
        self.assertIn("Idle", labels)
        self.assertNotIn("Practice", labels)

    def test_transfer_titles_captions_and_mouse(self):
        mouse = [dict(type="abs", values=[12,34]), dict(type="button", values=["left",True])]
        self.assertEqual(actions_text(mouse), ["Pointer 12 34", "left down"])
        frames = [Mark(i, i//100-1, -1, i//100-1) for i in range(100,7900,10)]
        with TemporaryDirectory() as work:
            folder = Path(work)
            _, guide = editions(folder, frames, self.rows, self.meta, 10, 1.5)
            srt = (folder/"Guide.en.srt").read_text().replace("\n", " ")
        self.assertIn("New Typeface", guide["title"])
        self.assertIn("7211", guide["description"])
        self.assertIn("Cursor gave 25 key matches in 26 trials", guide["description"])
        self.assertIn("I-beam", srt)
        self.assertIn("Nimbus Mono PS Regular", srt)
        self.assertNotIn("scheduled practice", guide["description"])

    def test_rejects_learning_extra_keys_and_missing_answers(self):
        validate_transfer(self.rows, self.actions)
        with self.assertRaises(ValueError):
            validate_transfer(self.rows, self.actions[:-2])
        with self.assertRaises(ValueError):
            validate_transfer(self.rows, self.actions+[dict(type="keys", values=["ret"], origin="extern")])
        self.rows[0]["net"]["movement"] = 0.1
        with self.assertRaises(ValueError):
            validate_transfer(self.rows, self.actions)


class AdaptationTests(TestCase):
    def setUp(self):
        self.meta = dict(seed=7411, parent_seed=7211, adapt=True, layout="normal")
        self.rows, self.actions = [], []
        for phase in ["practice"]*8 + ["shift", "zoom", "retention"]:
            for port, letter in enumerate(KEYS.lower()):
                i = len(self.rows)
                practice = phase == "practice"
                start = 31_200_001 + i*50_000
                net = dict(drive=[0]*26 if practice else [int(j == port) for j in range(26)],
                           choice=None if practice else port, edges=[1]*26,
                           spikes=[[start+42440,1152+port]] if practice else [],
                           movement=0.1 if practice else 0, start=start, end=start+49_999,
                           neurons=1204, synapses=52, formed=0, removed=0,
                           increase=int(practice), decrease=0, active=[])
                self.rows.append(dict(t=100+i*100, phase=phase, port=port, sent=letter,
                                      expected=None if practice else letter, net=net,
                                      system={"cpu": 7}, pid=1 if practice else 2))
                for values in ([letter], []):
                    self.actions.append(dict(type="keys", values=values,
                                             origin="exploration" if practice else "neuronal"))

    def test_external_practice_restart_and_retention(self):
        validate_transfer(self.rows, self.actions, adapt=True)
        layout = Layout(0, self.meta, self.rows, self.actions)
        self.assertEqual(layout.scores[207:209], [(0,0), (1,1)])
        self.assertEqual(layout.scores[259:261], [(26,26), (1,1)])
        self.assertEqual(transfer_section(self.rows, Mark(1,-1,-1,-1), True), "setup_practice")
        self.assertEqual(transfer_section(self.rows, Mark(20850,207,-1,207), True), "setup_shift")
        self.assertEqual(transfer_section(self.rows, Mark(26050,259,-1,259), True), "setup_retention")
        with patch("echo.cinema.label") as label:
            layout.draw(layout.panel(207), Mark(20850,207,-1,207))
            labels = [call.args[3] for call in label.call_args_list]
        self.assertIn("Visual response · unsent", labels)
        self.assertIn("External practice    208 / 208", labels)
        self.assertNotIn("7.0%", labels)

    def test_practice_origin_and_process_check(self):
        self.actions[0]["origin"] = "neuronal"
        with self.assertRaises(ValueError):
            validate_transfer(self.rows, self.actions, adapt=True)
        self.actions[0]["origin"] = "exploration"
        self.rows[208]["pid"] = 1
        with self.assertRaises(ValueError):
            validate_transfer(self.rows, self.actions, adapt=True)

    def test_adaptation_captions(self):
        frames = [Mark(i, i//100-1, -1, i//100-1) for i in range(100,28700,10)]
        with TemporaryDirectory() as work:
            folder = Path(work)
            _, guide = editions(folder, frames, self.rows, self.meta, 10, 1.5)
            srt = (folder/"Guide.en.srt").read_text().replace("\n", " ")
        self.assertIn("eight times in shuffled order", srt)
        self.assertIn("A new process has loaded", srt)
        self.assertIn("Retention gave 26 key matches", guide["description"])
        self.assertIn("7211", guide["description"])
        self.assertNotIn("Nimbus", srt)


class SequenceTests(TestCase):
    def setUp(self):
        self.meta = dict(seed=7511, parent_seed=7411, sequence=True, layout="normal", threshold=0.25, restart_at=272)
        chains = "ab cd ef ghi jkl mno pqr stuv wxyz".split()
        pairs = [chain[i:i+2] for chain in chains for i in range(len(chain)-1)]
        tests = [chain[i:] for chain in chains for i in range(len(chain))]
        self.make_rows(pairs, tests)

    def make_rows(self, fragments, tests, context=False):
        self.rows, self.actions = [], []
        start = 10_400_001 if context else 41_600_001
        for phase in ("practice", "shift", "zoom"):
            practice = phase == "practice"
            for trial, sequence in enumerate(fragments*8 if practice else tests):
                for slot in range(len(sequence) if practice else 6):
                    sent = sequence[slot] if slot < len(sequence) else None
                    port = KEYS.lower().index(sent) if sent else None
                    copy = port if practice else self.rows[-1]["port"] if slot else None
                    span = (50000,600,600,600,600,47600)[slot] if context else 50000
                    if practice:
                        span = 600 if slot+1 < len(sequence) else 50000-600*slot
                    drive = [1. if i == port and not practice else 0. for i in range(26)]
                    spikes = [] if copy is None else [[start,1152+copy]]
                    if practice and slot+1 == len(sequence):
                        spikes.append([start+8000-600*slot,1])
                    net = dict(drive=drive, choice=None if practice else port, edges=[1]*26,
                               spikes=spikes, movement=0, start=start, end=start+span-1,
                               neurons=1204, synapses=52, formed=0, removed=0,
                               increase=0, decrease=0, active=[1], routes=17)
                    if context:
                        net.update(hidden=16384, neurons=17588, context_edges=42)
                        if slot == 1:
                            spikes.extend([[start+10,1204], [start+10,17587]])
                    self.rows.append(dict(t=100*(len(self.rows)+1), trial=trial, slot=slot,
                                          phase=phase, port=port, copy=copy, sent=sent,
                                          expected=None if practice else sent, net=net,
                                          system={}, pid=1 if practice else 2))
                    start += span
                    if sent:
                        for values in ([sent], []):
                            self.actions.append(dict(type="keys", values=values,
                                                     origin="exploration" if practice else "neuronal"))

    def test_exact_trials_include_all_required_silence(self):
        scores = cinema_sequence.scores(self.rows)
        self.assertEqual(scores[276:278], [(0,0), (1,1)])
        self.assertEqual(scores[427:429], [(26,26), (0,0)])
        self.assertEqual(scores[-1], (26,26))
        self.rows[277]["sent"] = "b"
        self.assertEqual(cinema_sequence.scores(self.rows)[277], (0,1))
        self.assertIn("25 exact trials", cinema_sequence.report(self.rows[272:428]))

    def test_durations_copies_and_threshold(self):
        cinema_sequence.validate(self.rows, self.actions, "normal")
        self.rows[277]["net"]["drive"][0] = 0.25
        cinema_sequence.validate(self.rows, self.actions, "normal")
        self.rows[277]["net"]["drive"][0] = 0.251
        with self.assertRaises(ValueError):
            cinema_sequence.validate(self.rows, self.actions, "normal")
        self.rows[277]["net"]["drive"][0] = 0.
        self.rows[273]["copy"] = None
        with self.assertRaises(ValueError):
            cinema_sequence.validate(self.rows, self.actions, "normal")
        self.rows[273]["copy"] = 0
        self.rows[0]["net"]["end"] += 1
        with self.assertRaises(ValueError):
            cinema_sequence.validate(self.rows, self.actions, "normal")

    def test_visual_inputs_and_spikes_use_different_windows(self):
        self.rows[272]["net"]["drive"][0] = 77.
        layout = Layout(0, self.meta, self.rows, [])
        self.assertEqual(layout.counts[:2], [0,1])
        self.assertEqual((layout.max_drive,layout.max_feedback), (77.,1))
        with patch("echo.cinema.label") as label:
            layout.panel(0)
            layout.panel(1)
            layout.panel(272)
            labels = [call.args[3] for call in label.call_args_list]
        self.assertIn("600 µs", labels)
        self.assertIn("49,400 µs", labels)
        self.assertIn("50,000 µs", labels)
        self.assertIn("First trial in progress", labels)
        self.assertIn("Encoded visual input", labels)

    def test_english_sequence_results_count_trials(self):
        frames = [Mark(i, i//100-1, -1, i//100-1) for i in range(100,58500,20)]
        with TemporaryDirectory() as work:
            folder = Path(work)
            _, guide = editions(folder, frames, self.rows, self.meta, 10, 1.5)
            srt = (folder/"Guide.en.srt").read_text().replace("\n", " ")
        self.assertIn("Shift gave 26 exact trials out of 26", guide["description"])
        self.assertIn("8 sequences of three or more letters", guide["description"])
        self.assertIn("six chances", srt)
        self.assertIn("Visual inputs arrive 8 ms later", srt)

    def context_run(self):
        self.meta = dict(seed=7611, parent_seed=7201, context=True, layout="normal", threshold=0.25,
                         motor_tau=300, restart_at=320)
        fragments, tests = [], []
        for a,b,x,c,d,e in ("abcdef", "ghijkl", "mnopqr", "stuvwx"):
            fragments.extend([a+x+c,b+x+d,c+e,d+e])
            tests.extend([a+x+c+e,b+x+d+e])
        self.make_rows(fragments, tests, context=True)

    def test_context_prefixes_third_keys_and_exact_trials(self):
        self.context_run()
        scores = cinema_sequence.context_scores(self.rows)
        self.assertEqual(scores[322], (0,0,1,1))
        self.assertEqual(scores[328], (1,1,2,2))
        self.assertEqual(scores[367:369], [(4,4,8,8),(0,0,0,0)])
        self.rows[320]["sent"] = "z"
        self.rows[331]["sent"] = "a"
        self.assertEqual(cinema_sequence.context_scores(self.rows)[331], (0,1,2,2))
        self.assertEqual(cinema_sequence.scores(self.rows)[331], (0,2))
        self.assertIn("3/4 forks, 8/8 correct third keys, 7/8 correct four-letter sequences and 6/8 exact",
                      cinema_sequence.context_report(self.rows[320:368]))

    def test_context_practice_graph_and_time(self):
        self.context_run()
        cinema_sequence.validate(self.rows, self.actions, "normal", True)
        self.rows[322]["net"]["end"] += 1
        with self.assertRaises(ValueError):
            cinema_sequence.validate(self.rows, self.actions, "normal", True)
        self.rows[322]["net"]["end"] -= 1
        self.rows[322]["expected"] = "z"
        with self.assertRaises(ValueError):
            cinema_sequence.validate(self.rows, self.actions, "normal", True)

    def test_context_activity_and_results(self):
        self.context_run()
        layout = Layout(0, self.meta, self.rows, [])
        self.assertEqual(layout.added[:3], [0,2,0])
        with patch("echo.cinema.label") as label:
            layout.panel(2)
            layout.draw(layout.panel(367), Mark(36801,367,-1,367))
            labels = [call.args[3] for call in label.call_args_list]
        for text in ("48,800 µs", "47,600 µs", "Added cells firing", "Added → motor links", "Forks  4/4", "Third  8/8"):
            self.assertIn(text, labels)
        frames = [Mark(i, i//100-1, -1, i//100-1) for i in range(0,41700,20)]
        with TemporaryDirectory() as work:
            folder = Path(work)
            _, guide = editions(folder, frames, self.rows, self.meta, 10, 1.5)
            srt = (folder/"Guide.en.srt").read_text().replace("\n", " ")
        self.assertIn("Which Key Comes Third", guide["title"])
        self.assertIn("Shift gave 4/4 forks", guide["description"])
        self.assertIn("16,384 extra cells", srt)
        self.assertIn("Zoom gave 4/4 forks", guide["description"])
        self.assertIn("300 microseconds", guide["description"])
        self.meta["motor_tau"] = 50
        self.assertIn("50 microseconds", cinema_sequence.description(
            self.meta, dict(shift=self.rows[320:368], zoom=self.rows[368:])))

    def test_repeated_feedback_during_refractory_period(self):
        self.context_run()
        first, repeat, feedback = self.rows[322:325]
        repeat.update(sent=first["sent"], port=first["port"])
        repeat["net"].update(choice=first["port"], drive=first["net"]["drive"])
        self.actions[2*323]["values"] = [first["sent"]]
        feedback["copy"] = first["port"]
        feedback["net"]["spikes"] = []
        cinema_sequence.validate(self.rows, self.actions, "normal", True)
        feedback["net"]["spikes"] = [[feedback["net"]["start"], 1152+first["port"]]]
        with self.assertRaises(ValueError):
            cinema_sequence.validate(self.rows, self.actions, "normal", True)

    def test_scaling_only_in_frozen_tests(self):
        self.context_run()
        self.meta.update(normalize=True, seed=7621)
        layout = Layout(0, self.meta, self.rows, [])
        with patch("echo.cinema.label") as label:
            layout.draw(layout.panel(321), Mark(32250,321,-1,321))
            labels = [str(call.args[3]) for call in label.call_args_list]
        self.assertTrue(any("Frozen" in label and "motors × 1/64" in label for label in labels))
        frames = [Mark(i, i//100-1, -1, i//100-1) for i in range(0,41700,20)]
        with TemporaryDirectory() as work:
            folder = Path(work)
            _, guide = editions(folder, frames, self.rows, self.meta, 10, 1.5)
            srt = (folder/"Guide.en.srt").read_text().replace("\n", " ")
        self.assertIn("Weaker Motor Inputs", guide["title"])
        self.assertIn("Only during the frozen tests", guide["description"])
        self.assertIn("1/64", srt)
        self.assertIn("1/64", " ".join(line for _,_,line in cues([(0, "context_practice")], 30, 1150, True)))


class CommandTests(TestCase):
    def setUp(self):
        self.meta = dict(command=True, context=True, seed=7713, parent_seed=7207, layout="reverse",
                         restart_at=160, hidden=4096, threshold=0.25, motor_tau=300, wiring=91)
        self.actions, self.rows = [], []
        keys = (*KEYS.lower()[::-1], "ret")
        words = ("ls", "pwd", "zq", "vjk")
        pairs = [(a,b) for word in words for a,b in zip(word, (*word[1:],"ret"))]
        start, t = 10_400_001, 0

        def tap(*values, origin="extern"):
            for keys_down in (list(values), []):
                self.actions.append(dict(type="keys", values=keys_down, origin=origin, t=len(self.actions)))

        for chord in (("alt","f2"), ("ctrl","a"), *[(k,) for k in "mousepad"], ("ret",)):
            tap(*chord)
        for phase in ("practice", "home", "usr", "var"):
            practice = phase == "practice"
            if not practice:
                self.actions.append(dict(type="snapshot", values=[cinema_command.SNAPSHOTS[phase]],
                                         origin="extern", t=len(self.actions)))
            for trial, sequence in enumerate(pairs*8 if practice else words*2):
                for slot, sent in enumerate(sequence if practice else (*sequence,"ret",*([None]*(5-len(sequence))))):
                    t = len(self.actions)
                    if practice:
                        tap(sent, origin="demonstration")
                    elif not slot:
                        tap(sent)
                        tap("backspace")
                    if not practice and sent:
                        tap(sent, origin="neuronal")
                    if practice and slot:
                        tap("ctrl","a")
                        tap("backspace")
                    if slot == 5:
                        tap("ctrl","u")
                        tap("ctrl","l")
                    port = keys.index(sent) if sent else None
                    copy = port if practice else self.rows[-1]["port"] if slot else None
                    span = (600,49400)[slot] if practice else 50000
                    spikes = [] if copy is None else [[start,1152+copy]]
                    if practice and slot:
                        spikes.extend([[start+10,1206],[start+10,5301]])
                    net = dict(drive=[int(i == port and not practice) for i in range(27)],
                               edges=[2]*27, choice=None if practice else port, active=[], spikes=spikes,
                               start=start, end=start+span-1, increase=0, decrease=0, movement=0, formed=0,
                               removed=0, neurons=5302, hidden=4096, synapses=12369, context_edges=0, routes=10)
                    self.rows.append(dict(t=t, seen=t+1, port=port, copy=copy, sent=sent, trial=trial,
                                          expected=None if practice else sent, pid=1 if practice else 2,
                                          phase=phase, slot=slot, net=net, system={"cpu": 7}))
                    start += span

    def test_enter_and_last_added_cell(self):
        cinema_command.validate(self.rows, self.actions, "reverse")
        self.assertEqual(cinema_command.physical_keys("reverse")[-2:], ("a","ret"))
        self.assertEqual(cinema_command.physical_keys("normal")[-2:], ("z","ret"))
        layout = Layout(0,self.meta,self.rows,self.actions)
        self.assertEqual(layout.copies[3], 1)
        self.assertEqual(layout.added[:2], [0,2])
        self.assertEqual(layout.scores[207:209], [(8,8),(0,0)])
        with patch("echo.cinema.label") as label:
            layout.panel(3)
            layout.panel(163)
            layout.draw(layout.panel(160), Mark(self.rows[160]["t"],160,self.rows[160]["t"]+1,159))
            captions = [call.args[3] for call in label.call_args_list]
        for name in ("↵", "Copy port   ↵", "Visual input after Enter", "LAB CUE", "LAB RESTORE"):
            self.assertIn(name, captions)
        self.assertNotIn("7.0%", captions)
        self.assertIn("Down ENTER",layout.events)

    def test_rejects_external_enter_and_wrong_snapshot(self):
        enter = next(a for a in self.actions if a["origin"]=="neuronal" and a["values"]==["ret"])
        enter["origin"] = "extern"
        with self.assertRaises(ValueError):
            cinema_command.validate(self.rows,self.actions,"reverse")
        enter["origin"] = "neuronal"
        next(a for a in self.actions if a["type"]=="snapshot")["values"] = ["eSevenVar"]
        with self.assertRaises(ValueError):
            cinema_command.validate(self.rows,self.actions,"reverse")

    def test_sequence_accuracy_is_independent_of_shell_success(self):
        self.rows[163]["net"]["spikes"].append([self.rows[163]["net"]["start"]+8000,7])
        self.assertEqual(cinema_command.enter_feedback(self.rows),
                         dict(submitted=24, windows=24, active=1, sensor_spikes=1))
        self.rows[165]["sent"] = "x"
        self.assertEqual(cinema_sequence.scores(self.rows)[165], (0,1))
        frames = [Mark(r["t"],i,-1,i) for i,r in enumerate(self.rows) for _ in range(10)]
        with TemporaryDirectory() as work:
            folder = Path(work)
            _, guide = editions(folder,frames,self.rows,self.meta,10,1.5)
            srt = (folder/"Guide.en.srt").read_text().replace("\n"," ")
        self.assertIn("Home 7/8, /usr 8/8, /var 8/8", guide["description"])
        self.assertIn("ls 5/6, pwd 6/6, zq 6/6, vjk 6/6", guide["description"])
        self.assertIn("Even a rejected command can match.", srt)
        self.assertIn("Sensor cells fired in 1 of the 24 windows", guide["description"])
        self.assertIn("Mousepad", guide["description"])
        self.assertNotIn("16,384", guide["description"])
