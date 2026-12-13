"""Combine anonymous human judgements without seeing the test references."""

import argparse
import random
from pathlib import Path
import numpy as np
from capability_lab.experiment import check, save
from capability_lab.choice import call
from .pairs import pairs, groups, fold, votes, gold
from .synapses import probe, learn, contrast, advantage
from .evaluate import write, summarize


def peers(v):
    count = sum(x for _, x in v)
    return [[[[j, x]], int(count - x >= 5)] for j, x in v]


def matrix(rows, n=164):
    pairs = np.array(rows)
    return pairs[:, :, 0], pairs[:, :, 1], n


def likelihood(data, prior, rates):
    i, b, _ = data
    return np.log(prior) + np.log(rates[i, b, :]).sum(1)


def em(train, test):
    # Smoothed binary Dawid-Skene. No fitting on test inputs.
    ids, b, n = matrix(train)
    s = (b.sum(1) + 1) / (b.shape[1] + 2)
    for _ in range(40):
        weights = np.stack((1 - s, s), 1)
        prior = (weights.sum(0) + 1) / (len(b) + 2)
        joint = np.ones((n, 2, 2))
        np.add.at(joint, (ids, b), weights[:, None, :])
        rates = joint / joint.sum(1, keepdims=True)
        a = likelihood((ids, b, n), prior, rates)
        s = 1 / (1 + np.exp(a[:, 0] - a[:, 1]))
    a = likelihood(matrix(test), prior, rates)
    return (a[:, 1] - a[:, 0]).tolist()


def orientation(w, j, answer):
    return answer ^ int(w[2 * j + 1][1] < w[2 * j][1])


def order(key, available, w, shuffle=False):
    pos = {j: i for i, j in enumerate(contrast(w))}
    result = sorted(available, key=lambda j: pos[j])
    if shuffle:
        random.Random("12427:" + key).shuffle(result)
    return result


def dialogue(binary, keys, available, w, fetch, shuffle=False):
    orders = [order(k, available[k], w, shuffle) for k in keys]
    first = []
    for k, perm in zip(keys, orders, strict=True):
        first.append([orientation(w, j, fetch(k, j)) for j in perm[:2]])
    vols = [[1 - x, x, 1 - y, y] for x, y in first]
    (mask,) = call(binary, "corroboration", [dict(op="conflict", measurements=vols)])
    actions = {}
    for k, (a, b), ask, perm in zip(keys, first, mask, orders, strict=True):
        check((a != b) == ask, "different query")
        j = perm[2]
        actions[k] = dict(
            bit=orientation(w, j, fetch(k, j)) if ask else a, requests=2 + int(ask), top=a
        )
    return actions


def train_fold(binary, root, idx):
    data = votes(root)
    group = groups(pairs(root))
    train = sorted(k for k in data if fold(group[k]) != idx)
    test = sorted(set(data) - set(train))
    check(not (set(group[k] for k in train) & set(group[k] for k in test)), "training overlap")
    pseudo = [item for k in train for item in peers(data[k])]
    (main,) = learn(binary, [(164, pseudo)])
    (mirror,) = learn(binary, [(164, list(reversed(pseudo)))])
    check(main == mirror, "order-sensitive counters")
    (original,) = learn(binary, [(164, pseudo)], False)
    refs = gold(root)
    (supervised,) = learn(binary, [(164, [[data[k], refs[k]] for k in train])])
    states = dict(peer=main, native=original, confirmed=supervised)
    test_reports = [data[k] for k in test]
    votes_out = probe(binary, [(v["weights"], test_reports) for v in states.values()])
    reverse = probe(binary, [(v["weights"], test_reports[::-1]) for v in states.values()])
    margins = {}
    for name, record, back in zip(states, votes_out, reverse, strict=True):
        check(record["volts"] == back["volts"][::-1], "drifting readout")
        margins[name] = [advantage(v) for v in record["volts"]]
    margins["em"] = em([data[k] for k in train], test_reports)
    margins["majority"] = [sum(2 * x - 1 for _, x in r) for r in test_reports]
    w = main["weights"]
    providers = {k: dict(data[k]) for k in test}
    available = {k: list(d.keys()) for k, d in providers.items()}
    bills = {}
    for shuffle, name in [(False, "ask"), (True, "random")]:
        seen = {k: [] for k in test}

        def fetch(k, j):
            seen[k].append(j)
            return providers[k][j]

        choices = dialogue(binary, test, available, w, fetch, shuffle)
        for k, r in choices.items():
            perm = order(k, available[k], w, shuffle)
            full = sum(orientation(w, j, providers[k][j]) for j in perm[:3]) >= 2
            check(r["bit"] == full and seen[k] == perm[: r["requests"]], "extra information")
        margins[name] = [choices[k]["bit"] * 2 - 1 for k in test]
        margins[name + "_one"] = [choices[k]["top"] * 2 - 1 for k in test]
        bills[name] = [choices[k]["requests"] for k in test]
    short = [[[j, providers[k][j]] for j in order(k, available[k], w)[:2]] for k in test]
    (two,) = probe(binary, [(w, short)])
    margins["pair"] = [advantage(v) for v in two["volts"]]
    return dict(keys=test, fit=states, margins=margins, checks=votes_out, requests=bills)


def run(binary, root, out):
    predictions = {}
    confidence = {}
    bills = {}
    proofs = []
    for idx in range(5):
        d = train_fold(binary, root, idx)
        proofs.append(d)
        for key, values in d["margins"].items():
            predictions.setdefault(key, {}).update(
                zip(d["keys"], (int(v > 0) for v in values), strict=True)
            )
            confidence.setdefault(key, {}).update(zip(d["keys"], map(abs, values), strict=True))
        for key, calls in d["requests"].items():
            bills[key] = bills.get(key, 0) + sum(calls)
        print("fold", idx, flush=True)
    save(out / "panel.json.gz", proofs)
    write(out / "decisions.json", dict(predictions=predictions, confidence=confidence))
    contrasts = [(k, "majority") for k in ["peer", "confirmed", "native", "em", "ask"]] + [
        ("peer", "em"),
        ("peer", "native"),
        ("ask", "random"),
        ("ask", "ask_one"),
        ("pair", "ask_one"),
    ]
    s = summarize(root, predictions, contrasts, confidence)
    s["requests"] = bills
    s["ties"] = {key: sum(x == 0 for x in v.values()) for key, v in confidence.items()}
    labels = gold(root)
    s["half_ties"] = {
        key: sum(0.5 if not confidence[key][k] else int(v == labels[k]) for k, v in row.items())
        / len(row)
        for key, row in predictions.items()
    }
    write(out / "panel.json", s)
    print(s["paired"]["peer-majority"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "root", "out"):
        p.add_argument(name, type=Path)
    run(**vars(p.parse_args()))
