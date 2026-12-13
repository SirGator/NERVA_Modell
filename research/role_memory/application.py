"""A matched stream of explicit one-word lessons on the combined application model."""

import argparse
from pathlib import Path
from allocation.ask import LIMIT
from allocation.corpus import strict
from capability_lab.experiment import check, read, save, signature
from corroboration.evaluate import read as load, write
from .assessment import evaluate, paired
from .corpus import encode, block, predictions
from .integration import readers, combine, sentence_key, personal
from .memory import job, read_after, context
from .signals import legal, best_path
from .train import base_choices


def paths(binary, folder, lines, labels):
    cfg = load(folder / "selection.json")
    calibration = load(folder / "integration.json")
    selected = calibration["selected"]
    intents, binding = base_choices(binary, folder, lines, labels)
    check(signature(cfg) == calibration["config"] and binding == cfg["base"], "model mismatch")
    names, direct, seq, edges = readers(binary, lines, intents, folder, cfg)
    v, m = combine(direct, seq, edges, selected["mix"], selected["offset"])
    t = legal(m)
    result = []
    start = 0
    for q in lines:
        end = start + len(q.terms)
        result.append(best_path(v[start:end], t))
        start = end
    check(start == len(v), "word count")
    return intents, names, result


def curriculum(lines, intents, names, raw, truth):
    seen = set()
    lessons = []
    for q, c, row in zip(lines, intents, raw, strict=True):
        target = encode(q, truth[q.key][1], names)
        for i, (before, after) in enumerate(zip(row, target, strict=True)):
            if before == after or (after and after % 2 == 0) or (q.group, i) in seen:
                continue
            seen.add((q.group, i))
            lessons.append((q, i, context(c), after))
    return lessons


def predict(binary, data, application, mixed, out):
    dev, labels, truth = block(data, "validation", True)
    estimates, names, tags = paths(binary, application, dev, labels)
    lessons = curriculum(dev, estimates, names, tags, truth)
    lines, more, empty = block(data, "test")
    first, roles, raw = paths(binary, application, lines, more)
    check(empty is None and names == roles and labels == more, "label sets")
    source = signature([(q.key, q.text) for q in lines])
    base = predictions(lines, first, raw, names)
    previous = read(mixed / "transfer.json.gz")
    check(previous["inputs"] == source and base == previous["answers"]["mixed"], "changed base")
    words = {w: personal(w) for q in dev + lines for w in q.terms}
    exact = {(q.group, i): sentence_key(q, i) for q in dev + lines for i in range(len(q.terms))}
    for table in (words, exact):
        check(len(table) == len(set(table.values())), "address collision")
    doc = dict(inputs=source, lessons=len(lessons), base=base, results={})
    for mode in ("sentence", "word"):

        def key(q, i):
            return exact[q.group, i] if mode == "sentence" else words[q.terms[i]]

        course = [(key(q, i), c, t) for q, i, c, t in lessons]
        probes = [
            (key(q, i), context(c))
            for q, c in zip(lines, first, strict=True)
            for i in range(len(q.terms))
        ]
        (r,) = read_after(binary, [job("recheck", LIMIT, course, probes)])
        anchors = {
            (x["word"], x["context"]) for x in r["image"]["traces"] if x and x["kind"] == "anchor"
        }
        revised = []
        changes = []
        pending = []
        pairs = iter(zip(probes, r["choices"], strict=True))
        for row in raw:
            values = []
            open_count = 0
            for y in row:
                address, choice = next(pairs)
                open_count += int(address in anchors)
                values.append(y if choice is None else choice)
            pending.append(open_count)
            changes.append(sum(a != b for a, b in zip(row, values, strict=True)))
            revised.append(values)
        check(next(pairs, None) is None, "unused output")
        doc["results"][mode] = dict(
            answers=predictions(lines, first, revised, names),
            changes=changes,
            pending=pending,
            used=r["used"],
            costs=r["costs"],
        )
    save(out / "application.json.gz", doc)
    print("lessons", len(lessons), "sealed", len(lines))


def assess(data, source, out):
    doc = read(source / "application.json.gz")
    lines, _, truth = block(data, "test", True)
    check(doc["inputs"] == signature([(q.key, q.text) for q in lines]), "different inputs")
    strict_ids = {q.key for q in strict(data)}
    report = dict(lessons=doc["lessons"])
    for part in ("all", "strict"):
        ids = [i for i, q in enumerate(lines) if part == "all" or q.key in strict_ids]
        subset = [lines[i] for i in ids]
        groups = [q.group for q in subset]

        def flags(rows):
            check(len(rows) == len(lines), "missing answers")
            return evaluate(subset, truth, [rows[i] for i in ids], set(), set())[1]

        baseline = flags(doc["base"])
        report[part] = {"baseline": sum(baseline)}
        for name, r in doc["results"].items():
            final = flags(r["answers"])
            report[part][name] = dict(
                full=sum(final),
                used=r["used"],
                costs=r["costs"],
                words_changed=sum(r["changes"][i] for i in ids),
                frames_changed=sum(doc["base"][i] != r["answers"][i] for i in ids),
                provisional=sum(r["pending"][i] > 0 for i in ids),
                paired=paired(final, baseline, groups),
            )
        print(part, report[part])
    write(out / "application.json", report)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True)
    for fn, args in [
        (predict, ("binary", "data", "application", "mixed", "out")),
        (assess, ("data", "source", "out")),
    ]:
        cmd = sub.add_parser(fn.__name__)
        cmd.set_defaults(fn=fn)
        for arg in args:
            cmd.add_argument(arg, type=Path)
    opt = vars(p.parse_args())
    opt.pop("fn")(**opt)
