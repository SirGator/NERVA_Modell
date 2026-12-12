"""Teaching roles have exactly one visible text channel, including on failure."""
from io import StringIO
from itertools import product
from unittest import TestCase
from unittest.mock import patch, Mock

from . import partner as p
from .test_partner import wire


def dialog(teaching, posts):
    channel = Mock()
    channel.recv.side_effect = [wire(dict(id=i, text=text))+wire(dict(shown=i))
                                for i, text in enumerate(posts, 1)] + [b""]
    events = []
    p.serve(channel, lambda event, **data: events.append(dict(type=event, **data)),
            p.MODEL, 19872, teaching=teaching)
    return [p.decode(c.args[0]) for c in channel.sendall.call_args_list], events


class VisibleTeaching(TestCase):
    def test_graphic_truth_and_explicit_inversion(self):
        for word in map("".join, product("ad", repeat=4)):
            for mode, turn in [("correct", 1), ("conflict", 8), ("conflict", 9)]:
                phase, responses = p.lesson(mode, word, [], turn)
                for text in responses:
                    self.assertTrue(p.visible(text))
                    self.assertEqual(text.count("●"), word.count("a"))
                    self.assertEqual(text.count("▲"), word.count("d"))
                    self.assertEqual("Equal." in text, (word.count("a") == 2) != (turn == 8))
                    self.assertNotIn(word, text.lower())
                if mode == "conflict":
                    self.assertEqual(phase, "contradiction" if turn == 8 else "revision")

    def test_external_adaptation_and_combination(self):
        self.assertEqual(p.lesson("correct", "ddad", [], 1)[0], "compare")
        self.assertEqual(p.lesson("correct", "ddad", ["aaad"], 2)[0], "repeat")
        self.assertEqual(p.lesson("correct", "dada", ["daad"], 2)[0], "vary")
        self.assertEqual(p.lesson("combined", "dddd", [], 4)[0], "demo")
        self.assertEqual(p.lesson("combined", "dddd", [], 5)[0], "compare")

    @patch.object(p, "respond", side_effect=AssertionError)
    def test_environment_demo_ignores_characters(self, _):
        left, events = dialog("demo", ["aaaa"] * 8)
        right, _ = dialog("demo", ["ddad", "adad"] * 4)
        self.assertEqual(left, right)
        self.assertEqual(len(set(r["text"] for r in left)), 4)
        self.assertEqual(len(events), 24)

    @patch.object(p, "respond", side_effect=AssertionError)
    def test_human_replies_once_with_plain_visible_text(self, _):
        with patch("sys.stdin", StringIO("press D\nTry comparing the groups.\n")), patch("sys.stderr", StringIO()):
            replies, log = dialog("human", ["dad", "dd"])
        self.assertEqual(replies, [dict(id=1, text="Human teacher. Try comparing the groups."),
                                   dict(id=2, text=p.REFUSAL)])
        self.assertEqual(log[-2]["fallback"], "teacher_offline")

    def test_timing_and_lesson_metadata_stay_in_host_log(self):
        with patch.object(p, "respond", side_effect=lambda *a, options: (options[-1], None)):
            replies, events = dialog("correct", ["dddd", "aaad", "dada", "daad"])
        self.assertEqual([r["stage"] for r in events[::3]], ["compare","repeat","compare","vary"])
        for request, reply in zip(events[::3], replies, strict=True):
            self.assertEqual(set(reply), {"id","text"})
            self.assertIn(reply["text"], request["choices"])
