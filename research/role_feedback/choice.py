"""One final relay compares the two role sequences under the application's fixed intent."""

import argparse
from pathlib import Path
from capability_lab.experiment import signature, save, read, check
from clarification.crossfit import probe
from corroboration.evaluate import read as load, write
from role_memory.corpus import decode
from role_memory.integration import combine
from role_memory.signals import currents, legal
from .ask import infer
from .assessment import summarize, simple, paired
from .circuit import model, quantize, request, respond
from .corpus import sample, fingerprint, subsets
from .fit import describe, VIEW
from .offers import two_paths
from .path_study import branch, BASE
from .selection import select


def margin(values, intent):
    if intent is None:
        return 0.0
    return values[intent] - max(x for i, x in enumerate(values) if i != intent)


def path_score(words, edges, path):
    prev = words.shape[1]
    result = 0.0
    for row, j in zip(words, path, strict=True):
        result = (result + edges[prev, j]) + row[j]
        prev = j
    return result


def signals(binary, folder, lines, first, views=VIEW):
    models = folder / "models"
    info = load(models / "readers.json")
    choice = load(folder / "tuning/choice.json")
    selected = choice["chosen"]
    kind = "old" if selected == "original" else selected.split("_")[0]
    setting = BASE if selected == "original" else choice["settings"][kind]
    ids = [row[0] for row in first]
    raw, _ = currents(binary, model(models, info, "joint"), lines, ids)
    net = model(models, info, "sequence") if kind == "old" else branch(folder / "trajectory", info)
    seq, m = currents(binary, net, lines, ids)
    values, edge = combine(raw, seq, m, setting["mix"], setting["offset"])
    edges = legal(edge)
    early = []
    second = []
    pos = 0
    for q, (i, spans) in zip(lines, first, strict=True):
        end = pos + len(q.terms)
        scores = values[pos:end]
        a, b = two_paths(scores, edges)
        pairs = [[list(s) for s in decode(p, info["roles"])] for p in (a, b)]
        check(pairs[0] == spans and pairs[0] != pairs[1], "role offers changed")
        gap = path_score(scores, edges, a) - path_score(scores, edges, b)
        check(gap >= 0, "wrong path order")
        early.append(quantize(gap))
        second.append([i, pairs[1]])
        pos = end
    check(pos == len(values), "missing words")
    votes = {}
    for view in views:
        texts = describe(lines + lines, [x[1] for x in first + second], info["roles"], view)
        volts = probe(binary, model(models, info, view), texts)
        n = len(lines)
        votes[view] = [
            quantize(margin(b, i) - margin(a, i))
            for a, b, i in zip(volts[:n], volts[n:], ids, strict=True)
        ]
    return dict(
        models=signature(choice),
        inputs=fingerprint(lines),
        first=first,
        second=second,
        gap=early,
        signals=votes,
    )


def choose(binary, bundle, policy):
    check(bundle["models"] == policy["models"], "incompatible choice")
    answers = dict(silent=bundle["first"])
    changes = dict(silent=0)
    for view in bundle["signals"]:
        config = policy["selected"][view]
        (bits,) = respond(binary, [request(bundle, view, config["gain"], config["hold"])])
        changes[view] = sum(bits)
        answers[view] = [
            y if bit else x
            for x, y, bit in zip(bundle["first"], bundle["second"], bits, strict=True)
        ]
    answers["deployed"] = answers[policy["deployed"]]
    return answers, changes


def predict(binary, data, folder, out, settings=None):
    dev = settings is None
    lines, truth, _ = sample(data, "eval" if dev else "test", dev)
    first, _, names = infer(binary, folder, lines, "mtop" if data.is_file() else "massive")
    bundle = signals(binary, folder, lines, first)
    if dev:
        selection = select(binary, lines, bundle, truth, names, ("silent", *VIEW))
        write(out / "second.json", selection)
        print(selection["selected"], selection["deployed"])
    else:
        check(truth is None, "test exposure")
        policy = load(settings / "second.json")
        answers, changes = choose(binary, bundle, policy)
        save(
            out / "second.json.gz",
            dict(
                selection=signature(policy),
                intents=names,
                inputs=bundle["inputs"],
                answers=answers,
                changes=changes,
                second=bundle["second"],
            ),
        )
        print("sealed", len(lines), changes)


def assess(data, settings, sealed, base, out):
    config = load(settings / "second.json")
    doc = read(sealed / "second.json.gz")
    check(doc["selection"] == signature(config), "changed selection")
    reference = read(base / "paths.json.gz")
    lines, truth, nested = sample(data, "test", True)
    check(
        doc["inputs"] == reference["inputs"] == fingerprint(lines)
        and doc["answers"]["silent"] == reference["answers"]["chosen"],
        "different baseline",
    )
    results = {k: summarize(lines, a, truth, doc["intents"]) for k, a in doc["answers"].items()}
    backup = summarize(lines, doc["second"], truth, doc["intents"])
    report = dict(deployed=config["deployed"], changes=doc["changes"])
    for part, ids in subsets(data, lines, nested).items():
        local = {k: v[ids] for k, v in results.items()}
        first = local["silent"]
        groups = [lines[i].group for i in ids]
        check(not (first[:, 0] & backup[ids, 0]).any(), "overlap")
        report[part] = dict(
            results={k: simple(v) for k, v in local.items()},
            paired={k: paired(v, first, groups) for k, v in local.items() if k != "silent"},
            limit=int((first[:, 0] | backup[ids, 0]).sum()),
        )
        print(
            part, {k: v["full"] for k, v in report[part]["results"].items()}, report[part]["limit"]
        )
    write(out / "evaluation.json", report)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True)
    for name, fn, args in [
        ("predict", predict, "binary data folder out"),
        ("assess", assess, "data settings sealed base out"),
    ]:
        cmd = sub.add_parser(name)
        cmd.set_defaults(fn=fn)
        for arg in args.split():
            cmd.add_argument(arg, type=Path)
        if name == "predict":
            cmd.add_argument("--settings", type=Path)
    opt = vars(p.parse_args())
    opt.pop("fn")(**opt)
