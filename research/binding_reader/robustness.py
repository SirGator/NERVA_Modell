"""Post-hoc sensitivity to tokenization, article weights and single-article deletions."""

import argparse
from collections import Counter, defaultdict
from pathlib import Path
import re
from statistics import mean
import string
import unicodedata

from . import data
from .data import check, read, write


def tokens(text, alternative):
    if alternative:
        s = unicodedata.normalize("NFC", text).casefold()
        return "".join(" " if unicodedata.category(c).startswith("P") else c for c in s).split()
    s = "".join(c for c in text.lower() if c not in string.punctuation)
    return re.sub(r"\b(?:a|an|the)\b", " ", s).split()


def f1(candidate, reference, alternative):
    a = tokens(candidate, alternative)
    b = tokens(reference, alternative)
    common = (Counter(a) & Counter(b)).total()
    return (2 * common / (len(a) + len(b))) if common else 0.0


def review(path, kind, records):
    rows = data.examples(path, kind, True)
    result = {}
    for alternative in (False, True):
        count = len(rows)
        scores = {}
        for name in ("paired", "additive"):
            values = []
            for row, entry in zip(rows, records[name], strict=True):
                check(row.key == entry["key"], "id mismatch")
                s = max(f1(entry["answer"], label, alternative) for label, _ in row.targets)
                if not alternative:
                    check(abs(s - entry["f1"]) < 1e-14, "score differs")
                values.append(s)
            scores[name] = values
        avgs = {k: mean(v) for k, v in scores.items()}
        by_group = defaultdict(list)
        for row, x, y in zip(rows, scores["paired"], scores["additive"], strict=True):
            by_group[row.group].append(x - y)
        total = sum(sum(v) for v in by_group.values())
        without = [(total - sum(v)) / (count - len(v)) for v in by_group.values()]
        result["alternative" if alternative else "standard"] = dict(
            **avgs,
            delta=total / count,
            macro=mean(mean(v) for v in by_group.values()),
            range_without_one=[min(without), max(without)],
        )
    return result


def compare(config, cases, out):
    paths = {k: Path(v) for k, v in read(config).items()}
    records = read(cases)
    report = {
        k: review(paths["german"] if k == "test" else paths[k], k, records[k])
        for k in ("xquad", "test", "mlqa")
    }
    write(out, report)
    print(report)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("config", "cases", "out"):
        p.add_argument(name, type=Path)
    compare(**vars(p.parse_args()))
