"""An explicitly post-hoc rendering experiment. Never edit a cited source range."""

from collections import Counter, defaultdict
from binding_reader import data
from . import corpus, encode


def collect(rows):
    counts = defaultdict(Counter)
    for r in rows:
        data.check(r.split == "fit", "training plans only")
        for t in corpus.plan(r)[1:]:
            if t not in corpus.SLOTS and t.isalpha():
                counts[t.casefold()][t] += 1
    out = {}
    for token, c in counts.items():
        w, n = c.most_common(1)[0]
        if n >= 3 and 10 * n >= 9 * c.total():
            out[token] = w
    return out


def train(raw, base):
    rows, _, info = encode.material(raw, base)
    return collect(rows[: info["real"] + info["synthetic"]])


def apply(result, table):
    original = result["sentence"]
    parts = []
    cursor = 0
    count = 0
    for p in result["pieces"]:
        i, j = p["start"], p["end"]
        data.check(cursor <= i < j <= len(original), "overlapping words")
        token = original[i:j]
        new = token
        if i and p["kind"] >= 3:
            candidate = table.get(token.casefold(), token)
            if len(candidate) == len(token) and candidate.casefold() == token.casefold():
                new = candidate
        parts.extend([original[cursor:i], new])
        count += int(new != token)
        cursor = j
    text = "".join([*parts, original[cursor:]])
    data.check(len(original) == len(text), "changed offsets")
    return text, count
