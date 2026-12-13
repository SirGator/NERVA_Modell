"""Evaluate the two predictors on one identical fixed sample."""

import argparse
from collections import Counter
from pathlib import Path
import re
from capability_lab.experiment import check, signature
from corroboration.evaluate import write, read as load
from response_memory.reference import DIGEST
from .pairs import sample
from .reader import Reader
from .reference import OPTIONS, verify


def surface(text):
    return re.findall(r"\w+|[^\s\w]", text.casefold())


def compare(text, answer):
    a = surface(text)
    b = surface(answer)
    overlap = sum((Counter(a) & Counter(b)).values())
    return dict(raw=text == answer, match=a == b, f1=2 * overlap / max(1, len(a) + len(b)))


def scores(rows):
    results = {}
    for name, i, j, step in (("single", 0, 96, 1), ("pair", 96, 160, 2), ("changes", 160, 288, 4)):
        subset = rows[i:j]
        blocks = [all(r["match"] for r in rows[k : k + step]) for k in range(i, j, step)]
        results[name] = dict(
            n=j - i,
            raw=sum(r["raw"] for r in subset),
            exact=sum(r["match"] for r in subset),
            f1=sum(r["f1"] for r in subset) / len(subset),
            blocks=len(blocks),
            complete=sum(blocks),
        )
    results["six"] = sum(
        all(r["match"] for r in rows[96 + 2 * k : 98 + 2 * k] + rows[160 + 4 * k : 164 + 4 * k])
        for k in range(32)
    )
    return results


def run(binary, data, groups, loc, model, policy, external, out):
    inputs = sample(data)
    x = [q for q, _, _ in inputs]
    reader = Reader(binary, loc, groups, model, policy)
    answers = [" ".join(q["answer"]) for q in reader.read(x)]
    setting = load(external / "settings.json")
    check(
        setting["items"] == signature(x)
        and setting["options"] == OPTIONS
        and setting["digest"] == DIGEST,
        "changed control",
    )
    other = [verify(item, load(external / f"{i:04d}.json")) for i, item in enumerate(x)]
    check(other == load(external / "qwen.json"), "logged model output mismatch")
    truth = [" ".join(q["tokens"][a:b]) for q, _, (a, b) in inputs]
    rates = {}
    by_system = {}
    for k, res in (("nerva", answers), ("qwen", other)):
        by_system[k] = [compare(t, y) for t, y in zip(res, truth, strict=True)]
        rates[k] = scores(by_system[k])
        print(k, rates[k], flush=True)
    rates["pairing"] = dict(
        Counter(
            str(int(a["match"])) + str(int(b["match"]))
            for a, b in zip(by_system["nerva"][:96], by_system["qwen"][:96], strict=True)
        )
    )
    write(out / "compare.json", rates)
    write(out / "responses.json", dict(truth=truth, nerva=answers, qwen=other))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "data", "groups", "loc", "model", "policy", "external", "out"):
        p.add_argument(name, type=Path)
    run(**vars(p.parse_args()))
