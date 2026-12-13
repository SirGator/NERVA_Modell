"""Diagnose repeated bias and ask for human reports only as needed."""

import argparse
from pathlib import Path
from capability_lab.experiment import check, read, save
from .pairs import pairs, groups, fold, votes
from .synapses import probe, learn, advantage
from .field import channel, surface, join
from .evaluate import write, summarize, read as load
from .panel import dialogue, order, orientation


def consult(binary, keys, available, weights, answer, fetch):
    # The reader is always first. Every measured contrast is at most 1.
    w = [[1, 0], [0, 1]] + weights
    choices = {k: [0] + [1 + j for j in available[k]] for k in keys}
    trace = {k: [] for k in keys}

    def access(k, j):
        if j == 0:
            check(answer[k] in (0, 1), "reader abstained")
            return answer[k]
        trace[k].append(j - 1)
        return fetch(k, j - 1)

    results = dialogue(binary, keys, choices, w, access)
    for k in keys:
        r = results[k]
        check(r["top"] == answer[k] and r["requests"] == 1 + len(trace[k]), "reader position")
    return results, trace


def run(binary, root, source, field, panel, out):
    inputs = pairs(root)
    scores = load(source / "probabilities.json")["outputs"]
    gold_free = votes(root)
    group = groups(inputs)
    panels = read(panel / "panel.json.gz")
    previous = load(field / "decisions.json")["predictions"]
    previous["ask_one"] = load(panel / "decisions.json")["predictions"]["ask_one"]
    answers = dict(previous)
    reader = {r.key: channel(scores[r.key]) for r in inputs}
    lexical = {r.key: surface(r.text, r.hypothesis) for r in inputs}
    variants = dict(lexical=lexical, combined={k: join(reader[k], lexical[k]) for k in group})
    costs = {}
    saved = []
    for f in range(5):
        old = panels[f]
        train = sorted(k for k in group if fold(group[k]) != f)
        test = sorted(set(group) - set(train))
        check(test == old["keys"], "fold mismatch")
        lessons = [[[[0, 1]], x] for k in train for _, x in gold_free[k]]
        (rate,) = learn(binary, [(1, lessons)])
        (observed,) = probe(binary, [(rate["weights"], [[[0, 1]]])])
        bias = advantage(observed["volts"][0])
        entry = dict(rate=rate, bias=bias, keys=test, corrections={}, taken={})
        for name, codes in variants.items():
            n = len(codes[test[0]])
            margins = [previous[name][k] for k in test]
            fit = [[codes[k], x] for k in train for _, x in gold_free[k]]
            (state,) = learn(binary, [(7 if name == "lexical" else 27, fit)])
            (measurement,) = probe(binary, [(state["weights"], [codes[k] for k in test])])
            raw = [advantage(v) for v in measurement["volts"]]
            check([int(d > 0) for d in raw] == margins, "prior prediction mismatch")
            corrected = [d - (n - 1) * bias for d in raw]
            entry["corrections"][name] = corrected
            answers.setdefault(name + "_centered", {}).update(
                {k: int(d > 0) for k, d in zip(test, corrected, strict=True)}
            )
        avail = {k: [j for j, _ in gold_free[k]] for k in test}
        weights = old["fit"]["peer"]["weights"]
        for name in ("reader", "semantic", "qwen"):
            key = name + "_ask"
            pred = answers.setdefault(key, {})
            actions, trace = consult(
                binary, test, avail, weights, previous[name], lambda k, j: dict(gold_free[k])[j]
            )
            entry["taken"][name] = trace
            for k in test:
                top = order(k, avail[k], weights)[:2]
                check(trace[k] == top[: len(trace[k])], "unplanned read")
                voices = [orientation(weights, j, dict(gold_free[k])[j]) for j in top]
                pred[k] = actions[k]["bit"]
                check(pred[k] == int(sum(voices) + previous[name][k] >= 2), "majority mismatch")
            costs[key] = costs.get(key, 0) + sum(map(len, trace.values()))
        saved.append(entry)
    write(out / "decisions.json", dict(predictions=answers))
    save(out / "observations.json.gz", saved)
    contrasts = [(k + "_centered", k) for k in variants] + [("combined_centered", "reader")]
    for name in ("reader", "semantic", "qwen"):
        contrasts.extend((name + "_ask", b) for b in (name, "ask_one", "ask"))
    score = summarize(root, answers, contrasts)
    score["requests"] = costs
    score["training_rate"] = [(r["bias"] + 1) / 2 for r in saved]
    write(out / "dialogue.json", score)
    for name in sorted(set(answers) - set(previous)):
        print(name, score["metrics"][name]["correct"], costs.get(name))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "root", "source", "field", "panel", "out"):
        p.add_argument(name, type=Path)
    run(**vars(p.parse_args()))
