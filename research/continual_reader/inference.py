"""Run one pair of readouts on mixed German and English input, without targets."""

import argparse
from itertools import chain
from pathlib import Path
import numpy as np
from allocation.features import encode as intent_inputs, features
from allocation.freeze import verify
from capability_lab.choice import call
from capability_lab.experiment import check, read, save, signature
from corroboration.evaluate import read as load
from category_memory.features import active, encode, transitions, dictionary
from role_feedback.context import offer
from role_feedback.corpus import fingerprint
from role_memory.signals import extract
from segment_memory.index import subset
from .corpus import LANGUAGES, sample


def original(context, words, readers):
    first = read(context / "best.json.gz")
    last = read(readers / "learned.json.gz")
    check(first["names"] == last["intents"] and last["mode"] == "learned", "unsupported source")
    return (
        dict(
            intents=first["names"],
            names=last["names"],
            bank=dictionary(words),
            lexicon=first["vocabulary"],
            vocab=last["vocab"],
        ),
        first["state"],
        last["state"],
    )


def expanded(stored, prior, roles):
    inv = read(stored / "inventory.json.gz")
    first = read(prior / "best.json.gz")
    last = read(roles / "learned.json.gz")
    for key, net, field in (("lexicon", first, "vocabulary"), ("vocab", last, "vocab")):
        n = len(net[field])
        check(inv[key][:n] == net[field], "incompatible prefix")
        net["state"]["rows"].extend([] for _ in range(len(inv[key]) - n))
    return inv, first["state"], last["state"]


def resumed(stored, model):
    inv = read(stored / "inventory.json.gz")
    report = load(model / "training.json")
    check(report["design"] == signature(load(stored / "design.json")), "course mismatch")
    states = []
    for key, field in (("intent", "lexicon"), ("role", "vocab")):
        state = read(model / (key + ".json.gz"))
        check(
            signature(state) == report[key]["digest"] and len(state["rows"]) == len(inv[field]),
            "state mismatch",
        )
        states.append(state)
    return inv, *states


def currents(binary, state, qs):
    check(0 < len(qs) <= 100000, "query capacity")
    (answer,) = call(binary, "allocate", [dict(op="probe", state=state, probes=qs)])
    verify(state, qs, answer)
    x = np.asarray(answer["currents"], dtype=np.float64)
    check(x.shape == (len(qs), state["outputs"]) and np.isfinite(x).all(), "signals")
    return x


def interpret(binary, lines, info, first=None, second=None, db=None):
    if db is not None:
        keys = {""}
        for q in lines:
            keys.update(features(q.text, "D"))
        n = subset(db, info, "intent", keys)
        lex, first = n["vocabulary"], n["state"]
    else:
        lex = info["lexicon"]
    cues = intent_inputs(lines, lex, "D")
    raw = currents(binary, first, cues)
    pairs = [offer(v) for v in raw]
    ids = [p[0] for p in pairs]
    bank = info["bank"]
    m = 1 + 2 * len(info["names"])

    def all_inputs():
        for q, c in zip(lines, ids, strict=True):
            yield from active(q, c, bank["counts"], bank["groups"])
        yield from transitions(m)

    if db is not None:
        keys = set(chain.from_iterable(all_inputs()))
        e = subset(db, info, "role", keys)
        vocab, second = e["vocab"], e["state"]
    else:
        vocab = info["vocab"]
    check(
        first["outputs"] == len(info["intents"]) and second["outputs"] == m, "incompatible outputs"
    )
    prompts = encode(all_inputs(), vocab)
    response = currents(binary, second, prompts)
    edges = response[-m - 1 :]
    answers = extract(lines, ids, info["names"], response[: -m - 1], edges)
    if db is not None:
        return answers, [
            (i, j, float(v[i] - v[j]) if i is not None else None)
            for (i, j), v in zip(pairs, raw, strict=True)
        ]
    traces = []
    pos = 0
    edge_key = signature(prompts[-m - 1 :])
    for q, c in zip(lines, cues, strict=True):
        end = pos + len(q.terms)
        t = prompts[pos:end]
        traces.append([signature(c), max(c), signature(t), max(x[-1] for x in t)])
        pos = end
    check(pos + m + 1 == len(prompts), "missing words")
    return answers, dict(edges=edge_key, keys=traces)


def run(binary, data, source, out):
    info, first, second = source
    result = {}
    for part in ("eval", "test"):
        data_sets = {lang: sample(data, lang, part)[0] for lang in LANGUAGES}
        lines = list(chain.from_iterable(data_sets.values()))
        answers, trace = interpret(binary, lines, info, first, second)
        pos = 0
        for lang, texts in data_sets.items():
            n = len(texts)
            result[lang + "_" + part] = dict(
                inputs=fingerprint(texts),
                rows=answers[pos : pos + n],
                keys=trace["keys"][pos : pos + n],
                edges=trace["edges"],
            )
            pos += n
        print(part, len(lines), sum(len(q.terms) for q in lines), flush=True)
    save(out / "answers.json.gz", dict(names=info["intents"], roles=info["names"], parts=result))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("binary", type=Path)
    p.add_argument("data", type=Path)
    sub = p.add_subparsers(required=True)
    for fn, names in (
        (original, "context words readers"),
        (expanded, "stored prior roles"),
        (resumed, "stored model"),
    ):
        cmd = sub.add_parser(fn.__name__)
        cmd.set_defaults(fn=fn)
        for key in (names + " out").split():
            cmd.add_argument(key, type=Path)
    opt = vars(p.parse_args())
    args = [opt.pop(k) for k in ("binary", "data", "out", "fn")]
    run(args[0], args[1], args[3](**opt), args[2])
