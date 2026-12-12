import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from . import partner as p


def wire(obj):
    return (p.encode(obj)+"\n").encode()


def exchange(chunks, min_reply_ms=0):
    channel = Mock()
    channel.recv.side_effect = [*chunks, b""]
    log = []
    p.serve(channel, lambda event, **data: log.append(dict(type=event, **data)), p.MODEL, 19872,
            min_reply_ms)
    replies = [p.decode(c.args[0]) for c in channel.sendall.call_args_list]
    return replies, log


class PartnerTests(unittest.TestCase):
    @patch.object(p, "respond", side_effect=[("Hello", None), (p.REFUSAL, "timeout")])
    @patch("time.sleep")
    @patch("time.monotonic_ns", side_effect=[5_000_000, 205_000_000, 3_000_000_000, 4_301_000_000])
    def test_minimum_reply_delay_never_transmits_timing_fields(self, clock, sleep, reply):
        replies, events = exchange([wire(dict(id=i, text="Hi")) for i in (1, 2)], 1200)
        self.assertEqual(replies, [dict(id=1, text="Hello"), dict(id=2, text=p.REFUSAL)])
        self.assertEqual(events[0]["received"], 5000)
        self.assertEqual(events[1]["ready"], 205000)
        self.assertEqual(events[1]["due"], 1205000)
        self.assertGreater(events[3]["ready"], events[3]["due"])
        sleep.assert_called_once_with(1)

    def test_scaffold_boundary_and_visible_counts(self):
        for text in ("", "a?", "D D", "d"*13, "How many?", "A\n"):
            self.assertEqual(p.scaffold(text), [])
        self.assertIn("2 + 2 = 4", p.scaffold("aADd")[1])
        self.assertIn("= 1.", p.scaffold("aADd")[2])
        self.assertIn("▲ ▲", p.scaffold("aADd")[3])
        self.assertIn("12 + 0 = 12", p.scaffold("a"*12)[1])
        self.assertIn("●", p.scaffold("a")[3])

    @patch("http.client.HTTPConnection")
    def test_constrained_observation_and_free_question(self, http):
        connection = http.return_value
        response = connection.getresponse.return_value.__enter__.return_value
        response.status = 200
        choices = p.scaffold("aadd")
        arithmetic = "Is 1 + 1 = 2 and 2 − 1 = 1?"
        texts = [json.dumps(choices[3]), json.dumps("Four triangles."), arithmetic]
        response.read.side_effect = [wire(dict(done=True, message=dict(role="assistant", content=t)))
                                     for t in texts]
        replies, log = exchange([wire(dict(id=i, text=t))
                                 for i, t in enumerate(["aadd", "aadd", "One plus one?"], 1)])
        self.assertEqual([r["text"] for r in replies], [choices[3], p.REFUSAL, arithmetic])
        posted = [json.loads(c.args[2]) for c in connection.request.call_args_list]
        self.assertEqual(posted[0]["format"], dict(type="string", enum=choices))
        self.assertNotIn("format", posted[-1])
        self.assertEqual(log[0]["choices"], choices)
        self.assertEqual(log[1]["mode"], "external_ad_scaffold")
        self.assertEqual(log[3]["fallback"], "outside_scaffold")
        self.assertEqual(log[-1]["mode"], "free_conversation")

    @patch.object(p, "respond", return_value=("One dot ●.", None))
    def test_fragmented_utf8_and_only_acknowledged_history(self, respond):
        first = wire(dict(id=1, text="a●"))
        cut = first.index("●".encode())+1
        replies, log = exchange([first[:cut], first[cut:]+wire(dict(id=2, text="d")),
                                 b'{"shown":2}\n{"shown":2}\n{"shown":10}\n',
                                 wire(dict(id=3, text="AD"))])
        self.assertEqual(replies, [dict(id=i, text="One dot ●.") for i in (1, 2, 3)])
        self.assertEqual([r["id"] for r in log if r["type"] == "shown"], [2])
        self.assertEqual(len(respond.call_args_list[1].args[2]), 2)
        self.assertEqual(respond.call_args.args[2], [
            dict(role="system", content=p.SYSTEM), dict(role="user", content="d"),
            dict(role="assistant", content="One dot ●."), dict(role="user", content="AD")])

    @patch.object(p, "respond", return_value=("Two.", None))
    def test_history_is_bounded(self, respond):
        exchange([wire(dict(id=i, text="d"))+wire(dict(shown=i)) for i in range(1, 20)])
        self.assertEqual(len(respond.call_args.args[2]), 2*p.HISTORY+2)

    @patch.object(p, "respond", return_value=("One.", None))
    def test_invalid_messages_and_resync(self, respond):
        bad = [b'{"id":1,"id":2,"text":"a"}\n', b"\xff\n", b"[]\n",
               wire(dict(id=True, text="a")), wire(dict(id=0, text="d")),
               wire(dict(id=1, text="a", tool="run")), wire(dict(id=2, text="a\n")),
               wire(dict(id=3, text="a"*241)), wire(dict(id=4, text=" "))]
        valid = wire(dict(id=5, text="▲"*240))
        replies, log = exchange([*bad, b"x"*p.MAX_LINE, b"xxx", b"y\n"+valid, valid,
                                 b"truncated", TimeoutError(), b"continued\n", b"no LF"])
        self.assertEqual(replies, [dict(id=5, text="One.")])
        respond.assert_called_once()
        self.assertEqual(sum(r["type"] == "invalid" for r in log), len(bad)+4)

    @patch("http.client.HTTPConnection")
    def test_bounded_cpu_chat_no_redirect_or_tools(self, http):
        connection = http.return_value
        response = connection.getresponse.return_value.__enter__.return_value
        response.status = 200
        msg = dict(role="assistant", content="Two triangles ▲ ▲.")
        response.read.return_value = wire(dict(done=True, message=msg))
        self.assertEqual(p.respond(p.MODEL, 19872, []), (msg["content"], None))
        http.assert_called_once_with("127.0.0.1", 19872, timeout=p.TIMEOUT)
        method, path, body, _ = connection.request.call_args.args
        self.assertEqual((method, path), ("POST", "/api/chat"))
        payload = json.loads(body)
        self.assertEqual(set(payload), {"model", "stream", "messages", "options"})
        self.assertFalse(payload["stream"])
        self.assertEqual(payload["options"]["num_gpu"], 0)
        self.assertEqual(payload["options"]["seed"], p.SEED)
        response.read.assert_called_once_with(p.MAX_RESPONSE+1)
        for status in (302, 404):
            response.status = status
            self.assertEqual(p.respond(p.MODEL, 19872, []), (p.REFUSAL, f"http_{status}"))
        self.assertEqual(connection.request.call_count, 3)
        response.status = 200
        for bad in [b"{}", b"x"*(p.MAX_RESPONSE+1), wire(dict(done=True, message=dict(msg, tool_calls=[]))),
                    *(wire(dict(done=True, message=dict(msg, content=s)))
                      for s in ("<b>one</b>", "Press D.", "a"*241, "two\nlines"))]:
            response.read.return_value = bad
            self.assertEqual(p.respond(p.MODEL, 19872, [])[0], p.REFUSAL)
        connection.request.side_effect = TimeoutError()
        self.assertEqual(p.respond(p.MODEL, 19872, []), (p.REFUSAL, "timeout"))

    @patch("socket.socket")
    @patch.object(p, "respond", return_value=(p.REFUSAL, "http_404"))
    def test_private_exclusive_timestamped_log(self, respond, sock):
        channel = sock.return_value.__enter__.return_value
        channel.recv.side_effect = [b'{"id":1,"text":"a"}\n{"shown":1}\n', b""]
        with tempfile.TemporaryDirectory() as work:
            path = Path(work)/"chat.jsonl"
            p.run("partner.sock", path)
            rows = list(map(json.loads, path.read_text().splitlines()))
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            self.assertEqual([r["type"] for r in rows], ["start", "request", "reply", "shown", "stop"])
            self.assertEqual(rows[2]["fallback"], "http_404")
            self.assertEqual(rows, sorted(rows, key=lambda x: x["t"]))
            channel.sendall.assert_called_once_with(wire(dict(id=1, text=p.REFUSAL)))
            with self.assertRaises(FileExistsError):
                p.run("partner.sock", path)
            with self.assertRaises(ValueError):
                p.run("partner.sock", path, model="test:cloud")
