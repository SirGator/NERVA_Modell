"""Verify what the native graph sees separately from what the scorer knows."""

from collections import Counter
from itertools import product
from unittest import TestCase

from sensory_organization import temporal
from sensory_organization.trials import NOVEL, TRAIN, bank, digest, targets

from .coupled_inputs import build
from .regulation import regulated


class CoupledInputs(TestCase):
    def test_native_training_and_physical_addresses(self):
        for seed in (33000, 33001):
            job, labels = build(seed)
            self.assertEqual(
                set(job),
                {"seed", "timed_visual", "lessons", "outputs", "senses", "exposure", "probes"},
            )
            reference = temporal.build(seed, seed % 2, regulated())
            for key in ("seed", "timed_visual", "lessons"):
                self.assertEqual(job[key], reference[key])
            self.assertEqual(job["outputs"], targets(seed, 0)[:2])
            self.assertEqual(list(map(len, job["senses"])), [16, 16])
            self.assertEqual(sorted(i for group in job["senses"] for i in group), list(range(32)))
            self.assertEqual((job, labels), build(seed))
        self.assertNotEqual(build(33000)[0]["senses"], build(33001)[0]["senses"])

    def test_exposure_is_shuffled_but_exactly_balanced(self):
        images = bank("still")
        expected = Counter()
        for v, order, question, context in product(TRAIN, ("im", "mi"), "wg", "cx"):
            expected[
                digest(
                    {
                        "cue": images["base", question],
                        "frames": [
                            {"at": 2400, "cue": images[v, order[0]]},
                            {"at": 3600, "cue": images[v, order[1]]},
                        ],
                        "context": images[v, context],
                        "state": context == "x",
                    }
                )
            ] += 2
        a, b = [build(seed)[0]["exposure"] for seed in (33000, 33001)]
        self.assertNotEqual(a, b)
        for exposure in (a, b):
            self.assertEqual(len(exposure), 48)
            self.assertEqual(Counter(map(digest, exposure)), expected)
            self.assertTrue(all(type(row["state"]) is bool for row in exposure))

    def test_no_labels_and_only_unrequested_picture_in_absent_probes(self):
        images = bank("still")
        for seed, questions in ((33000, "wg"), (33001, "gw")):
            job, labels = build(seed)
            expected = product(
                ("clean", "weak", "late", "absent"), NOVEL, range(2), range(2), range(2)
            )
            masks = {}
            for probe, label, (kind, v, order, q, state) in zip(
                job["probes"], labels, expected, strict=True
            ):
                letters = ("im", "mi")[order]
                chosen = questions.index("wg"[q])
                goal = "im".index(letters[chosen]) if kind != "absent" else None
                self.assertEqual(
                    label,
                    {
                        "kind": kind,
                        "view": v,
                        "order": order,
                        "query": q,
                        "state": state,
                        "target": goal,
                    },
                )
                self.assertIs(type(label["state"]), int)
                self.assertEqual(set(probe), {"cue", "frames", "context"})
                self.assertEqual(probe["cue"], images["base", "wg"[q]])
                self.assertEqual(probe["context"], images[v, "cx"[state]])
                slots = [1 - chosen] if kind == "absent" else [0, 1]
                for frame, slot in zip(probe["frames"], slots, strict=True):
                    self.assertEqual(set(frame), {"at", "cue"})
                    self.assertEqual(
                        frame["at"], (2400, 3600)[slot] + (150 if kind == "late" else 0)
                    )
                    img = v, letters[slot]
                    if kind == "weak":
                        active = set(frame["cue"])
                        self.assertEqual(len(active), 18)
                        self.assertLess(active, set(images[img]))
                        self.assertEqual(masks.setdefault(img, active), active)
                    else:
                        self.assertEqual(frame["cue"], images[img])
            self.assertEqual(len(masks), 6)

    def test_transfer_changes_only_question_pixels_in_probes(self):
        for seed in (33000, 33001):
            old, labels = build(seed)
            new, other = build(seed, transfer=True)
            self.assertEqual(labels, other)
            for before, after, label in zip(
                old.pop("probes"), new.pop("probes"), labels, strict=True
            ):
                key = label["view"], "wg"[label["query"]]
                self.assertNotEqual(before["cue"], after["cue"])
                self.assertEqual(before | {"cue": bank("still")[key]}, after)
            self.assertEqual(old, new)
