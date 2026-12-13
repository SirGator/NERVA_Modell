"""An exploratory, coarser counter at the role stage, leaving the intent contacts fixed."""

import argparse
from fractions import Fraction
from pathlib import Path
from capability_lab.experiment import check, read, save, signature
from corroboration.evaluate import read as load, write
from role_feedback.assessment import simple, paired
from role_feedback.fit import summary
from .assessment import section
from .corpus import LANGUAGES
from .fit import adapt, schedule
from .inference import resumed, run


def train(binary, stored, roles, base, out):
    info = load(stored / "design.json")
    mem = read(stored / "memory.json.gz")
    check(signature(mem) == info["memory"], "prior changed")
    old = read(roles / "learned.json.gz")
    active = read(stored / "course.json.gz")
    prior = load(base / "training.json")
    address = read(stored / "inventory.json.gz")
    rounds = schedule(active, None)
    check(
        prior["method"] == "local"
        and prior["design"] == signature(info)
        and prior["order"] == signature(rounds)
        and summary(old) == mem["role"]
        and old["vocab"] == address["vocab"][: len(old["vocab"])],
        "different order or state",
    )
    job = dict(
        op="trajectory",
        inputs=info["features"][1],
        outputs=old["state"]["outputs"],
        predecessors=address["edges"],
        sentences=active["sentences"],
        rounds=rounds,
    )
    state, report = adapt(binary, job, old, [n // 16 for n in mem["counts"][1]], "local")
    intent = read(base / "intent.json.gz")
    check(signature(intent) == prior["intent"]["digest"], "intent changed")
    save(out / "intent.json.gz", intent)
    save(out / "role.json.gz", state)
    write(out / "training.json", prior | dict(method="coarse", role=report, divisor=16))
    print("coarse", report["contacts"], flush=True)


def predict(binary, data, stored, out):
    run(binary, data, resumed(stored, out), out)


def measure(data, policy, source, base, out, part):
    old = load(policy / "policy.json")
    raw = {
        "original": read(source / "answers.json.gz"),
        "local": read(base / "answers.json.gz"),
        "coarse": read(out / "answers.json.gz"),
    }
    ids = {k: signature(c) for k, c in raw.items()}
    names = raw["local"]["names"]
    check(
        all(old["records"][k] == ids[k] for k in ("original", "local"))
        and all(v["names"] == names for v in raw.values()),
        "answers changed",
    )
    if part == "test":
        chosen = load(out / "decision.json")
        check(chosen["ids"] == ids, "changed answers after development")
    scores = {}
    questions = {}
    for lang in LANGUAGES:
        questions[lang], _, scores[lang] = section(data, raw, names, lang, part)
    report = dict(ids=ids, order=old["order"])
    for lang in LANGUAGES:
        local = scores[lang]
        was = local["original"][:, 0]
        report[lang] = {
            k: dict(
                **simple(s),
                lost=int((was * (1 - s[:, 0])).sum()),
                won=int(((1 - was) * s[:, 0]).sum()),
            )
            for k, s in local.items()
        }
        print(lang, part, {k: v["full"] for k, v in report[lang].items()}, flush=True)
    if part == "eval":
        diff = sum(
            Fraction(report[k]["coarse"]["full"] - report[k]["local"]["full"], len(questions[k]))
            for k in LANGUAGES
        )
        report["choice"] = "coarse" if diff > 0 else "local"
        write(out / "decision.json", report)
    else:
        report["choice"] = chosen["choice"]
        for lang in LANGUAGES:
            report[lang]["contrast"] = paired(
                scores[lang]["coarse"], scores[lang]["local"], [q.group for q in questions[lang]]
            )
        pos = {q.key: i for i, q in enumerate(questions["en"])}
        idx = [pos[q.key] for q in questions["de"]]
        both = {k: (cs[:, 0] * scores["en"][k][idx, 0])[:, None] for k, cs in scores["de"].items()}
        report["both"] = {k: int(v.sum()) for k, v in both.items()}
        report["paired"] = paired(both["coarse"], both["local"], [q.group for q in questions["de"]])
        print(report["choice"], report["both"])
        write(out / "comparison.json", report)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True)
    for fn, params in (
        (train, "binary stored roles base out"),
        (predict, "binary data stored out"),
        (measure, "data policy source base out part"),
    ):
        cmd = sub.add_parser(fn.__name__)
        cmd.set_defaults(fn=fn)
        for k in params.split():
            if k == "part":
                cmd.add_argument(k, choices=("eval", "test"))
            else:
                cmd.add_argument(k, type=Path)
    opt = vars(p.parse_args())
    opt.pop("fn")(**opt)
