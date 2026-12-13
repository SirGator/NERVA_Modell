"""Learn utterance and inter-field forms. Generation receives no source sentence."""

from collections import Counter, defaultdict
from functools import lru_cache
import re
from .order import service_name, structure

KINDS = ("pieces", "hybrid")


def profile(s):
    src, service, actions, roles = s
    mode = tuple(sorted(set(r.split(".")[0] for r in roles))) + actions if src == "sgd" else actions
    return src, service_name(service), mode


def anchors(s, path):
    src, domain, mode = profile(s)
    roles = s[-1]
    seq = ["^"] + [roles[i] for i in path] + ["$"]
    for a, b in zip(seq, seq[1:]):
        # A boundary of a sentence and an internal gap never share a table.
        yield src, domain, mode, a, b


def contexts(anchor):
    src, domain, mode, left, right = anchor
    yield anchor
    if src == "sgd":
        yield src, "", mode, left, right
    if left != "^" and right != "$":
        yield src, domain, mode, "*", right
        yield src, domain, mode, left, "*"
        if src == "sgd":
            yield src, "", mode, "*", right
            yield src, "", mode, left, "*"


def normalize(pieces):
    # Keep spacing next to each value, including spaces immediately around punctuation.
    return tuple(re.sub(r"\s+", " ", x) for x in pieces)


def clean(pieces):
    # Reject unreplaced numbers and line breaks in learned text.
    return not any(re.search(r"[\d\r\n]", x) or len(x) > 200 for x in pieces)


def lexical_score(pieces, counts):
    return sum(min(100, counts.get(p, 0)) for p in pieces)


def select(table, base):
    # Exact frequency, then frequent connecting text, then shorter forms.
    def key(x):
        return (-table[x], -lexical_score(x, base), sum(map(len, x)), x)

    best = min(table, key=key)
    return list(best), table[best], sum(table.values())


def learn(rows):
    order = defaultdict(Counter)
    edges = defaultdict(Counter)
    utterances = defaultdict(Counter)
    freq = Counter()
    covered = set()
    seen = set()
    full = 0
    for q in rows:
        t = q["teacher"]
        s = structure(q["frame"])
        src, domain, mode = profile(s)
        key = (src, s[2], s[3])
        seen.add(repr(key))
        if t["order"] is None:
            continue
        path = tuple(t["order"])
        order[key][path] += 1
        if not clean(t["pieces"]):
            continue
        chunks = normalize(t["pieces"])
        full += 1
        freq.update(chunks)
        covered.add(repr((src, s[2], s[3], path, chunks)))
        utterances[src, domain, s[2], s[3], path][chunks] += 1
        if src == "sgd":
            utterances[src, "", s[2], s[3], path][chunks] += 1
        for anchor, x in zip(anchors(s, path), chunks, strict=True):
            for context in contexts(anchor):
                edges[context][(x,)] += 1
    return dict(
        order={repr(k): list(min(c, key=lambda y: (-c[y], y))) for k, c in order.items()},
        edges={repr(k): select(c, freq) for k, c in edges.items()},
        whole={repr(k): select(c, freq) for k, c in utterances.items()},
        trained=sorted(covered),
        seen=sorted(seen),
        usable=full,
    )


def lookup(bank, s, order, kind):
    src, domain, mode = profile(s)
    if kind in ("whole", "hybrid"):
        for d in (domain, ""):
            record = bank["whole"].get(repr((src, d, s[2], s[3], order)))
            if record:
                pieces, hits, total = record
                return dict(origin="whole", pieces=pieces, support=[[hits, total]], levels=[0])
        if kind == "whole":
            return None
    chunks = []
    support = []
    levels = []
    for gap in anchors(s, order):
        for level, k in enumerate(contexts(gap)):
            if (r := bank["edges"].get(repr(k))) is not None:
                (fragment,), hits, total = r
                chunks.append(fragment)
                support.append([hits, total])
                levels.append(level)
                break
        else:
            return None
    return dict(origin="pieces", pieces=chunks, support=support, levels=levels)


def render(values, order, pieces):
    answer = [pieces[0]]
    trace = []
    offset = len(pieces[0])
    for i, chunk in zip(order, pieces[1:], strict=True):
        value = values[i]
        end = offset + len(value)
        trace.append([i, offset, end])
        answer.extend((value, chunk))
        offset = end + len(chunk)
    return "".join(answer), trace


class Speaker:
    def __init__(self, bank):
        self.bank = bank
        self.seen = set(bank["seen"])
        self.trained = set(bank["trained"])
        self.form = lru_cache(maxsize=16384)(self._form)

    def known(self, s):
        return repr((s[0], s[2], s[3])) in self.seen

    def common(self, s):
        return self.bank["order"].get(repr((s[0], s[2], s[3])), list(range(len(s[3]))))

    def _form(self, s, order, kind):
        r = lookup(self.bank, s, order, kind)
        if r:
            r["assembled"] = repr((s[0], s[2], s[3], order, tuple(r["pieces"]))) not in self.trained
        return r

    def say(self, frame, order, kind, details=False):
        result = self.form(structure(frame), tuple(order), kind)
        if result is None:
            return dict(text="", trace=[], origin="absent", assembled=False)
        text, trace = render([v for _, v in frame["slots"]], order, result["pieces"])
        doc = dict(text=text, trace=trace, origin=result["origin"], assembled=result["assembled"])
        if details:
            doc.update(result)
        return doc
