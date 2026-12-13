"""Make a separate CLI bundle for the optional coarser counter, preserving the primary model."""

import argparse
from pathlib import Path
import shutil
from capability_lab.experiment import check, read, save, signature
from corroboration.evaluate import read as load, write
from role_feedback.ask import parse_text
from role_feedback.corpus import fingerprint
from .application import identify, spans
from .boundaries import automatic
from .corpus import LANGUAGES, sample
from .index import infer, pack
from .inference import resumed


def package(stored, source, bank, experiment, out):
    info = load(source / "selection.json")
    config = load(experiment / "training.json")
    decision = load(experiment / "decision.json")
    check(
        config["method"] == "coarse"
        and config["divisor"] == 16
        and info["previous"]
        == decision["order"]
        == load(stored / "design.json")["previous"]
        == read(bank / "boundaries.json.gz")["previous"],
        "different experiment",
    )
    out.mkdir(mode=0o700)
    for k in ("before", "after"):
        shutil.copytree(source / k, out / k)
    shutil.copyfile(source / "selection.json", out / "selection.json")
    shutil.copyfile(bank / "boundaries.json.gz", out / "boundaries.json.gz")
    pack(out / "coarse", "coarse", resumed(stored, experiment))


def replay(binary, data, model, experiment, out):
    config = load(model / "coarse" / "config.json")
    expected = read(experiment / "answers.json.gz")
    bank = read(model / "boundaries.json.gz")
    check(
        signature(expected) == load(experiment / "decision.json")["ids"]["coarse"]
        and expected["names"] == config["intents"],
        "unexpected variant",
    )
    results = {}
    for lang in LANGUAGES:
        lines, _ = sample(data, lang, "test")
        saved = expected["parts"][lang + "_test"]
        rows, _ = infer(binary, model, lines, "coarse")
        check(
            fingerprint(lines) == saved["inputs"] and signature(rows) == signature(saved["rows"]),
            "different indexed predictions",
        )
        texts = automatic(binary, [parse_text(q.text, key=q.key) for q in lines], bank["after"])
        actual, _ = infer(binary, model, texts, "coarse")
        results[lang] = dict(
            keys=signature([q.key for q in lines]),
            answers=[
                identify(q, row, expected["names"]) for q, row in zip(texts, actual, strict=True)
            ],
        )
        print(lang, len(actual), flush=True)
    save(out / "coarse_text.json.gz", results)


def score(data, out):
    results = read(out / "coarse_text.json.gz")
    report = {}
    for lang, src in results.items():
        lines, truth = sample(data, lang, "test", True)
        check(signature([q.key for q in lines]) == src["keys"], "different order")
        n = 0
        for q, (i, a) in zip(lines, src["answers"], strict=True):
            target, marks = truth[q.key]
            n += i == target and list(map(tuple, a)) == spans(q, marks)
        report[lang] = dict(n=len(lines), full=n)
    print(report)
    write(out / "coarse_text.json", report)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True)
    for fn, params in (
        (package, "stored source bank experiment out"),
        (replay, "binary data model experiment out"),
        (score, "data out"),
    ):
        cmd = sub.add_parser(fn.__name__)
        cmd.set_defaults(fn=fn)
        for k in params.split():
            cmd.add_argument(k, type=Path)
    opt = vars(p.parse_args())
    opt.pop("fn")(**opt)
