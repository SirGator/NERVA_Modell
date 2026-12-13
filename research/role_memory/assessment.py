"""Join the sealed full answers to their teachers. Resample whole German forms jointly."""

import argparse
from pathlib import Path
import numpy as np
from allocation.corpus import strict
from capability_lab.experiment import read, check, signature
from corroboration.evaluate import read as load, write
from .corpus import block, alphabet


def paired(a, b, groups):
    idx = {k: i for i, k in enumerate(sorted(set(groups)))}
    ids = [idx[k] for k in groups]
    diff = np.array(a, dtype=int) - np.array(b, dtype=int)
    totals = np.bincount(ids, weights=diff)
    sizes = np.bincount(ids)
    rng = np.random.default_rng(14001)
    means = []
    for _ in range(40):
        ix = rng.integers(0, len(sizes), (100, len(sizes)))
        means.extend(totals[ix].sum(axis=1) / sizes[ix].sum(axis=1))
    return dict(
        mean=float(diff.mean()),
        gain=int((diff > 0).sum()),
        loss=int((diff < 0).sum()),
        groups=len(sizes),
        interval=np.quantile(means, [0.025, 0.975]).tolist(),
    )


def evaluate(lines, gold, guess, seen, combinations):
    flags = []
    correct_intent = correct_roles = tp = predicted = expected = 0
    novel = novel_ok = unseen = unseen_ok = 0
    argument = argument_ok = 0
    for q, (choice, spans) in zip(lines, guess, strict=True):
        intent, target = gold[q.key]
        check(choice is None or 0 <= choice < 60, "intent code")
        guessed = list(map(tuple, spans))
        pos = 0
        for a, b, r in guessed:
            check(pos <= a < b <= len(q.terms) and isinstance(r, str), "bad guess")
            pos = b
        flags.append(intent == choice and target == guessed)
        correct_intent += intent == choice
        correct_roles += target == guessed
        tp += len(set(target).intersection(guessed))
        predicted += len(guessed)
        expected += len(target)
        argument += int(bool(target))
        argument_ok += int(bool(target) and flags[-1])
        for a, b, r in target:
            hit = (a, b, r) in guessed
            if q.terms[a:b] not in seen:
                novel += 1
                novel_ok += hit
            if (intent, r) not in combinations:
                unseen += 1
                unseen_ok += hit and intent == choice
    return dict(
        n=len(lines),
        full=sum(flags),
        intent=correct_intent,
        roles=correct_roles,
        arguments=argument,
        arguments_ok=argument_ok,
        tp=tp,
        guessed=predicted,
        gold=expected,
        f1=2 * tp / max(1, predicted + expected),
        novel=novel,
        novel_ok=novel_ok,
        new_pair=unseen,
        new_pair_ok=unseen_ok,
    ), flags


def run(data, trained, blind, out, references=None, updates=None):
    raw = read(blind / "predictions.json.gz")
    chosen = raw["chosen"]
    config = load(trained / "selection.json")
    check(chosen == config["chosen"] and signature(config) == raw["config"], "different config")
    answers = raw["answers"]
    contrasts = [
        (chosen, "near"),
        ("near", "word"),
        ("intent", "near"),
        ("joint", "intent"),
        ("sequence", "joint"),
        ("sequence", "cut"),
        ("sequence", "local"),
        ("sequence", "swapped"),
    ]
    reference = None
    if references:
        scores = {}
        for i, path in enumerate(references):
            name = "gelectra" + str(i + 1)
            doc = read(path / "reference.json.gz")
            metadata = load(path / "development.json")
            check(
                doc["inputs"] == raw["inputs"] and raw["names"] == metadata["roles"],
                "different reference",
            )
            answers[name] = doc["answers"]
            scores[name] = metadata["chosen"]["complete"]
            contrasts.append((chosen, name))
        reference = max(scores, key=scores.get)
    if updates:
        revised = read(updates / "transfer.json.gz")
        check(
            revised["inputs"] == raw["inputs"] and revised["base"] == signature(answers[chosen]),
            "different base",
        )
        for name, rows in revised["answers"].items():
            check(name not in answers, "collision")
            answers[name] = rows
            contrasts.append((name, chosen))
    training, _, old = block(data, "train", True)
    check(alphabet(old) == raw["names"], "different roles")
    seen = {q.terms[a:b] for q in training for a, b, r in old[q.key][1]}
    combinations = {(j, r) for j, spans in old.values() for _, _, r in spans}
    lines, _, truth = block(data, "test", True)
    check(
        signature([(q.key, q.text) for q in lines]) == raw["inputs"]
        and all(len(a) == len(lines) for a in answers.values()),
        "changed input",
    )
    strict_ids = {q.key for q in strict(data)}
    report = dict(chosen=chosen, reference=reference)
    for part in ("all", "strict"):
        ids = [i for i, q in enumerate(lines) if part == "all" or q.key in strict_ids]
        subset = [lines[i] for i in ids]
        groups = [q.group for q in subset]
        results = {}
        flags = {}
        for method, r in answers.items():
            results[method], flags[method] = evaluate(
                subset, truth, [r[i] for i in ids], seen, combinations
            )
        stats = {a + " vs " + b: paired(flags[a], flags[b], groups) for a, b in contrasts}
        report[part] = dict(results=results, paired=stats)
        print(part, {k: r["full"] for k, r in results.items()})
    write(out / "report.json", report)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("data", "trained", "blind", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("--references", nargs="+", type=Path)
    p.add_argument("--updates", type=Path)
    run(**vars(p.parse_args()))
