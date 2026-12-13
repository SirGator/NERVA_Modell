"""Learn one answer per GermanQuAD text and measure changes on the other questions."""

import argparse
from collections import defaultdict
from pathlib import Path

import numpy as np
from passage_memory import corpus as c, measure
from document_memory import corpus as files
from context_memory import pairs, score
from . import activation, care, encoding as enc, evaluate, infer, native


MODES = (*infer.MODES, "care")


def prepare(data, out):
    rows = c.read(data, "test", True)
    by_text = defaultdict(list)
    for i, row in enumerate(rows):
        by_text[row.prompt.context].append(i)
    order = [
        min(group, key=lambda i: c.digest(rows[i].prompt.question)) for group in by_text.values()
    ]
    c.check(len(order) == 474 and len(rows) == 2204, "wrong split")
    model = enc.Encoder(data / "representation")
    texts = [enc.key(r.prompt.question) for r in rows]
    vectors = np.stack([model(q) for q in texts])
    files.write(
        out / "lessons.json",
        dict(
            questions=texts,
            indices=order,
            responses=[enc.answer(rows[i].targets[0][0]) for i in order],
        ),
    )
    np.save(out / "vectors.npy", vectors, allow_pickle=False)


def add_care(gate, conservative, bank, readings):
    cut = care.threshold(gate, conservative)
    for e, r in zip(bank["events"], readings, strict=True):
        idx = native.decide(dict(e, learned=r["potential"]), "learned", cut)
        r["choices"]["care"] = idx
        r["responses"]["care"] = None if idx is None else bank["responses"][idx]
    return readings


def run(binary, gate, conservative, folder, prepared, out):
    source = files.read(prepared / "lessons.json")
    questions = source["questions"]
    ids = source["indices"]
    vectors = np.load(prepared / "vectors.npy", allow_pickle=False)
    extra = files.read(folder / "extra.json")
    keys = files.read(folder / "keys.json")
    indices = [idx for idx, _ in extra]
    other = np.load(folder / "vectors.npy", allow_pickle=False)[indices]
    learned = [questions[i] for i in ids] + [keys[i] for i in indices]
    lookup = activation.Bank(learned, np.concatenate([vectors[ids], other]))
    events = lookup.retrieve(questions, vectors)
    bank = dict(responses=source["responses"] + [s for _, s in extra], events=events)
    record = add_care(gate, conservative, bank, infer.infer(binary, gate, bank))
    files.write(out / "bank.json", bank)
    files.write(out / "readings.json", record)


def assess(data, prepared, blind, slow, out):
    learners = files.read(prepared / "lessons.json")
    teacher = set(learners["indices"])
    records = files.read(blind / "readings.json")
    bank = files.read(blind / "bank.json")
    ref = files.read(slow / "decisions.json")
    key = files.read(slow / "audit.json")["modes"]["selected"]
    labels = c.read(data, "test", True)
    metrics = {name: [] for name in ("slow", *MODES)}
    adopted = dict.fromkeys(MODES, 0)
    changed = dict.fromkeys(MODES, 0)
    titles = []
    order = {i: j for j, i in enumerate(learners["indices"])}
    for i, (case, learnt, prior) in enumerate(zip(labels, records, ref, strict=True)):
        c.check(
            prior["key"] == pairs.address(case.prompt)
            and learners["questions"][i] == enc.key(case.prompt.question),
            "misaligned inputs",
        )
        if i in teacher:
            c.check(
                all(v == order[i] for v in learnt["choices"].values())
                and all(v == case.targets[0][0].strip() for v in learnt["responses"].values()),
                "failed to keep teaching example",
            )
            continue
        base = prior["outputs"][key]["answer"]
        titles.append(c.article(case.prompt.context))
        metrics["slow"].append(measure.credit(base, case.targets))
        for mode in MODES:
            idx = learnt["choices"][mode]
            result = learnt["responses"][mode]
            c.check((None if idx is None else bank["responses"][idx]) == result, "changed response")
            adopted[mode] += int(idx is not None)
            changed[mode] += int(result is not None and result != base)
            metrics[mode].append(measure.credit(result if idx is not None else base, case.targets))
    stats = {k: measure.mean(vals) for k, vals in metrics.items()}
    for mode in MODES:
        changed_exact = [
            x["exact"] - y["exact"] for x, y in zip(metrics[mode], metrics["slow"], strict=True)
        ]
        stats[mode].update(
            taken=adopted[mode],
            changed=changed[mode],
            lost=changed_exact.count(-1),
            gained=changed_exact.count(1),
            vs_slow=score.paired(titles, metrics[mode], metrics["slow"]),
        )
    files.write(
        out,
        dict(taught=len(teacher), other=len(titles), addresses=len(bank["responses"]), stats=stats),
    )


def retrospective(gate, conservative, folder, blind, out):
    bank = files.read(blind / "large.json")
    readings = add_care(gate, conservative, bank, files.read(blind / "large-answers.json"))
    files.write(out, evaluate.assess(folder, bank, readings, modes=MODES))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    subs = p.add_subparsers(dest="action", required=True)
    for fn, fields in (
        (prepare, "data out"),
        (run, "binary gate conservative folder prepared out"),
        (assess, "data prepared blind slow out"),
        (retrospective, "gate conservative folder blind out"),
    ):
        s = subs.add_parser(fn.__name__)
        for field in fields.split():
            s.add_argument(field, type=Path)
    opt = vars(p.parse_args())
    {f.__name__: f for f in (prepare, run, assess, retrospective)}[opt.pop("action")](**opt)
