"""Exercise the external teacher without a guest, simulator or live model."""
import json
import unittest
from unittest.mock import patch

from . import tutor as t


def reply(text, **fields):
    data = dict(model=t.MODEL, done=True, done_reason="stop",
                message=dict(role="assistant", content=json.dumps(text)))
    return json.dumps(dict(data, **fields)).encode()


class TeachingTests(unittest.TestCase):
    def test_error_retry_improvement_and_new_difficulty(self):
        teacher = t.Tutor(advance=True)
        steps = [("x", None, "correction", "x"), ("x", "d", "repeat", "x"),
                 ("x", "a", "improvement", "xx"), ("xx", "a", "contrast", "xx"),
                 ("xx", "d", "improvement", "x"), ("x", "a", "challenge", "o"),
                 ("o", "a", "confirm", "oo"), ("oo", "d", "challenge", "<"),
                 ("<", "a", "confirm", ">"), (">", "d", "confirm", "<")]
        for cue, response, kind, following in steps:
            result = teacher.review(cue, response)
            self.assertEqual((result["kind"], result["next_cue"]), (kind, following))
            self.assertEqual(result["retry"], cue if cue == following else None)
            self.assertEqual(result["source"], "environment")
            self.assertEqual(result["text"], result["choices"][0])
            self.assertEqual(len(set(result["choices"])), 3)
            self.assertTrue(all(map(t.safe_text, result["choices"])))
            self.assertEqual(result, json.loads(json.dumps(result)))

    def test_no_hidden_progression_or_shared_history(self):
        teacher = t.Tutor()
        for _ in range(3):
            self.assertEqual(teacher.review("x","a")["next_cue"], "xx")
            self.assertEqual(teacher.review("xx","d")["next_cue"], "x")
        self.assertEqual(teacher.review("xx","a")["kind"], "contrast")
        self.assertEqual(t.Tutor().review("xx","a")["kind"], "correction")
        self.assertEqual(teacher.review("xx","a")["kind"], "repeat")
        # A visible error cancels evidence of readiness for a new shape.
        teacher = t.Tutor(advance=True)
        teacher.review("x","a")
        teacher.review("x",None)
        self.assertEqual(teacher.review("xx","d")["kind"], "confirm")

    def test_cues_replies_and_manual_limits(self):
        for cue, response in [("X","a"), ("xo","a"), ("x",0), ("xx","b"), ("x",""), ([],None)]:
            with self.assertRaises(ValueError):
                t.Tutor().review(cue, response)
        for source in ("external", None, "test"):
            with self.assertRaises(ValueError):
                t.Tutor(source)
        self.assertTrue(t.safe_text("a"*26))
        for entry in ("a"*27, "YES", "é", "abc\n", "a\tb", "try 2", "a;d", "", "  ", "a  d", "\x1b"):
            self.assertFalse(t.safe_text(entry), repr(entry))

    @patch("http.client.HTTPConnection")
    @patch("builtins.input", side_effect=["2", "look at both marks", "a\nret", "7", EOFError()])
    def test_human_menu_manual_and_unsafe_input(self, human, http):
        teacher = t.Tutor("human")
        menu = teacher.review("xx","a")
        self.assertEqual(menu["text"], menu["choices"][1])
        self.assertEqual(menu["selection"], "menu")
        self.assertEqual(menu["choices"], t.Tutor().review("xx","a")["choices"])
        manual = teacher.review("xx",None)
        self.assertEqual((manual["text"],manual["selection"]), ("look at both marks", "manual"))
        for _ in range(3):
            with self.assertRaises(t.TutorError):
                teacher.review("x","a")
        http.assert_not_called()


class LocalTeacherTests(unittest.TestCase):
    def setUp(self):
        self.http = self.enterContext(patch("http.client.HTTPConnection"))
        self.conn = self.http.return_value
        self.response = self.conn.getresponse.return_value.__enter__.return_value
        self.response.status = 200
        self.teacher = t.Tutor("ai",port=19872)

    def test_local_enum_and_visible_only_history(self):
        self.response.read.return_value = reply("look again one mark")
        result = self.teacher.review("x",None)
        self.http.assert_called_once_with("127.0.0.1",19872,timeout=t.TIMEOUT)
        method, path, body, _ = self.conn.request.call_args.args
        self.assertEqual((method,path),("POST","/api/chat"))
        payload = json.loads(body)
        self.assertEqual(payload["model"],"qwen2.5:0.5b")
        self.assertFalse(payload["stream"])
        self.assertEqual(payload["options"]["num_gpu"],0)
        self.assertEqual(payload["format"],dict(type="string",enum=result["choices"]))
        self.assertEqual(result["text"],"look again one mark")
        self.assertEqual(result["selection"],"model")
        self.response.read.assert_called_once_with(t.MAX_REPLY+1)
        self.conn.close.assert_called_once()
        for _ in range(6):
            self.teacher.review("x",None)
        request = json.loads(self.conn.request.call_args.args[2])
        prompt = json.loads(request["messages"][1]["content"])
        self.assertEqual(prompt["visible"],[dict(cue="x",response=None)]*4)
        self.assertEqual(set(prompt),{"visible","choices"})

    def test_refuses_bad_replies_without_advancing_or_changing_source(self):
        text = "one mark matches a"
        message = dict(role="assistant",content=json.dumps(text))
        for raw in [b"{}", b"\xff", b"x"*(t.MAX_REPLY+1), b'{"a":1,"a":2}',
                    reply("an invented sentence"), reply("two marks match d"), reply(None),
                    reply(text, model="other"), reply(text, done=False), reply(text, done_reason="length"),
                    reply(text, message=dict(message,tool_calls=[])),
                    reply(text, message=dict(message,role="user")),
                    reply(text, message=dict(message,content=text))]:
            self.response.read.return_value = raw
            with self.assertRaises(t.TutorError):
                self.teacher.review("x","d")
        self.response.read.return_value = reply(text)
        self.assertEqual(self.teacher.review("x","d")["kind"],"correction")

    def test_no_redirects_or_automatic_fallback(self):
        for port in (None, 0, -1, 65536, True, 19872.0, "19872", "host:80"):
            with self.assertRaises(ValueError):
                t.Tutor("ai",port)
        self.response.status = 302
        with self.assertRaises(t.TutorError):
            self.teacher.review("x",None)
        self.conn.request.assert_called_once()
        self.conn.request.side_effect = TimeoutError()
        with self.assertRaises(t.TutorError):
            self.teacher.review("x",None)
        self.assertEqual(self.conn.close.call_count,2)

class MisleadingTests(unittest.TestCase):
    def test_change_the_claim_only_in_the_control_session(self):
        false = t.Tutor(misleading=True)
        self.assertEqual(false.review("x","a")["text"], "one mark matches d")
        self.assertIn("d for one a for two", false.review("x","a")["choices"])
        self.assertEqual(false.review("xx","d")["text"], "two marks match a")
        self.assertEqual(t.Tutor().review("x","a")["kind"], "confirm")
