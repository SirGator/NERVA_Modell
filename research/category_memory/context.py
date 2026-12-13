"""Temporary recategorization from the current utterance. No updates during inference."""

import argparse
from pathlib import Path
from capability_lab.experiment import check, read, save, signature
from corroboration.evaluate import read as load, write
from role_feedback.corpus import fingerprint
from role_feedback.selection import matches
from . import currents, index
from .features import lexical, channels, transitions
from .learn import observations, assign
from .study import nested_outputs

LIMITS = {"fixed": -1, "new": 0, "rare": 2, "few": 8, "all": None}


def propose(binary, lines, bank, limit=None):
    vocab = {feature: i for i, feature in enumerate(bank["vocab"])}

    def cue(words, i):
        if limit is not None and bank["counts"].get(words[i], 0) > limit:
            return ()
        return tuple(
            sorted(vocab[u] for k in observations(words, i) if (u := repr((k, 0))) in vocab)
        )

    positions = [[cue(q.terms, i) for i in range(len(q.terms))] for q in lines]
    unique = sorted({v for row in positions for v in row if v})
    lookup = {}
    if unique:
        queries = [list(cue) for cue in unique]
        pool = [
            assign(binary, queries, net["state"], net["norms"], [0] * len(unique))
            for net in bank["centers"]
        ]
        lookup = dict(zip(unique, zip(*pool, strict=True), strict=True))
    return [[lookup.get(v) for v in row] for row in positions]


def sequence(q, bank, attempt, limit, control=False):
    seq = []
    changes = 0
    for term, new in zip(q.terms, attempt, strict=True):
        original = tuple(bank["groups"].get(term, (-1, -1)))
        if new and (limit is None or bank["counts"].get(term, 0) <= limit):
            entry = (
                tuple((v + n // 2) % n for v, n in zip(new, bank["sizes"], strict=True))
                if control
                else new
            )
        else:
            entry = original
        seq.append(entry)
        changes += int(entry != original)
    return seq, changes


def questions(lines, ids, bank, attempt, limit, m, control=False):
    prompts = []
    modifications = []
    for q, c, proposals in zip(lines, ids, attempt, strict=True):
        seq, count = sequence(q, bank, proposals, limit, control)
        modifications.append(count)
        prompts.extend(
            a + b for a, b in zip(lexical(q, c, bank["counts"]), channels(seq, c), strict=True)
        )
    return prompts + transitions(m), modifications


def new_read(binary, folder, lines, ids, config, old, info, bank, attempt, mode):
    selected = info["selection"]["best"]["learned"]
    j = selected["quarter"]
    check(j > 0, "previous study did not select a positive category weight")
    shifted = mode == "shift"
    limit = LIMITS["new" if shifted else mode]
    qs, changes = questions(lines, ids, bank, attempt, limit, 2 * len(config["roles"]) + 1, shifted)
    new = index.response(binary, folder, info, "learned", qs)
    rows = currents.combine(lines, ids, config, old, new, j, selected["offset"])
    return rows, changes


def choose(scores):
    return min(
        scores, key=lambda k: (-scores[k]["hits"], scores[k]["changes"], list(LIMITS).index(k))
    )


def run(binary, data, base, folder, observed, out, policy=None, blind=None):
    dev = policy is None
    check(dev == (blind is None), "both conditions needed")
    lines, truth, rows, config, old = currents.restore(
        data, observed, "eval" if dev else "test", dev
    )
    ids = [v[0] for v in rows]
    info, bank = index.restore(folder, config)
    if dev:
        modes = list(LIMITS)
    else:
        chosen = load(policy / "temporary.json")
        check(
            truth is None
            and chosen["index"] == signature(info)
            and chosen["chosen"] == choose(chosen["scores"]),
            "changed choice",
        )
        modes = list(dict.fromkeys(["fixed", "new", "shift", chosen["chosen"]]))
    attempt = propose(binary, lines, bank)
    answers, changes, scores = {}, {}, {}
    for k in modes:
        a, c = new_read(binary, folder, lines, ids, config, old, info, bank, attempt, k)
        answers[k] = a
        changes[k] = c
        if dev:
            hits = sum(
                matches(q, row, truth, config["intents"]) for q, row in zip(lines, a, strict=True)
            )
            scores[k] = dict(hits=hits, changes=sum(c))
            print(k, scores[k], flush=True)
        else:
            print("sealed", k, sum(c), flush=True)
    if dev:
        check(
            scores["fixed"]["hits"] == info["selection"]["best"]["learned"]["full"],
            "different index",
        )
        write(
            out / "temporary.json",
            dict(index=signature(info), scores=scores, chosen=choose(scores)),
        )
    else:
        previous = read(blind / "answers.json.gz")
        check(
            previous["inputs"] == fingerprint(lines)
            and answers["fixed"] == previous["answers"]["best_learned"],
            "different fixed reader",
        )
        answers["chosen"] = answers[chosen["chosen"]]
        trees = {}
        if data.is_file():
            trees = nested_outputs(binary, base / "model", lines, config, answers)
            check(
                signature(trees["fixed"]) == signature(previous["trees"]["best_learned"]),
                "old trees",
            )
        save(
            out / "temporary.json.gz",
            dict(
                inputs=fingerprint(lines),
                names=config["intents"],
                selection=signature(chosen),
                answers=answers,
                changes=changes,
                trees=trees,
            ),
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "data", "base", "folder", "observed", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("--policy", type=Path)
    p.add_argument("--blind", type=Path)
    run(**vars(p.parse_args()))
