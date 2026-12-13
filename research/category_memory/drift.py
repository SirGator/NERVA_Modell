"""Cross the two dictionaries and two role readers after observing the stage results."""

import argparse
from pathlib import Path
from capability_lab.experiment import check, read, save, signature
from corroboration.evaluate import read as load, write
from role_feedback.assessment import paired, simple, summarize
from role_feedback.corpus import fingerprint, sample
from role_feedback.fit import summary
from .currents import combine, signals, prompts, restore
from .features import dictionary
from .study import MATCHED


def affected(lines, old, new):
    check(
        set(old["groups"]) == set(new["groups"])
        and old["counts"] == new["counts"]
        and old["source"] == new["source"]
        and old["sizes"] == new["sizes"],
        "incompatible dictionaries",
    )
    changed = {w for w, pair in old["groups"].items() if pair != new["groups"][w]}
    return len(changed), [sum(w in changed for w in q.terms) for q in lines]


def verify(rows, changes):
    for own, cross in (("aa", "ab"), ("bb", "ba")):
        check(
            all(a == b for a, b, n in zip(rows[own], rows[cross], changes, strict=True) if not n),
            "unexpected effect in an unchanged sentence",
        )


def predict(binary, data, observed, series, out):
    lines, truth, rows, config, old = restore(data, observed, "test")
    before = read(series / "stages.json.gz")
    check(
        truth is None
        and fingerprint(lines) == before["inputs"]
        and before["names"] == config["intents"],
        "different sample",
    )
    ids = [row[0] for row in rows]
    stages = {"a": "pair", "b": "stable"}
    banks = {k: dictionary(series / v) for k, v in stages.items()}
    types, changes = affected(lines, banks["a"], banks["b"])
    answers = {}
    files = load(series / "stages.json")
    for reader, stage in stages.items():
        net = read(series / stage / "learned.json.gz")
        info = load(series / stage / "readers.json")
        check(
            summary(net) == files[stage]["summary"]
            and info["source"] == signature(banks[reader])
            and net["names"] == config["roles"]
            and net["intents"] == config["intents"]
            and net["mode"] == "learned",
            "changed reader",
        )
        for lookup, bank in banks.items():
            qs = prompts(lines, ids, bank, "learned", 1 + 2 * len(config["roles"]))
            reply = signals(binary, net, qs)
            result = combine(lines, ids, config, old, reply, *MATCHED)
            check([row[0] for row in result] == ids, "intent drift")
            if reader == lookup:
                check(result == before["answers"][stage], "stage drift")
            answers[reader + lookup] = result
            print(reader, lookup, len(result), flush=True)
    verify(answers, changes)
    save(
        out / "drift.json.gz",
        dict(
            inputs=before["inputs"],
            names=before["names"],
            types=types,
            changes=changes,
            answers=answers,
        ),
    )


def assess(data, blind, out):
    lines, truth, _ = sample(data, "test", True)
    doc = read(blind / "drift.json.gz")
    check(doc["inputs"] == fingerprint(lines), "changed sample")
    counts = doc["changes"]
    answers = doc["answers"]
    verify(answers, counts)
    scores = {name: summarize(lines, a, truth, doc["names"]) for name, a in answers.items()}
    stats = dict(types=doc["types"], tokens=sum(counts))
    for part in ("all", "same", "different"):
        ids = [i for i, n in enumerate(counts) if part == "all" or (part == "different") == bool(n)]
        groups = [lines[i].group for i in ids]
        local = {k: v[ids] for k, v in scores.items()}
        effects = {}
        for left, right in (("bb", "aa"), ("ab", "aa"), ("bb", "ab"), ("ba", "aa"), ("bb", "ba")):
            pair = paired(local[left], local[right], groups)
            pair["changed"] = sum(answers[left][i] != answers[right][i] for i in ids)
            effects[left + " vs " + right] = pair
        stats[part] = dict(
            n=len(ids), results={k: simple(v) for k, v in local.items()}, effects=effects
        )
        print(part, len(ids), {k: int(v[:, 0].sum()) for k, v in local.items()})
    write(out / "results.json", stats)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True)
    for fn, names in ((predict, "binary data observed series out"), (assess, "data blind out")):
        cmd = sub.add_parser(fn.__name__)
        cmd.set_defaults(fn=fn)
        for name in names.split():
            cmd.add_argument(name, type=Path)
    opt = vars(p.parse_args())
    opt.pop("fn")(**opt)
