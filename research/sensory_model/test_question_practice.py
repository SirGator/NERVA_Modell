"""Cross the seven new questions and the reference at matching starts and histories."""

from collections import Counter
from unittest import TestCase

from sensory_organization.temporal import mask
from sensory_organization.trials import NOVEL, TRAIN, digest

from . import audit_question_practice as audit
from .cohort import records
from .question_inputs import measurement, question_pair
from .question_memory import request
from .question_practice import PAIRS, SEEDS, designs, summary


class Practice(TestCase):
    def test_questions_rotate_independently_of_order_and_use_exact_native_addresses(self):
        plans = designs()
        self.assertEqual(set(plans), audit.NAMES)
        self.assertEqual(PAIRS, audit.PAIRS)
        self.assertEqual(SEEDS, list(audit.SEEDS))
        books = audit.banks(records(audit.ROOT / "glyph-field.jsonl.xz"))
        for k, spec in plans.items():
            group, order, _ = k.split("-")
            seen = Counter()
            for n in SEEDS:
                pair = question_pair(n, spec)
                seen[pair] += 1
                bank = audit.lookup(n, group, books)
                signals, _ = measurement("legacy", spec["flip"], pair)
                self.assertEqual(
                    [mask(b) for _, b in signals.values()],
                    [
                        bank[v, q]
                        for v in TRAIN + NOVEL
                        for q in ("gw" if order == "flip" else "wg")
                    ],
                )
            self.assertEqual(seen, {"uf": 28} if group == "uf" else {pair: 4 for pair in PAIRS})

    def test_same_last_stimulus_and_feedback_even_after_reordering(self):
        plans = designs()
        for n in SEEDS[:7]:

            def examples(mode, seed=n):
                return request(seed, 0, plans["novel-flip-" + mode])["lessons"]

            a, b, c = map(examples, ["old1", "old96", "new96"])
            self.assertEqual(a[:192], b[:192])
            self.assertEqual(a[-1], b[-1])
            self.assertNotEqual(c[-1], b[-1])
            self.assertEqual(c[:288], examples("short"))
            self.assertEqual(Counter(map(digest, a)), Counter(map(digest, b)))
            self.assertEqual(Counter(map(digest, c)), Counter(map(digest, b)))

    def test_equal_joint_count_does_not_hide_changed_cases(self):
        rows = {}

        def item(mask):
            sample = {k: mask for k in ("internal", "transfer", "correct")}
            return {"first": sample, "second": sample}

        for k in designs():
            end = "288" if k.endswith("short") else "384"
            rows[k] = {
                "masks": {
                    "96": item(15),
                    "192": item(13),
                    end: item(11 if k.endswith("old96") else 7),
                }
            }
        values = {"31400": rows}
        result = summary(values)
        self.assertEqual(audit.summarize(values), (result["totals"], result["difference"]))
        row = result["totals"]["novel"]["long"]
        self.assertEqual((row["gained"], row["lost"]), (2, 2))
        self.assertEqual(result["difference"]["31400"]["novel"]["long"], 0)
        rows["novel-original-old96"]["masks"]["192"] = item(14)
        with self.assertRaises(ValueError):
            summary(values)
