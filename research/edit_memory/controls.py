"""Separate learned representation from the choice of a supervised linear rule."""

import argparse
from collections import defaultdict
from pathlib import Path
import numpy as np

from passage_memory import corpus as c
from document_memory import corpus as files
from . import activation, evaluate, fit, native


class Characters:
    def __init__(self, keys):
        self.keys = keys
        self.slots = {k: i for i, k in enumerate(keys)}
        c.check(len(self.slots) == len(keys) >= 2, "duplicate or missing key")
        pairs = sorted(self.slots.items())
        self.indices = [i for _, i in pairs]
        self.lengths = np.zeros(len(keys), dtype=np.int64)
        postings = defaultdict(list)
        for i, (k, _) in enumerate(pairs):
            surface = activation.surface(k)[2]
            self.lengths[i] = surface.total()
            for word, count in surface.items():
                postings[word].append((i, count))
        self.postings = {word: np.asarray(p, dtype=np.int64).T for word, p in postings.items()}

    def query(self, q, verify=False):
        tokens = activation.surface(q)[2]
        shared = np.zeros(len(self.keys), dtype=np.int64)
        for word, value in tokens.items():
            entry = self.postings.get(word)
            if entry is not None:
                addr, counts = entry
                shared[addr] += np.minimum(counts, value)
        scores = 2 * shared / (tokens.total() + self.lengths)
        first = int(np.argmax(scores))
        best = float(scores[first])
        scores[first] = -1
        second = float(np.max(scores))
        i = self.indices[first]
        k = self.keys[i]
        if verify:
            check = sorted(
                [
                    (-activation.overlap(tokens, activation.surface(key)[2])[2], key)
                    for key in self.keys
                ]
            )
            c.check(check[0] == (-best, k) and check[1][0] == -second, "incorrect lexical ordering")
        x = activation.packet(q, k, best, second, best, second)
        return dict(hybrid=i, exact=self.slots.get(q), lex=round(activation.DOT * best), x=x)


def lexical(folder, split):
    data = files.read(folder / (split + "-inputs.json"))
    words = files.read(folder / "keys.json")
    keys = [words[i] for i, _ in data["lessons"] + files.read(folder / "extra.json")]
    bank = Characters(keys)
    return [bank.query(words[i], j < 3) for j, i in enumerate(data["queries"])]


def ridge_predict(events, weights):
    matrix = np.asarray([e["x"] for e in events], dtype=np.float64) / 256
    return np.rint((matrix @ weights) * activation.DOT).astype(np.int64).tolist()


def ridge_fit(events, labels, dev, gold):
    prepared = fit.training(events, labels)
    x = np.asarray(prepared["inputs"], dtype=np.float64) / 256
    y = 2 * np.asarray(prepared["targets"], dtype=np.float64) - 1
    penalty = np.eye(x.shape[1])
    penalty[0, 0] = 0
    options = []
    for factor in [0.01, 0.1, 1.0, 10.0]:
        w = np.linalg.solve(x.T @ x + factor * penalty, x.T @ y)
        validation = [dict(e, ridge=s) for e, s in zip(dev, ridge_predict(dev, w), strict=True)]
        options.append(
            dict(alpha=factor, weights=w.tolist(), **fit.select(validation, gold, "ridge"))
        )
    return max(options, key=lambda e: e["utility"])


def train(study, out):
    d = study / "data"
    labels, gold = [files.read(d / (split + "-labels.json")) for split in ("fit", "dev")]
    fit_rows, dev_rows = [
        files.read(study / "gate" / (split + ".json"))["events"] for split in ("fit", "dev")
    ]
    ridge = ridge_fit(fit_rows, labels, dev_rows, gold)
    train_char, dev_char = [lexical(d, split) for split in ("fit", "dev")]
    binary = study / "model/edit_read"
    candidates = native.request(binary, kind="fit", **fit.training(train_char, labels))
    for model in candidates:
        values = native.score(binary, [e["x"] for e in dev_char], model["weights"])
        rows = [dict(e, cell=s) for e, s in zip(dev_char, values, strict=True)]
        model.update(fit.select(rows, gold, "cell"))
    learned = max(candidates, key=lambda r: r["utility"])
    rules = dict(
        ridge=ridge,
        lex=fit.select(dev_char, gold, "lex"),
        cell=learned,
        char_ridge=ridge_fit(train_char, labels, dev_char, gold),
    )
    files.write(out, rules)
    for name, value in rules.items():
        print(name, value.get("alpha", value.get("epoch")), value["utility"], flush=True)


def infer(study, model, out):
    rules = files.read(model)
    raw = files.read(study / "blind/large.json")["events"]
    prior = files.read(study / "blind/large-answers.json")
    gate = files.read(study / "model/gate.json")["rules"]["learned"]
    char = lexical(study / "data", "test")
    baseline = ridge_predict(raw, rules["ridge"]["weights"])
    lexical_baseline = ridge_predict(char, rules["char_ridge"]["weights"])
    cell = native.score(study / "model/edit_read", [e["x"] for e in char], rules["cell"]["weights"])
    output = []
    for e, old, k, v, u, t in zip(raw, prior, char, baseline, lexical_baseline, cell, strict=True):
        check = sum(x * w for x, w in zip(e["x"], gate["weights"], strict=True))
        c.check(
            check == old["potential"] and e["exact"] == k["exact"], "inconsistent potential or key"
        )
        vals = dict(ridge=v, lex=k["lex"], cell=t, char_ridge=u)
        row = dict(learned=old["choices"]["learned"])
        for name, value in vals.items():
            winner = e["hybrid"] if name == "ridge" else k["hybrid"]
            row[name] = (
                e["exact"]
                if e["exact"] is not None
                else (winner if value >= rules[name]["cut"] else None)
            )
        output.append(row)
    files.write(out, output)


def assess(study, decisions, out):
    answers = files.read(decisions)
    gold = files.read(study / "data/test-labels.json")
    prompts = files.read(study / "data/test-inputs.json")["queries"]
    groups = [None] * 551
    rows = list(zip(answers, gold, prompts, strict=True))
    for row, (idx, kind), key in rows:
        if kind == "unrelated":
            groups[idx] = key
        if kind in ("same", "self"):
            c.check(all(v == idx for v in row.values()), "missing exact decision")
    c.check(len(set(groups)) == 500 and None not in groups, "wrong grouping")
    table = {}
    original = files.read(study / "results/large.json")["methods"]["learned"]
    for name in ("learned", "ridge", "lex", "cell", "char_ridge"):
        cases = {
            (idx, k): row[name] == idx if k == "changed" else row[name] is None
            for row, (idx, k), _ in rows
            if k in evaluate.TRANSFER
        }
        value, samples = evaluate.summary(groups, cases)
        if name == "learned":
            c.check(value == original["utility"], "different reference")
            base = samples
        counts = [
            sum(int(v) for (_, kind), v in cases.items() if kind == k) for k in evaluate.TRANSFER
        ]
        table[name] = dict(
            utility=value,
            counts=counts,
            delta=value - original["utility"],
            interval=evaluate.interval(samples - base),
        )
        print(name, round(value, 6), counts, flush=True)
    files.write(out, dict(n=len(answers), scores=table))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    subs = p.add_subparsers(dest="action", required=True)
    for fn, fields in (
        (train, "study out"),
        (infer, "study model out"),
        (assess, "study decisions out"),
    ):
        s = subs.add_parser(fn.__name__)
        for field in fields.split():
            s.add_argument(field, type=Path)
    opt = vars(p.parse_args())
    {f.__name__: f for f in (train, infer, assess)}[opt.pop("action")](**opt)
