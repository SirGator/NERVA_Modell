"""Calibrate the mixture before reading any new test predictions, then evaluate three address widths."""

import argparse
from collections import defaultdict
from pathlib import Path
from capability_lab.experiment import check, read, save, signature
from corroboration.evaluate import write, read as load

from .signals import currents, extract, MODES
from .corpus import encode, block, complete, predictions
from .memory import job, read_after, context, word_id
from .train import base_choices


def sentence_key(q, i):
    return word_id(f"exact/{i}/{q.group}") | (1 << 47)


def personal(word):
    return word_id(word) % (1 << 47)


def model_file(folder, config, which):
    model = read(folder / (which + ".json.gz"))
    check(
        signature(model) == config["results"][MODES.index(which)]["signature"]
        and model["base"] == config["base"],
        "reader",
    )
    return model


def readers(binary, lines, intents, folder, config):
    chosen = model_file(folder, config, "joint")
    direct, _ = currents(binary, chosen, lines, intents)
    chain = model_file(folder, config, "sequence")
    seq, transitions = currents(binary, chain, lines, intents)
    check(chosen["names"] == chain["names"], "different roles")
    return chosen["names"], direct, seq, transitions


def combine(direct, seq, transition, mix, offset):
    scores = (1 - mix) * direct + mix * seq
    scores[:, 0] += offset
    return scores, mix * transition


def evaluate(lines, intents, names, direct, seq, transition, setting):
    e, t = combine(direct, seq, transition, setting["mix"], setting["offset"])
    return extract(lines, intents, names, e, t)


def priority(row):
    return -row["complete"], abs(row["offset"]), row["mix"], row["offset"]


def tags(lines, values):
    raw = values.argmax(1).tolist()
    result = []
    i = 0
    for q in lines:
        result.append(raw[i : i + len(q.terms)])
        i += len(q.terms)
    check(i == len(raw), "length")
    return result


def code(q, i, c, old, mode):
    if mode == "exact":
        return sentence_key(q, i)
    return word_id(f"word/{q.terms[i]}/{context(c)}/{old}")


def schedule(lines, gold, intents, names, plain, mode):
    groups = defaultdict(list)
    for q, c, early in zip(lines, intents, plain, strict=True):
        target = encode(q, gold[q.key][1], names)
        for i, (v, y) in enumerate(zip(early, target, strict=True)):
            key = code(q, i, c, v, mode)
            groups[key].append((q.group, context(c), v, y))
    chosen = set()
    for k, items in groups.items():
        enough = len({q for q, _, _, _ in items}) >= 2 and len({y for q, c, v, y in items}) == 1
        if mode != "consistent" or enough:
            chosen.add(k)
    sequence = []
    marked = set()
    for q, c, early in zip(lines, intents, plain, strict=True):
        target = encode(q, gold[q.key][1], names)
        for i, (v, y) in enumerate(zip(early, target, strict=True)):
            k = code(q, i, c, v, mode)
            if k in chosen and v != y and (mode == "exact" or k not in marked):
                sequence.append([k, context(c), y])
                marked.add(k)
    return sequence


def calibrate(binary, data, base, trained, out):
    config = load(trained / "selection.json")
    dev, labels, truth = block(data, "validation", True)
    choices, binding = base_choices(binary, base, dev, labels)
    check(binding == config["base"] and config["chosen"] == "joint", "unexpected base")
    bundles = readers(binary, dev, choices, trained, config)
    names, direct, _, _ = bundles
    raw = extract(dev, choices, names, direct, [])
    initial = complete(dev, raw, truth)
    check(initial == config["results"][3]["correct"], "wrong score")
    rows = []
    for weight in (0, 0.25, 0.5, 0.75, 1):
        for offset in (-0.25, -0.125, 0, 0.125, 0.25):
            setting = dict(mix=weight, offset=offset)
            predictions_dev = evaluate(dev, choices, *bundles, setting)
            rows.append(dict(**setting, complete=complete(dev, predictions_dev, truth)))
    settings = {"mixed": min(rows, key=priority)}
    for which, weight in (("cal_joint", 0), ("cal_sequence", 1)):
        settings[which] = min((r for r in rows if r["mix"] == weight), key=priority)
    deployed = settings["mixed"] if settings["mixed"]["complete"] > initial else None
    plain = tags(dev, direct)
    lessons = {
        mode: schedule(dev, truth, choices, names, plain, mode)
        for mode in ("exact", "specific", "consistent")
    }
    save(out / "events.json.gz", lessons)
    write(
        out / "integration.json",
        dict(
            settings=settings,
            selected=deployed,
            grid=rows,
            initial=initial,
            config=signature(config),
            events=signature(lessons),
        ),
    )
    print(settings, initial, {k: len(v) for k, v in lessons.items()})


def apply(binary, lines, intents, names, plain, mode, course):
    probes = [
        (code(q, i, c, v, mode), context(c))
        for q, c, row in zip(lines, intents, plain, strict=True)
        for i, v in enumerate(row)
    ]
    probes.extend((w, c) for w, c, y in course)
    (r,) = read_after(binary, [job("shared", 256, course, probes)])
    kept = {}
    for w, c, y in course:
        if w in kept or len(kept) < 256:
            kept[w] = y
    check(
        r["used"] == len(kept) and r["choices"] == [kept.get(w) for w, c in probes], "scope error"
    )
    answers = iter(r["choices"])
    revised = []
    changes = 0
    for row in plain:
        adjusted = []
        for v in row:
            t = next(answers)
            if t is not None and t != v:
                changes += 1
            adjusted.append(t if t is not None else v)
        revised.append(adjusted)
    return predictions(lines, intents, revised, names), dict(
        lessons=len(course), kept=len(kept), changes=changes, **r["costs"]
    )


def blind(binary, data, base, trained, out, calibration):
    cfg = load(trained / "selection.json")
    setting = load(calibration / "integration.json")
    events = read(calibration / "events.json.gz")
    check(
        setting["config"] == signature(cfg) and setting["events"] == signature(events),
        "changed selection",
    )
    lines, labels, _ = block(data, "test")
    intents, binding = base_choices(binary, base, lines, labels)
    check(binding == cfg["base"], "different system")
    items = readers(binary, lines, intents, trained, cfg)
    names, direct, _, _ = items
    answers = {
        k: evaluate(lines, intents, *items, params) for k, params in setting["settings"].items()
    }
    report = {}
    plain = tags(lines, direct)
    for mode, course in events.items():
        answers[mode], report[mode] = apply(binary, lines, intents, names, plain, mode, course)
    save(
        out / "transfer.json.gz",
        dict(
            inputs=signature([(q.key, q.text) for q in lines]),
            base=signature(predictions(lines, intents, plain, names)),
            answers=answers,
        ),
    )
    write(out / "admissions.json", report)
    print(report)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "data", "base", "trained", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("--calibration", type=Path)
    opt = vars(p.parse_args())
    if opt["calibration"] is None:
        opt.pop("calibration")
        calibrate(**opt)
    else:
        blind(**opt)
