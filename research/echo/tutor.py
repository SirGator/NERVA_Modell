"""External teacher for practice only. Instantiate no Tutor during an independent test.

review() consumes a visible cue and the observed physical reply. Only the returned
text is an explanation for display. The proposed next cue is a separate exercise.
Everything else is for the host log. This module has no guest or learner interface.
"""
from collections import deque
import http.client
import json
import re


MODEL = "qwen2.5:0.5b"
TIMEOUT = 30
MAX_REPLY = 16384
LESSONS = (("x", "xx"), ("o", "oo"), ("<", ">"))
ANSWERS = {cue: key for pair in LESSONS for cue, key in zip(pair, "ad")}
SYSTEM = (
    "Choose one short English explanation for a learner. Use only the visible cues "
    "and replies. A missing reply means the learner was silent. Choose a useful "
    "contrast if the same mistake recurs. Reply with exactly one of the offered "
    "sentences as a JSON string."
)


class TutorError(RuntimeError):
    """No usable explanation. Do not silently substitute a different teacher."""


def safe_text(text):
    return (isinstance(text, str) and 1 <= len(text) <= 26
            and re.fullmatch(r"[a-z]+(?: [a-z]+)*", text) is not None)


def _unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate key")
    return obj


def _model_choice(port, visible, choices):
    # No configurable host, redirect handling, proxy environment or model download.
    prompt = json.dumps(dict(visible=visible, choices=choices))
    data = dict(model=MODEL, stream=False, format=dict(type="string", enum=choices),
                messages=[dict(role="system", content=SYSTEM), dict(role="user", content=prompt)],
                options=dict(seed=61, temperature=0, num_predict=32, num_ctx=1024, num_thread=2, num_gpu=0))
    client = http.client.HTTPConnection("127.0.0.1", port, timeout=TIMEOUT)
    try:
        client.request("POST", "/api/chat", json.dumps(data).encode(), {"Content-Type": "application/json"})
        with client.getresponse() as response:
            if response.status != 200:
                raise TutorError(f"Local teacher returned HTTP {response.status}")
            raw = response.read(MAX_REPLY+1)
        if len(raw) > MAX_REPLY:
            raise TutorError("Oversized teacher reply")
        obj = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique)
        if (not isinstance(obj, dict) or obj.get("model") != MODEL or obj.get("done") is not True
                or obj.get("done_reason", "stop") != "stop"):
            raise TutorError("Unexpected model or incomplete generation")
        msg = obj.get("message")
        if (not isinstance(msg, dict) or set(msg) != {"role", "content"}
                or msg["role"] != "assistant" or not isinstance(msg["content"], str)):
            raise TutorError("Unexpected teacher message")
        # Return the local sentence, never a free form model response.
        index = choices.index(json.loads(msg["content"]))
        return choices[index]
    except (ValueError, RecursionError, OSError, http.client.HTTPException) as exc:
        raise TutorError("No valid local teacher selection") from exc
    finally:
        client.close()


def _human_choice(cue, response, choices):
    menu = "\n".join(f"{i}. {choice}" for i, choice in enumerate(choices, 1))
    try:
        entry = input(f"Cue {cue}   Reply {response or '(silent)'}\n{menu}\n"
                      "Choose a number or write up to 26 lowercase letters and spaces\n> ")
    except EOFError as exc:
        raise TutorError("No human explanation provided") from exc
    for i, text in enumerate(choices, 1):
        if entry == str(i):
            return text, "menu"
    if not safe_text(entry):
        raise TutorError("Invalid manual explanation")
    return entry, "manual"


def _explanations(kind, cue, following, answers):
    key = answers[cue]
    directions = cue in LESSONS[-1]
    description = ("left" if cue == "<" else "right") if directions else (
        "one mark" if len(cue) == 1 else "two marks")
    match = "match" if description == "two marks" else "matches"
    rule = f"{description} {match} {key}"
    contrast = (f"{answers['<']} for left {answers['>']} for right" if directions
                else f"{answers['x']} for one {answers['xx']} for two")
    hint = f"try {key} for {description}"
    if kind == "correction":
        return [rule, f"look again {description}", hint]
    if kind == "repeat":
        return [hint, contrast, f"look again {description}"]
    if kind == "contrast":
        return [contrast, rule, hint]
    if kind == "improvement":
        return [f"better {rule}", f"yes {rule}", "you got it this time"]
    if kind == "challenge":
        change = "a direction" if following in LESSONS[-1] else "a new shape"
        return [f"right now try {change}", f"good try {change}", f"yes {rule}"]
    other = {">": "right", "<": "left"}.get(following, "one" if len(following) == 1 else "two")
    return [f"yes {rule}", f"good now try {other}", f"correct {description}"]


class Tutor:
    """One external teacher per practice session. No state is shared between sessions."""

    def __init__(self, source="environment", port=None, *, advance=False, misleading=False):
        if source not in ("environment", "human", "ai") or type(advance) is not bool:
            raise ValueError("Unknown teacher or invalid progression option")
        if source == "ai" and (type(port) is not int or not 1 <= port <= 65535):
            raise ValueError("Specify the dedicated local Ollama port")
        if type(misleading) is not bool:
            raise ValueError("Invalid control condition")
        self.answers = {k: ("d" if v == "a" else "a") if misleading else v for k,v in ANSWERS.items()}
        self.source = source
        self.port = port
        self.advance = advance
        self._last = {}
        self._recent = deque(maxlen=3)

    def _plan(self, cue, response):
        level = next(i for i, pair in enumerate(LESSONS) if cue in pair)
        other = next(k for k in LESSONS[level] if k != cue)
        missed = cue in self._last and self._last[cue] != self.answers[cue]
        if response != self.answers[cue]:
            if missed:
                return "repeat", cue
            if response and self._last.get(other) == response:
                return "contrast", cue
            return "correction", cue
        if missed:
            return "improvement", other
        if self.advance and self._last.get(other) == self.answers[other] and level+1 < len(LESSONS):
            return "challenge", LESSONS[level+1][0]
        return "confirm", other

    def review(self, cue, response):
        if not isinstance(cue, str) or cue not in ANSWERS or response not in ("a", "d", None):
            raise ValueError("Expected a visible exercise and a, d or silence")
        kind, following = self._plan(cue, response)
        choices = _explanations(kind, cue, following, self.answers)
        if not all(map(safe_text, choices)):
            raise TutorError("Invalid exercise text")
        turn = dict(cue=cue, response=response)
        if self.source == "ai":
            text = _model_choice(self.port, [*self._recent, turn], choices)
            selection = "model"
        elif self.source == "human":
            text, selection = _human_choice(cue, response, choices)
        else:
            text, selection = choices[0], "rule"
        self._last[cue] = response
        self._recent.append(turn)
        return dict(text=text, kind=kind, source=self.source, choices=choices, selection=selection,
                    model=MODEL if self.source == "ai" else None,
                    retry=cue if response != self.answers[cue] else None, next_cue=following)
