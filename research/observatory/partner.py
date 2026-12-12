"""Text-only external conversation partner on a dedicated local serial socket.

The local HTTP client uses a fixed loopback address, no redirects and no
proxy settings. Only visible turns acknowledged by the guest become history.
For short A/D strings the host constructs true observations and the language
model selects one. This external teaching aid is logged with its choices.
The host log records send completion and display acknowledgement separately.
"""
import argparse
from collections import deque
import http.client
import json
import os
from pathlib import Path
import re
import signal
import socket
import sys
import time

MODEL = "qwen2.5:0.5b"
TEACHING = ("dialogue", "demo", "correct", "combined", "conflict", "human")
SEED = 61
HISTORY = 4
MAX_LINE = 4096
MAX_RESPONSE = 32768
TIMEOUT = 30
REFUSAL = "I cannot answer that right now."
SYSTEM = """You are an external English conversation partner for an early learner.
The screen shows two static examples
A a    1    ●     one
D d    2    ▲ ▲    two
Respond to the visible learner text and prior conversation only. Notice letters,
patterns and counts. Offer a simple visual observation or a short question.
Use one short line of plain English. No markup, commands, key instructions,
tools, scores or hidden hints. Never solve a test, task or assignment.
Decline requests for solutions. Do not claim to see any other screen content."""


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate key")
    return result


def decode(raw):
    obj = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
    if not isinstance(obj, dict):
        raise ValueError("expected an object")
    return obj


def visible(text):
    return isinstance(text, str) and 0 < len(text) <= 240 and text.isprintable() and bool(text.strip())


def scaffold(text):
    """Only the current visible text and the two static example rows are available here."""
    if not re.fullmatch(r"[AaDd]{1,12}", text):
        return []
    letters = text.upper()
    n, a, d = len(text), letters.count("A"), letters.count("D")
    switches = sum(x != y for x, y in zip(letters, letters[1:]))
    row = "A has one dot ●." if letters[-1] == "A" else "D has two triangles ▲ ▲."
    return [
        f"I see {text}. That is {n} {'letter' if n == 1 else 'letters'}.",
        f"Counting A and D gives {a} and {d}. {a} + {d} = {n}.",
        f"Switches between A and D = {switches}. What pattern do you notice?",
        f"I see {text}. {row} What else do you see?",
    ]


def lesson(teaching, text, acknowledged, index):
    """Public posts only. Return a description for the observer and visible options.

    The non-contingent examples depend only on the number of submitted posts.
    Never infer a score or pass a teacher action to the neural process.
    """
    if teaching == "human":
        return "human", []
    if teaching == "dialogue" or not re.fullmatch("[adAD]{4}", text):
        return "dialogue", scaffold(text)
    if teaching == "demo" or teaching == "combined" and index <= 4:
        examples = (
            "Example. A ●  D ▲. One of each. Equal.",
            "Example. A ●●  D ▲. More A. Unequal.",
            "Example. A ●  D ▲▲. More D. Unequal.",
            "Example. A ●●●  D ▲▲▲. Three of each. Equal.",
        )
        example = examples[(index-1) % len(examples)]
        return "demo", [example] if teaching == "demo" else [example, example+" Compare."]

    a = text.lower().count("a")
    picture = f"A {'●'*a or '0'}  D {'▲'*(4-a) or '0'}."
    # False label, intact counts and original post. A separate experimental
    # arm switches back to truthful observations after eight submissions.
    inverse = teaching == "conflict" and index <= 8
    equal = (a == 2) != inverse
    label = "Equal." if equal else "Unequal."
    previous = [s.lower().count("a") for s in acknowledged[-2:]]
    if inverse:
        stage, question = "contradiction", "Do you agree?"
    elif teaching == "conflict" and index == 9:
        stage, question = "revision", "Check my earlier claims."
    elif equal and previous and previous[-1] == 2:
        stage, question = "vary", "Another order with equal groups?"
    elif not equal and previous and previous[-1] != 2:
        stage = "repeat"
        question = ("More A." if a > 2 else "More D.") + " Compare with ● = ▲."
    else:
        stage, question = "compare", "Can both groups be equal again?" if equal else "Can both groups be equal?"
    return stage, [f"{picture} {label} {question}", f"{label} {picture} {question}"]


def human_reply(text):
    """A local instructor sees only the submitted characters on their terminal."""
    print(f"Visible post {text!r}. Give a short explanation, no commands or solutions.",
          file=sys.stderr, flush=True)
    while True:
        value = sys.stdin.readline()
        if not value:
            return REFUSAL, "teacher_offline"
        value = value.strip()
        if visible(value) and len(value) <= 221 and not re.search(
                r"\b(?:press|type|execute|click|enter|run|command|solution)\b", value, re.I):
            return "Human teacher. "+value, None
        print("Use up to 221 printable characters, no motor instructions.", file=sys.stderr, flush=True)


def respond(model, port, messages, *, options=None):
    payload = dict(model=model, messages=messages, stream=False,
                   options=dict(seed=SEED, num_gpu=0, temperature=0, num_predict=64,
                                num_ctx=2048, num_thread=2))
    choices = options if options is not None else (scaffold(messages[-1]["content"]) if messages else [])
    if choices:
        prompt = (SYSTEM + "\nSelect one of these observations as a JSON string. "
                  "Try a different aspect from recent replies.\n" + encode(choices))
        payload["messages"] = [dict(role="system", content=prompt),
                               *(m for m in messages if m["role"] != "system")]
        payload["format"] = dict(type="string", enum=choices)
    body = encode(payload).encode()
    client = http.client.HTTPConnection("127.0.0.1", port, timeout=TIMEOUT)
    try:
        client.request("POST", "/api/chat", body, {"Content-Type": "application/json"})
        with client.getresponse() as response:
            if response.status != 200:
                return REFUSAL, f"http_{response.status}"
            raw = response.read(MAX_RESPONSE+1)
        if len(raw) > MAX_RESPONSE:
            return REFUSAL, "oversize"
        data = decode(raw)
        msg = data.get("message")
        if (data.get("done") is not True or not isinstance(msg, dict)
                or set(msg) != {"role", "content"} or msg["role"] != "assistant"):
            return REFUSAL, "invalid_response"
        text = msg["content"]
        if choices:
            if not isinstance(text, str):
                return REFUSAL, "outside_scaffold"
            try:
                text = json.loads(text)
            except ValueError:
                return REFUSAL, "outside_scaffold"
            if text not in choices:
                return REFUSAL, "outside_scaffold"
        if (not visible(text) or not re.fullmatch(r"""[a-zA-Z0-9 .,!?'":()●▲+=−×÷-]+""", text)
                or re.search(r"\b(?:press|type|execute|click|enter|run|command|solution)\b", text, re.I)):
            return REFUSAL, "non_plain_response"
        return text.strip(), None
    except TimeoutError:
        return REFUSAL, "timeout"
    except (ValueError, RecursionError, http.client.HTTPException, OSError):
        return REFUSAL, "unavailable"
    finally:
        client.close()


def lines(channel, log):
    """Bound the buffer even if a peer never sends a newline."""
    buf = b""
    dropping = False
    while True:
        try:
            chunk = channel.recv(MAX_LINE)
        except TimeoutError:
            if buf:
                log("invalid", reason="partial_timeout")
                buf, dropping = b"", True
            continue
        if not chunk:
            if buf:
                log("invalid", reason="unterminated")
            return
        buf += chunk
        while b"\n" in buf:
            raw, buf = buf.split(b"\n", 1)
            if dropping:
                dropping = False
            elif len(raw) > MAX_LINE:
                log("invalid", reason="oversize")
            else:
                yield raw
        if len(buf) > MAX_LINE or dropping:
            if not dropping:
                log("invalid", reason="oversize")
            buf, dropping = b"", True


def serve(channel, log, model, port, min_reply_ms=0, teaching="dialogue"):
    last = 0
    index = 0
    history = deque(maxlen=HISTORY)
    for raw in lines(channel, log):
        try:
            obj = decode(raw)
        except (ValueError, RecursionError):
            log("invalid", reason="json")
            continue
        kind = set(obj)
        n = obj.get("id", obj.get("shown"))
        if type(n) is not int or not 0 < n < 2**63:
            log("invalid", reason="id")
            continue
        if kind == {"shown"}:
            turn = next((t for t in history if t["id"] == n), None)
            if turn is None or turn["shown"]:
                log("invalid", reason="unexpected_ack", id=n)
            else:
                turn["shown"] = True
                log("shown", id=n)
            continue
        if kind != {"id", "text"} or n <= last or not visible(obj["text"]):
            log("invalid", reason="request", id=n)
            continue
        last = n
        index += 1
        text = obj["text"]
        prior = [t["messages"][0]["content"] for t in history if t["shown"]]
        stage, choices = lesson(teaching, text, prior, index)
        mode = "external_ad_scaffold" if choices else "free_conversation"
        received = time.monotonic_ns() // 1000
        log("request", id=n, text=text, mode=mode, choices=choices, received=received, stage=stage)
        messages = [dict(role="system", content=SYSTEM)]
        for t in history:
            if t["shown"]:
                messages.extend(t["messages"])
        user = dict(role="user", content=text)
        if teaching == "demo":
            reply, reason = (choices[0], None) if stage == "demo" else (REFUSAL, "unexpected_post")
        elif teaching == "human":
            reply, reason = human_reply(text)
        else:
            reply, reason = respond(model, port, [*messages, user], options=choices)
        ready = time.monotonic_ns() // 1000
        # Wall clock only. The bridge has no access to the observation loop.
        due = received + min_reply_ms * 1000
        if ready < due:
            time.sleep((due - ready) / 1e6)
        outgoing = dict(id=n, text=reply)
        channel.sendall((encode(outgoing)+"\n").encode())
        log("reply", **outgoing, mode=mode, fallback=reason, ready=ready, due=due)
        history.append(dict(id=n, shown=False, messages=[user, dict(role="assistant", content=reply)]))


def run(path, destination, model=MODEL, port=11434, min_reply_ms=0, teaching="dialogue"):
    if teaching not in TEACHING or teaching == "human" and not sys.stdin.isatty():
        raise ValueError("use a supported teaching mode and a local terminal for human replies")
    if type(min_reply_ms) is not int or not 0 <= min_reply_ms <= 2000:
        raise ValueError("expected a reply delay of 0 to 2000 ms")
    if (not 1 <= port <= 65535 or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.:-]{0,95}", model)
            or "cloud" in model.lower()):
        raise ValueError("expected a local model name and loopback port")
    fd = os.open(destination, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8", buffering=1) as stream:
        def log(event, **fields):
            print(encode(dict(t=time.monotonic_ns()//1000, type=event, **fields)), file=stream)

        log("start", model=model, port=port, seed=SEED, num_gpu=0, history=HISTORY,
            min_reply_ms=min_reply_ms, teaching=teaching)
        try:
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as channel:
                channel.settimeout(TIMEOUT)
                channel.connect(str(path))
                serve(channel, log, model, port, min_reply_ms, teaching)
        finally:
            log("stop")


def stop(signum, frame):
    raise SystemExit(0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("socket", type=Path)
    parser.add_argument("log", type=Path)
    parser.add_argument("--model", default=MODEL)
    parser.add_argument("--port", type=int, default=11434)
    parser.add_argument("--min-reply-ms", type=int, default=0)
    parser.add_argument("--teaching", choices=TEACHING, default="dialogue")
    args = parser.parse_args()
    signal.signal(signal.SIGTERM, stop)
    run(args.socket, args.log, args.model, args.port, args.min_reply_ms, args.teaching)
