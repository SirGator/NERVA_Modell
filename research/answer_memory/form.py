"""An explicitly limited check on a proposed answer. No named-entity or year rules."""

from collections import defaultdict
from . import corpus, lessons


def starts(question):
    prefix = [x.casefold() for x in corpus.words(question)[:3]]
    return [" ".join(prefix[:n]) for n in range(1, len(prefix) + 1)]


def numeric(s):
    return int(any(c.isdigit() for c in s))


def counts(rows):
    table = defaultdict(lambda: [0, 0])
    for row in rows:
        corpus.check(row.split == "fit", "learning data only")
        for q, a in zip(row.prompt.questions, row.prompt.evidence, strict=True):
            for prefix in starts(q):
                table[prefix][numeric(a)] += 1
    return {k: v for k, v in table.items() if sum(v) >= 20}


def fit(raw, base):
    return counts(corpus.german(raw, base, "fit") + lessons.samples("fit"))


def possible(q, a, table):
    for prefix in reversed(starts(q)):
        if prefix in table:
            pair = table[prefix]
            return (1 + pair[numeric(a)]) * 10 >= (2 + sum(pair))
    return True
