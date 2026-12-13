"""Train the role reader with initial, deployed and stationary assignments."""

import argparse
from pathlib import Path
from capability_lab.experiment import check, read, save, signature
from corroboration.evaluate import read as load, write
from role_feedback.assessment import paired, simple, summarize
from role_feedback.corpus import fingerprint, sample, subsets
from segment_memory import assessment
from segment_memory.trees import annotated, freeze
from . import train
from .bound import versions
from .currents import combine, observe, restore
from .features import dictionary
from .study import MATCHED, nested_outputs

STAGES = ("first", "pair", "stable")


def fit(binary, data, context, groups, stable, trained, out):
    mappings = versions(groups, stable)
    base = dictionary(groups)
    record = load(trained / "readers.json")
    result = {}
    for stage in STAGES:
        target = out / stage
        target.mkdir()
        bank = dict(base, groups=mappings[stage])
        save(target / "words.json.gz", bank)
        write(target / "groups.json", dict(dictionary=signature(bank)))
        train.run(binary, data, context, target, target, readers=("learned",))
        info = load(target / "readers.json")
        check(all(info[k] == record[k] for k in ("plain", "context", "order")), "changed controls")
        if stage == "pair":
            check(
                info["files"]["learned"] == record["files"]["learned"]
                and (target / "learned.json.gz").read_bytes()
                == (trained / "learned.json.gz").read_bytes(),
                "failed to reproduce step 16",
            )
        result[stage] = dict(
            size=len(set(map(tuple, bank["groups"].values()))), summary=info["files"]["learned"]
        )
        print(stage, result[stage], flush=True)
    write(out / "stages.json", result)


def predict(binary, data, base, observed, series, original, out):
    lines, truth, rows, config, old = restore(data, observed, "test")
    before = read(original / "answers.json.gz")
    check(truth is None and before["inputs"] == fingerprint(lines), "changed sample")
    ids = [row[0] for row in rows]
    answers = {}
    files = load(series / "stages.json")
    for stage in STAGES:
        model = series / stage
        fileset = load(model / "readers.json")
        check(files[stage]["summary"] == fileset["files"]["learned"], "changed series")
        values = observe(binary, model, fileset, config, lines, ids, dictionary(model), "learned")
        answers[stage] = combine(lines, ids, config, old, values, *MATCHED)
        check([row[0] for row in answers[stage]] == ids, "intent drift")
        print(stage, len(answers[stage]), flush=True)
    check(answers["pair"] == before["answers"]["learned"], "step 16 drift")
    trees = {}
    if data.is_file():
        trees = nested_outputs(binary, base / "model", lines, config, answers)
        check(signature(trees["pair"]) == signature(before["trees"]["learned"]), "tree drift")
    save(
        out / "stages.json.gz",
        dict(inputs=fingerprint(lines), names=config["intents"], answers=answers, trees=trees),
    )


def assess(data, blind, out):
    lines, truth, nested = sample(data, "test", True)
    doc = read(blind / "stages.json.gz")
    check(fingerprint(lines) == doc["inputs"], "changed test")

    def compare(field, score, aggregate):
        scores = {stage: score(doc[field][stage]) for stage in STAGES}
        result = {}
        for name, ids in subsets(data, lines, nested).items():
            labels = [lines[i].group for i in ids]
            rows = {s: v[ids] for s, v in scores.items()}
            result[name] = dict(
                results={s: aggregate(v) for s, v in rows.items()},
                paired={
                    a + " vs " + b: paired(rows[a], rows[b], labels)
                    for j, a in enumerate(STAGES)
                    for b in STAGES[:j]
                },
            )
            print(field, name, result[name]["results"])
        return result

    results = dict(
        flat=compare("answers", lambda a: summarize(lines, a, truth, doc["names"]), simple)
    )
    if data.is_file():
        _, _, goals = annotated(data, "test")
        results["trees"] = compare(
            "trees", lambda t: assessment.score(lines, freeze(t), goals), assessment.simple
        )
    write(out / "results.json", results)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True)
    for fn, names in (
        (fit, "binary data context groups stable trained out"),
        (predict, "binary data base observed series original out"),
        (assess, "data blind out"),
    ):
        cmd = sub.add_parser(fn.__name__)
        cmd.set_defaults(fn=fn)
        for name in names.split():
            cmd.add_argument(name, type=Path)
    opt = vars(p.parse_args())
    opt.pop("fn")(**opt)
