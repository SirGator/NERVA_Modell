"""Evaluate the matched form contrasts directly from per-case sets."""

from unittest import TestCase

from . import audit_question_forms as audit
from .practice_difference import form_effects
from .question_forms import PAIRS, SEEDS, decisions, designs, summarize


class MatchedForms(TestCase):
    def test_exact_coverage_and_different_margin_denominators(self):
        plans = designs()
        self.assertEqual(set(plans), audit.NAMES)
        for k, s in plans.items():
            pair, order, arm = k.split("-")
            self.assertEqual(s["question_pairs"], {"start": 31480, "pairs": [pair]})
            self.assertEqual(s["flip"], order == "flip")
            self.assertEqual(s["spacing"], -int(arm[3:]))
        values = {str(n): {p: 0 for p in PAIRS} for n in SEEDS}
        for n in SEEDS[:9]:
            values[str(n)].update(kn=5, ab=12)
        for delta, kn, pooled in [(0, True, True), (-1, True, True), (-2, False, False)]:
            values[str(SEEDS[0])]["kn"] = 5 + delta
            result = decisions(values)
            self.assertEqual(result, audit.decisions(values))
            self.assertEqual(result["kn_vs_oq"]["passed"], kn)
            self.assertEqual(result["pooled"]["passed"], pooled)
        values[str(SEEDS[0])].update(kn=0, ab=0)
        values[str(SEEDS[1])].update(kn=20, ab=22)
        result = decisions(values)
        self.assertEqual(result, audit.decisions(values))
        self.assertFalse(any(v["passed"] for v in result.values()))

    def test_tally_checks_the_initially_shared_state(self):
        starts = {}
        for i, n in enumerate(SEEDS):
            rows = {}
            for name in audit.NAMES:
                a = (i % 2) + int(name.endswith("old96"))
                old = {"correct": 3, "internal": 3, "transfer": 1}
                other = old | {"correct": a}
                same = {"first": old, "second": old}
                rows[name] = {
                    "masks": {"96": same, "192": same, "384": {"first": old, "second": other}}
                }
            starts[str(n)] = rows
        x = summarize(starts)
        self.assertEqual((x["totals"], x["difference"]), audit.recount(starts))
        self.assertEqual(x["totals"]["all"]["old1"]["joint"], 84)
        totals = dict(form_effects(x | {"starts": starts}))["all"]
        self.assertEqual(totals["gained_new"], x["totals"]["all"]["old96"]["unique"])
        self.assertEqual(totals["lost_new"], x["totals"]["all"]["old1"]["unique"])
        self.assertEqual(totals["lost_old"], 0)
        self.assertEqual(totals["gained_old"], 0)
        bad = starts[str(SEEDS[0])]["oq-flip-old1"]["masks"]
        bad["96"] = {"first": {"correct": 0}}
        with self.assertRaises(ValueError):
            summarize(starts)
