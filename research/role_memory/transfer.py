"""Personal corrections on validation mistakes, then frozen transfer before test grading."""

import argparse
from pathlib import Path
from collections import Counter

from capability_lab.choice import call
from capability_lab.experiment import signature, read, save, check
from corroboration.evaluate import write, read as load

from .signals import currents
from .train import base_choices
from .corpus import encode, block, predictions
from .memory import context, word_id, job, POLICIES, read_after, question


def raw_tags(binary, model, lines, first):
    check(model["mode"] == "joint", "requires selected joint reader")
    v, _ = currents(binary, model, lines, first)
    raw = v.argmax(axis=1).tolist()
    groups = []
    offset = 0
    for q in lines:
        groups.append(raw[offset : offset + len(q.terms)])
        offset += len(q.terms)
    check(offset == len(raw), "tokens")
    return groups


def material(lines, first, tags, truth, names):
    evidence = {}
    mistakes = {}
    for q, c, guess in zip(lines, first, tags, strict=True):
        expected = encode(q, truth[q.key][1], names)
        for word, y, early in zip(q.terms, expected, guess, strict=True):
            pair = (word_id(word), context(c))
            evidence.setdefault(pair, y)
            if y != early:
                mistakes.setdefault(pair, y)
    return evidence, mistakes


def lessons(binary, initial, evidence):
    # Until a conflict occurs, the recheck circuit does not receive a repeated observation.
    image = None
    course = []
    for (w, c), label in initial.items():
        event = (w, c, label)
        (r,) = call(binary, "allocate", [job("recheck", 256, [event], [], image)])
        image = r["image"]
        course.append(event)
        if r["costs"]["questions"]:
            anchor, _ = question(image, w)
            a = anchor["context"]
            extra = (w, a, evidence[w, a])
            course.append(extra)
            (r,) = call(binary, "allocate", [job("recheck", 256, [extra], [], image)])
            image = r["image"]
            check(question(image, w) is None, "missed resolution")
    return course, image


def run(binary, data, base, trained, blind, out):
    config = load(trained / "selection.json")
    model = read(trained / (config["chosen"] + ".json.gz"))
    sealed = read(blind / "predictions.json.gz")
    check(
        signature(config) == sealed["config"]
        and signature(model)
        == next(r["signature"] for r in config["results"] if r["mode"] == config["chosen"]),
        "changed model",
    )
    names = model["names"]
    dev, labels, truth = block(data, "validation", True)
    early, binding = base_choices(binary, base, dev, labels)
    check(binding == model["base"], "base")
    feedback = raw_tags(binary, model, dev, early)
    evidence, mistakes = material(dev, early, feedback, truth, names)
    lines, _, empty = block(data, "test")
    words = {w for q in dev + lines for w in q.terms}
    check(empty is None and len(words) == len({word_id(w) for w in words}), "address collision")
    first, binding = base_choices(binary, base, lines, labels)
    plain = raw_tags(binary, model, lines, first)
    before = predictions(lines, first, plain, names)
    check(before == sealed["answers"][config["chosen"]], "different base predictions")
    probes = [(word_id(w), context(c)) for q, c in zip(lines, first, strict=True) for w in q.terms]
    answers = {}
    summary = {}
    for scope in ("all", "limited"):
        keys = list(dict.fromkeys(k[0] for k in mistakes))
        keep = set(keys[:128] if scope == "limited" else keys)
        initial = {k: y for k, y in mistakes.items() if k[0] in keep}
        course, image = lessons(binary, initial, evidence)
        results = read_after(binary, [job(p, 256, course, probes) for p in POLICIES])
        check(results[-1]["image"] == image, "streaming difference")
        for p, r in zip(POLICIES, results, strict=True):
            k = f"{scope}/{p}"
            updates = iter(r["choices"])
            modified = []
            change = Counter()
            for row in plain:
                new = []
                for old in row:
                    choice = next(updates)
                    if choice is not None:
                        change["active"] += 1
                        change["changed"] += int(choice != old)
                    new.append(old if choice is None else choice)
                modified.append(new)
            check(next(updates, "done") == "done", "unconsumed corrections")
            answers[k] = predictions(lines, first, modified, names)
            summary[k] = dict(
                words=len(keep),
                unique=len(initial),
                lessons=len(course),
                extra=len(course) - len(initial),
                used=r["used"],
                **change,
                **r["costs"],
            )
            print(k, summary[k], flush=True)
    save(
        out / "transfer.json.gz",
        dict(inputs=sealed["inputs"], base=signature(before), answers=answers),
    )
    write(out / "corrections.json", summary)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "data", "base", "trained", "blind", "out"):
        p.add_argument(name, type=Path)
    run(**vars(p.parse_args()))
