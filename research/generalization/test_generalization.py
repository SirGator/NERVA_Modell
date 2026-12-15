"""Small deterministic tests without a VM or archived data."""
from pathlib import Path
import tempfile
import unittest

from . import audit, course, debian, optics


class MeasurementTests(unittest.TestCase):
    def test_collapsed_or_silent_representations_are_never_correct(self):
        for code in ([0., 0.], [1., 1.]):
            bank = {(v, c): code for v in debian.VIEWS for c in debian.ALPHABET}
            self.assertFalse(any(row["correct"] for row in optics.score("test", bank)))

    def test_gallery_matches_are_external_and_unique(self):
        bank = {(v, c): [float(c == other) for other in debian.ALPHABET]
                for v in debian.VIEWS for c in debian.ALPHABET}
        results = list(optics.score("test", bank))
        self.assertEqual(len(results), 8 * 36)
        self.assertTrue(all(r["correct"] for r in results))
        self.assertEqual(sum(r["seen"] for r in results), 8 * 18)

    def test_full_screen_and_execution_are_both_required(self):
        trial = dict(cue="q", fault="v", disrupted=True, sent=["l", "v", "backspace", "s", "ret"],
                     start="blank", final="list", reference=["blank", "list"], blocked=False,
                     decisions=[dict(key=None)])
        self.assertTrue(audit.criterion(trial)["passed"])
        for change in (dict(final="wrong"), dict(start="other"), dict(blocked=True), dict(disrupted=False),
                       dict(sent=["l", "s", "ret"]), dict(sent=["l", "v", "s", "ret"]),
                       dict(decisions=[dict(key="s")])):
            self.assertFalse(audit.criterion({**trial, **change})["passed"])

    def test_omission_changes_delivery_but_does_not_change_the_proposal(self):
        log = dict(decisions=[dict(key=k) for k in ("l", "s", "s", None)],
                   frames=[("a", "b"), ("b", "b"), ("b", "c")], start="a", final="c",
                   fault="omit", sent=["l", "s"], disrupted=True, blocked=False)
        self.assertEqual(audit.deliveries(log), [("neuronal", "l"), ("neuronal", "s")])
        log["sent"].append("s")
        with self.assertRaises(ValueError):
            audit.deliveries(log)

    def test_order_and_trailing_text_are_preserved(self):
        self.assertEqual(audit.commands(["l", "s", "ret", "p", "w", "d", "ret", "v"]),
                         (["ls", "pwd"], "v"))
        with self.assertRaises(ValueError):
            course.edited("ls", "alt")

    def test_protected_guest_and_unrelated_branches_are_rejected(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work) / "generalisation-test"
            folder.mkdir()
            debian.require_branch(folder)
            (folder / "nerva-state.json").touch()
            for other in (folder, folder.parent):
                with self.assertRaises(ValueError):
                    debian.require_branch(other)


if __name__ == "__main__":
    unittest.main()
