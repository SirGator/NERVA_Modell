"""Cross the RGB recall test with the independently audited electrode histories."""

from pathlib import Path
from unittest import TestCase, skipUnless

from sensory_organization.trials import read

from .__main__ import setup
from .memory_demo import METRICS
from .model import executable
from .question_shift import metrics
from .recall_demo import effects, evaluate

RESULTS = Path(__file__).parent / "results/question-shift-estimates.json.gz"


class MatchedRecall(TestCase):
    def test_histories_must_fail_together_and_recover_own_meanings(self):
        x = read(RESULTS)
        for entries in x["starts"].values():
            for profile in ("target", "threshold", "source"):
                for order in ("original", "flip"):
                    a, b = [entries[f"{profile}-{order}-{k}"] for k in ("previous", "opposite")]
                    for mode in a:
                        if not mode.startswith("g"):
                            continue
                        steps = {"96": "initial", "288": "before", mode: "probe"}

                        def unpack(row, stages=steps):
                            def flags(name, mask):
                                return [
                                    bool(mask & 1 << i)
                                    for i in range(9 if name == "transfer" else 18)
                                ]

                            return {
                                label: {
                                    k: {m: flags(m, values[m]) for m in METRICS}
                                    for k, values in row[step].items()
                                }
                                for step, label in stages.items()
                            }

                        compare = effects(unpack(a), unpack(b))
                        for m in METRICS:
                            counted = metrics(a, b, mode, m)
                            for key, summary in compare.items():
                                self.assertEqual(
                                    sum(1 << j for j, v in enumerate(summary[m]) if v), counted[key]
                                )

    def test_cli_and_invalid_questions(self):
        args = setup().parse_args(["recall", "--questions", "fu", "--prediction-shift", "0"])
        self.assertEqual(
            (args.question_memory, args.questions, args.prediction_shift), ("target", "fu", 0)
        )
        for bad in ({"view": "base"}, {"questions": "wg"}):
            with self.assertRaises(ValueError):
                evaluate(executable(), 31301, **bad)

    @skipUnless(executable().is_file(), "build sensory_organization first")
    def test_actual_moving_rgb_questions_preserve_the_strict_return_in_bold(self):
        x = read(RESULTS)["starts"]["31301"]
        actual = evaluate(executable(), 31301, view="bold", motion="111", regional=True)
        self.assertEqual((actual["cases"], actual["untrained_cases"]), (6, 3))
        result = actual["comparisons"]["returned"]
        self.assertEqual([result[k] for k in METRICS], [6, 6, 3])
        self.assertEqual(actual["comparisons"]["both"]["correct"], 0)
        for history, states in actual["histories"].items():
            records = x[f"target-original-{history}"]
            for name, step in (("initial", "96"), ("before", "288"), ("probe", "g0p55")):
                for rule in ("first", "second"):
                    for m in METRICS:
                        width = 3 if m == "transfer" else 6
                        self.assertEqual(
                            states[name][rule][m],
                            (records[step][rule][m] >> (2 * width)).bit_count(),
                        )
