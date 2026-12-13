"""Cross-corpus exclusions and paired comparisons on the fixed control samples."""

import argparse
from collections import Counter
from math import comb
from pathlib import Path
from capability_lab.experiment import read, signature, check
from corroboration.evaluate import write, read as load
from .open_data import table, key, answer
from .corpus import source, verify
from .pairs import inputs, labels, sample
from .reference import open_sample, verify as verify_reference
from .compare import compare


def overlaps(bank, gs, archive, root):
    verify(bank, "bank")
    verify(gs, "gs")
    forbidden = set()
    bank_test = set()
    for part in ("train", "dev", "test", "gs"):
        keys = {key(item["sentenceTokens"]) for item in source(gs if part == "gs" else bank, part)}
        if part == "test":
            bank_test = keys
        forbidden.update(keys)
    index = {k: key(s.split()) for k, s in table(archive, "wiki-sentences")}
    report = {}
    for part in ("train", "dev", "test"):
        all_groups = set()
        seen_test = set()
        rows = Counter()
        for row in table(archive, part):
            group = index[row[0]]
            all_groups.add(group)
            if answer(row) is None:
                continue
            rows["eligible"] += 1
            if group in bank_test:
                seen_test.add(group)
                rows["also_in_bank_test"] += 1
            if group not in forbidden:
                rows["kept"] += 1
        data = inputs(root / "free", part)
        check(
            len(data) == rows["kept"] and all(q["group"] not in forbidden for q in data), "overlap"
        )
        report[part] = dict(**rows, shared_groups=len(seen_test))
        forbidden.update(all_groups)
    return report


def paired(a, b):
    counts = Counter((x, y) for x, y in zip(a, b, strict=True))
    plus = counts[True, False]
    minus = counts[False, True]
    n = plus + minus
    tail = sum(comb(n, k) for k in range(min(plus, minus) + 1))
    return dict(
        n=len(a),
        both=counts[True, True],
        neither=counts[False, False],
        nerva_only=plus,
        qwen_only=minus,
        exact_two_sided=min(1.0, 2 * tail / 2**n),
    )


def control(root, other, free):
    if free:
        data = root / "free"
        q = open_sample(data)
        y = labels(data, "test", "targets")
        info = read(root / "transfer/test_all.json.gz")
        guesses = info["pred"][load(root / "transfer/policy.json")["choice"]]
        check(info["nets"] == load(root / "transfer/policy.json")["nets"], "wrong QAMR reader")
    else:
        data = root / "data"
        q = [r for r, _, _ in sample(data)[:96]]
        y = labels(data, "test", "targets")
        mode = load(root / "policy/policy.json")["choice"]
        info = read(root / mode / "test_answers.json.gz")
        guesses = [r["span"] for r in info["auto"]]
        check(info["net"] == load(root / "policy/policy.json")["nets"][mode], "wrong bank reader")
    rows = inputs(data, "test")
    check(
        info["digest"] == signature(rows) and len({r["group"] for r in q}) == 96, "sample mismatch"
    )
    index = {r["key"]: j for j, r in enumerate(rows)}
    a = []
    b = []
    for i, r in enumerate(q):
        j = index[r["key"]]
        gold = " ".join(r["tokens"][slice(*y[j])])
        text = " ".join(r["tokens"][slice(*guesses[j])])
        reference = verify_reference(r, load(other / f"{i:04d}.json"))
        a.append(compare(text, gold)["match"])
        b.append(compare(reference, gold)["match"])
    return paired(a, b)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("bank", "gs", "archive", "root", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("--references", nargs=2, type=Path)
    opt = p.parse_args()
    result = dict(overlap=overlaps(opt.bank, opt.gs, opt.archive, opt.root))
    if opt.references:
        result.update(
            bank=control(opt.root, opt.references[0], False),
            free=control(opt.root, opt.references[1], True),
        )
    print(result)
    write(opt.out / "audit.json", result)
