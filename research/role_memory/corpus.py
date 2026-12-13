"""Token boundaries are computed before reading annotations, in exactly the same way at inference."""

from dataclasses import dataclass
import re
from unicodedata import normalize

from allocation.corpus import partition, words
from capability_lab.experiment import check

SLOT = re.compile(r"\[(\w+)\s*:\s*([^\]]*?)\]")
WORD = re.compile(r"[^\W_]+")


@dataclass(frozen=True)
class Line:
    key: str
    text: str
    terms: tuple
    offsets: tuple

    def fragment(self, start, end):
        check(0 <= start < end <= len(self.terms), "invalid span")
        return self.text[self.offsets[start][0] : self.offsets[end - 1][1]]

    @property
    def group(self):
        return " ".join(self.terms)


def tokenize(item):
    text = normalize("NFC", item.text)
    matches = list(WORD.finditer(text))
    terms = tuple(m.group().casefold() for m in matches)
    check(terms and list(terms) == words(text), "different tokenization")
    return Line(item.key, text, terms, tuple(m.span() for m in matches))


def annotate(line, annotated):
    terms = []
    roles = []
    pos = 0
    for m in SLOT.finditer(annotated):
        unmarked = annotated[pos : m.start()]
        check("[" not in unmarked and "]" not in unmarked, "broken bracket")
        terms.extend(words(unmarked))
        i = len(terms)
        terms.extend(words(m[2]))
        check(i < len(terms), "empty role")
        roles.append((i, len(terms), m[1]))
        pos = m.end()
    check("[" not in annotated[pos:] and "]" not in annotated[pos:], "broken suffix")
    terms.extend(words(annotated[pos:]))
    check(tuple(terms) == line.terms, "annotation does not match tokens " + line.key)
    return roles


def block(root, part, labels=False):
    items, names, truth = partition(root, part, labels)
    lines = [tokenize(q) for q in items]
    if not labels:
        check(truth is None, "label access")
        return lines, names, None
    import pyarrow.parquet as pq

    t = pq.read_table(root / (part + ".parquet"), columns=["id", "annot_utt"])
    check(t["id"].to_pylist() == [q.key for q in items], "changed rows")
    roles = {q.key: annotate(q, s) for q, s in zip(lines, t["annot_utt"].to_pylist(), strict=True)}
    return lines, names, {k: (truth[k], r) for k, r in roles.items()}


def alphabet(rows):
    return sorted({role for j, spans in rows.values() for _, _, role in spans})


def encode(line, spans, names):
    tags = [0] * len(line.terms)
    last = 0
    for a, b, r in spans:
        check(last <= a < b <= len(tags), "overlap")
        j = 1 + 2 * names.index(r)
        tags[a:b] = [j] + [j + 1] * (b - a - 1)
        last = b
    return tags


def decode(tags, names):
    spans = []
    for i, t in enumerate(tags):
        check(0 <= t <= 2 * len(names), "role index")
        if t == 0:
            continue
        r = names[(t - 1) // 2]
        if t % 2 == 0 and spans and spans[-1][1] == i and spans[-1][2] == r:
            spans[-1] = (spans[-1][0], i + 1, r)
        else:
            spans.append((i, i + 1, r))
    return spans


def predictions(lines, intents, tags, names):
    check(len(lines) == len(intents) == len(tags), "length mismatch")
    output = []
    for q, j, path in zip(lines, intents, tags, strict=True):
        check(len(q.terms) == len(path), "wrong tag count")
        output.append([j, [list(row) for row in decode(path, names)]])
    return output


def complete(lines, answers, gold):
    return sum(
        int(intent == gold[q.key][0] and list(map(tuple, spans)) == gold[q.key][1])
        for q, (intent, spans) in zip(lines, answers, strict=True)
    )
