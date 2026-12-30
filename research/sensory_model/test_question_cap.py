"""Cross the native question intervention with independently measured histories."""

from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless

from sensory_organization.foreground import raw
from sensory_organization.temporal import simulate
from sensory_organization.trials import read

from .__main__ import setup
from .memory_demo import METRICS
from .model import FIELD, META, VISUAL, Model, executable, fingerprint, selection
from .question_cap import request, verify
from .question_memory import request as schedule
from .question_recall import designs
from .recall_demo import evaluate, overlap
from .samples import stimulation, teaching
from .thresholds import Shift


class Cap(TestCase):
    def test_cli_and_invalid_requests(self):
        for command in (["predict", "model"], ["recall"]):
            args = setup().parse_args([*command, "--question-cap", "1.3"])
            self.assertEqual(args.question_cap, 1.3)
        for kwargs in ({}, {"selective": True}):
            with self.assertRaises(ValueError):
                request(selection(20, [], [], **kwargs), 1.3)
        job = selection(20, [], [], question_memory="target")
        for value in (False, None, "1.3", float("nan"), float("inf"), -1, 0.006, 65):
            with self.assertRaises(ValueError):
                request(job, value)
        self.assertEqual(request(job, 1.3), job | {"retrieval": {"question": 1.3}})
        self.assertNotIn("retrieval", job)
        with self.assertRaises(ValueError):
            request(request(job, 1.3), 1.3)

    def test_overlap_preserves_the_case_positions(self):
        def measurements(cases):
            return {"returned": {k: cases for k in METRICS}}

        result = overlap(
            measurements([False, False, True, True]), measurements([False, True, False, True])
        )
        for i, k in enumerate(("neither", "cap_only", "shift_only", "shared")):
            self.assertEqual(result[k]["correct"], [i == j for j in range(4)])


@skipUnless(executable().is_file(), "build sensory_organization first")
class ActualProjection(TestCase):
    def test_independent_simulator_and_budget_changes(self):
        job = schedule(31371, 0, designs()["target-original-previous-control"])
        job["lessons"] = job["lessons"][:6]
        job["probes"] = job["probes"][:1]
        job["observe"] = []
        original = simulate(executable(), job)["response"]
        altered = simulate(executable(), request(job, 0.01))["response"]
        details = verify(original, altered, 0.01)
        self.assertGreater(details["changed"], 0)
        self.assertEqual(details["step"], 6)
        for key in ("weight", "original", "motor", "limited", "removed", "changed", "caps"):
            wrong = deepcopy(altered)
            probe = wrong["retrieval"]
            if key == "original":
                wrong["weights"][0][0] = 42
            elif key in ("weight", "motor"):
                probe["weights"][int(key == "motor")][0] = 0
            elif key == "caps":
                probe["caps"]["question"] = 0.00001
            else:
                probe["boundary"][key] += 1
            with self.subTest(key=key), self.assertRaises(ValueError):
                verify(original, wrong, 0.01)

    def test_read_only_probe_and_control_on_a_saved_model_with_timing(self):
        seed = 31371
        img = [stimulation("joint", "gmi", "111", [(0, 0)] * 3)]
        with TemporaryDirectory() as tmp:
            m = Model.fit(
                executable(),
                Path(tmp) / "stored",
                seed,
                teaching(seed, 0),
                [raw("stimuli")["joint", "h"]],
                full_cue=True,
                question_memory="target",
                regional=True,
            )
            files = [m.folder / n for n in (FIELD, META, VISUAL)]
            hashes = list(map(fingerprint, files))
            sample = m.predict(img, timing_test="lead22", show_timing=True)[0]
            for value in (1.3, 64.0):
                r = m.predict(img, timing_test="lead22", show_timing=True, question_cap=value)[0]
                probe = r.pop("probe")
                self.assertEqual(r, sample)
                self.assertEqual(probe["answer"]["timing"], sample["timing"])
                self.assertEqual(probe["step"], 96)
                if value == 64.0:
                    self.assertEqual(probe["changed"], 0)
                    self.assertEqual(probe["answer"], sample)
                else:
                    self.assertGreater(probe["changed"], 0)
            for options in ({"shift": Shift()}, {"timing_probe": "unchanged"}):
                with self.assertRaises(ValueError):
                    m.predict(img, question_cap=1.3, **options)
            self.assertEqual(list(map(fingerprint, files)), hashes)

    def test_rgb_control_and_cap_against_archived_electrodes(self):
        results = read(Path(__file__).parent / "results/question-recall-estimates.json.gz")
        baseline = results["starts"]["31371"]
        z = evaluate(
            executable(), 31371, view="joint", motion="111", regional=True, question_cap=1.3
        )
        for k, r in z["histories"].items():
            for mode, name in (("cap", "q130"), ("before", "control")):
                masks = baseline[f"target-original-{k}-{name}"]["masks"]["288"]
                for phase in ("first", "second"):
                    for field in METRICS:
                        width = 3 if field == "transfer" else 6
                        self.assertEqual(
                            r[mode][phase][field],
                            ((masks[phase][field] >> width) & ((1 << width) - 1)).bit_count(),
                        )
        self.assertEqual(z["cap_comparisons"]["returned"]["correct"], 6)
        for key in METRICS:
            size = 3 if key == "transfer" else 6
            self.assertEqual(sum(r[key] for r in z["overlap"].values()), size)
