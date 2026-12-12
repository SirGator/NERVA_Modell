import unittest
from unittest.mock import patch, Mock

from . import file_choice as f


class FileChoiceTest(unittest.TestCase):
    def test_matched_design(self):
        plan = f.schedule()
        self.assertEqual(len(plan), 16)
        self.assertEqual(plan, f.schedule())
        self.assertEqual(len(set(plan)), 16)
        for layout in ("normal", "reverse"):
            for condition in ("initial", "learned"):
                texts = [t for a, b, t in plan if (a, b) == (layout, condition)]
                self.assertEqual(len(texts), 4)
                for frame in f.TEMPLATES:
                    x, y = [frame.format(n) for n in f.NOUNS]
                    self.assertEqual(len(x), len(y))
                    for t in (x, y):
                        self.assertIn(t, texts)
                        f.instruction.validate(t)
                        self.assertNotIn("ls", t.lower())
                        self.assertNotIn("pwd", t.lower())

    def test_one_key_per_port(self):
        a, b = map(f.ports, ("normal", "reverse"))
        self.assertEqual(a[-1], "ret")
        self.assertEqual(a[:-1], b[:-1][::-1])
        self.assertEqual(len(set(a)), 27)
        self.assertTrue(all(len(k) == 1 for k in a[:-1]))
        with self.assertRaises(ValueError):
            f.ports("different")

    @patch("time.sleep")
    def test_external_task_presentation(self, _):
        device = Mock()
        text = f.TEMPLATES[0].format(f.NOUNS[0])
        f.show(device, text)
        self.assertEqual([call.args[0] for call in device.tap.call_args_list],
                         [["alt", "tab"], *f.instruction.keypresses(text),
                          ["ctrl", "s"], ["alt", "tab"]])
        device.reset_mock()
        with self.assertRaises(ValueError):
            f.show(device, "Bad\nline")
        device.tap.assert_not_called()


class AuditTest(unittest.TestCase):
    def test_scoring(self):
        from .file_choice_audit import score
        task = f.TEMPLATES[0].format("contents")
        self.assertFalse(score(task, [])["first"])
        self.assertTrue(score(task, ["l", "s", "ret"])["exact"])
        self.assertTrue(score(task, ["p", "w", "d", "ret"])["other"])
        extra = score(task, ["l", "s", "ret", "ret"])
        self.assertTrue(extra["first"])
        self.assertFalse(extra["exact"])

    def test_forbidden_extra_action(self):
        from .file_choice_audit import actions
        plan = [f.schedule()[0]]
        events = []

        def event(t, kind, values, origin="extern"):
            events.append(dict(t=t, type=kind, origin=origin, values=values))

        event(1, "snapshot", ["sentenceReady"])
        for _ in range(2):
            event(1, "keys", ["alt", "tab"])
            event(1, "keys", [])
        for keys in (["alt", "tab"], *f.instruction.keypresses(plan[0][2]), ["ctrl", "s"], ["alt", "tab"]):
            event(3, "keys", keys)
            event(4, "keys", [])
        for i, e in enumerate(events[5:]):
            e["t"] = i+3
        event(200, "handover", [])
        rows = [dict(input_start=2, input_end=190, decided=210, sampled=300, sent=None)]*6
        actions(events, rows, plan)
        event(220, "keys", ["ret"])
        with self.assertRaises(ValueError):
            actions(events, rows, plan)
