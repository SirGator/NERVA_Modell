"""Intervene on capitalization solely in the additional forward reader."""

import argparse
from pathlib import Path
from capability_lab.experiment import check, read, save
from corroboration.evaluate import read as load, write
from role_feedback.assessment import paired, simple, summarize
from role_feedback.corpus import fingerprint, sample, subsets
from segment_memory import assessment
from segment_memory.trees import annotated, freeze
from .currents import combine, observe, restore
from .features import READERS, code, dictionary
from .study import MATCHED, nested_outputs
from .train import lowercase


def affected(data):
    result = {}
    for part in ("train", "eval", "test"):
        lines, _, _ = sample(data, part)
        changed = []
        for q in lines:
            words = [q.text[a:b] for a, b in q.offsets]
            changed.append(sum(code(w) != code(w.lower()) for w in words))
        result[part] = dict(total=len(lines), questions=sum(map(bool, changed)), words=sum(changed))
    return result


def predict(binary, data, base, observed, groups, trained, retrained, out):
    lines, truth, rows, config, old = restore(data, observed, "test")
    check(truth is None and data.is_file(), "expected unlabelled MTOP")
    ids = [row[0] for row in rows]
    bank = dictionary(groups)
    hidden = [lowercase(q) for q in lines]
    standard = load(trained / "readers.json")
    answers = {}
    for prefix, root in (("masked_", trained), ("lower_", retrained)):
        files = load(root / "readers.json")
        check(
            all(standard[k] == files[k] for k in ("plain", "source", "context", "order")),
            "different training",
        )
        for mode in READERS[:2]:
            values = observe(binary, root, files, config, hidden, ids, bank, mode)
            result = combine(lines, ids, config, old, values, *MATCHED)
            check([r[0] for r in result] == ids, "changed intent")
            answers[prefix + mode] = result
            print(prefix + mode, len(result), flush=True)
    trees = nested_outputs(binary, base / "model", lines, config, answers)
    save(
        out / "case.json.gz",
        dict(inputs=fingerprint(lines), names=config["intents"], answers=answers, trees=trees),
    )


def assess(data, massive, groups, original, blind, out):
    before = read(original / "answers.json.gz")
    doc = read(blind / "case.json.gz")
    lines, truth, nested = sample(data, "test", True)
    check(
        doc["inputs"] == before["inputs"] == fingerprint(lines) and doc["names"] == before["names"],
        "different test",
    )
    counts = dictionary(groups)["counts"]
    splits = subsets(data, lines, nested)
    splits["unknown"] = [i for i, q in enumerate(lines) if any(w not in counts for w in q.terms)]
    splits["known"] = sorted(set(splits["all"]) - set(splits["unknown"]))
    pairs = [(p + "learned", p + "wide") for p in ("", "masked_", "lower_")]
    pairs += [(m, p + m) for m in READERS[:2] for p in ("masked_", "lower_")]

    def compare(field, score, summary):
        scores = {k: score(before[field][k]) for k in ("original", *READERS[:2])}
        scores.update({k: score(rows) for k, rows in doc[field].items()})
        result = {}
        for name, ids in splits.items():
            local = {k: rows[ids] for k, rows in scores.items()}
            labels = [lines[i].group for i in ids]
            result[name] = dict(
                n=len(ids),
                results={k: summary(v) for k, v in local.items()},
                paired={a + " vs " + b: paired(local[a], local[b], labels) for a, b in pairs},
            )
            print(field, name, len(ids), {k: int(v[:, 0].sum()) for k, v in local.items()})
        return result

    _, _, goals = annotated(data, "test")
    forms = dict(mtop=affected(data), massive=affected(massive))
    print("affected", forms)
    flat = compare("answers", lambda a: summarize(lines, a, truth, doc["names"]), simple)
    trees = compare("trees", lambda a: assessment.score(lines, freeze(a), goals), assessment.simple)
    write(out / "results.json", dict(forms=forms, flat=flat, trees=trees))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True)
    for fn, names in (
        (predict, "binary data base observed groups trained retrained out"),
        (assess, "data massive groups original blind out"),
    ):
        cmd = sub.add_parser(fn.__name__)
        cmd.set_defaults(fn=fn)
        for name in names.split():
            cmd.add_argument(name, type=Path)
    opt = vars(p.parse_args())
    opt.pop("fn")(**opt)
