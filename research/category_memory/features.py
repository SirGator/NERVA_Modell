"""An extended lexical view and a matched set of category channels."""

from collections import Counter, defaultdict
from allocation.corpus import draw
from capability_lab.experiment import check, read, signature
from corroboration.evaluate import read as load

SHUFFLES = (17011, 17012, 17013)
READERS = ("wide", "learned", *(str(i) for i in SHUFFLES))
WIDTH = 150_000
ADDED = 36_000


def dictionary(root):
    bank = read(root / "words.json.gz")
    check(signature(bank) == load(root / "groups.json")["dictionary"], "different groups")
    return bank


def shuffled(bank, mode):
    check(mode in READERS, "unknown population")
    if mode == "wide":
        return {}
    original = bank["groups"]
    if mode == "learned":
        return original
    rows = defaultdict(list)
    for w in sorted(original):
        rows[bank["counts"][w]].append(w)
    result = {}
    for words in rows.values():
        assignment = sorted(words, key=lambda w: draw(w, int(mode)))
        for src, dst in zip(words, assignment, strict=True):
            result[dst] = original[src]

    def profile(groups):
        return Counter((bank["counts"][w], *pair) for w, pair in groups.items())

    check(profile(result) == profile(original), "frequency mismatch")
    return result


def code(w):
    if w.isdecimal():
        return "d"
    if not w.isalnum():
        return "s"
    if w.isupper():
        return "U"
    if w.istitle():
        return "T"
    return "a" if w.isalpha() else "m"


def lexical(q, c, counts):
    n = len(q.terms)
    forms = [code(q.text[a:b]) for a, b in q.offsets]
    freqs = [min(8, max(1, counts.get(w, 0)).bit_length()) for w in q.terms]
    terms = [w if counts.get(w, 0) > 1 else None for w in q.terms]

    def near(seq, i):
        return seq[i] if 0 <= i < n else "#"

    for i, w in enumerate(q.terms):
        current = terms[i]
        left, right = near(terms, i - 1), near(terms, i + 1)
        p = forms[i]
        f = freqs[i]
        shape = (near(forms, i - 1), p, near(forms, i + 1))
        freq = (near(freqs, i - 1), f, near(freqs, i + 1))
        features = {
            ("bias",),
            ("len", min(len(w), 14)),
            ("form", p),
            ("shape", *shape),
            ("freq", f),
            ("freqs", *freq),
            ("co", p, f),
            ("B", left, current),
            ("F", current, right),
            ("between", left, right),
            ("triple", left, current, right),
            ("last", min(n - 1 - i, 5)),
            ("first", min(i, 5)),
            ("border", i == 0, p),
            ("end", i == n - 1, p),
            ("Iform", c, p),
            ("Ifreq", c, f),
            ("Ishape", c, *shape),
            ("Iseq", c, *freq),
            ("Iend", c, min(n - 1 - i, 3)),
            ("Istart", c, min(i, 3)),
            ("If", c, left, right),
            ("Lform", left, p),
            ("Rform", p, right),
            ("Lf", left, f),
            ("Rf", f, right),
            ("pairform", *shape[:2]),
            ("postform", *shape[1:]),
        }
        for j in range(4):
            features.add(("intent", j, c))
            features.add(("exact", j, current))
        for k in range(1, 6):
            if k < len(w):
                features.update([("prefix", w[:k]), ("suffix", w[-k:])])
        for j in (-4, -3, -2, -1, 0, 1, 2, 3, 4):
            x = near(terms, i + j)
            if j:
                features.add(("word", j, x))
            if abs(j) <= 2:
                features.update(
                    [
                        ("type", j, c, x),
                        ("ending", j, c, x[-3:] if x else None),
                        ("neighbour", j, near(forms, i + j), near(freqs, i + j)),
                    ]
                )
            if abs(j) == 1:
                features.update(
                    [
                        ("close", j, x),
                        ("tail", j, x[-3:] if x else None),
                        ("pair", j, c, current, x),
                        ("mark", j, near(forms, i + j), p, c),
                    ]
                )
        yield sorted(map(repr, features))


def categorical(q, c, groups):
    seq = [groups.get(w, (-1, -1)) for w in q.terms]
    return channels(seq, c)


def channels(seq, c):
    for i, pair in enumerate(seq):
        features = set()
        for k, x in enumerate(pair):

            def at(j):
                return seq[j][k] if 0 <= j < len(seq) else -2

            a, b, d, e = at(i - 2), at(i - 1), at(i + 1), at(i + 2)
            for j, v in enumerate((a, b, x, d, e)):
                features.add((k, "near", j, v))
                if 1 <= j <= 3:
                    features.add((k, "typed", j, c, v))
            features.update(
                [
                    (k, "prev", b, x),
                    (k, "next", x, d),
                    (k, "gap", b, d),
                    (k, "left", a, b),
                    (k, "right", d, e),
                    (k, "cc", c, b, x),
                    (k, "cd", c, x, d),
                    (k, "triple", b, x, d),
                ]
            )
        yield ["C" + repr(t) for t in sorted(features)]


def transitions(m):
    return [[f"T{j}:{k}" for j in range(8)] for k in range(m + 1)]


def vocab(rows, limit):
    hist = Counter(f for row in rows for f in row)
    keys = sorted(hist, key=lambda x: (-hist[x], x))
    return sorted(keys[:limit])


def encode(rows, vocabulary):
    index = {k: i for i, k in enumerate(vocabulary)}
    return [sorted(index[f] for f in row if f in index) for row in rows]


def active(q, c, counts, groups):
    words = lexical(q, c, counts)
    if not groups:
        return list(words)
    return [x + y for x, y in zip(words, categorical(q, c, groups), strict=True)]
