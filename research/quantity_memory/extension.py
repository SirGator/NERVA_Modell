"""Compare fixed readers, extra lessons and the source switch without test feedback."""

import argparse
import json
from pathlib import Path
from capability_lab.experiment import read, save, signature, check
from corroboration.evaluate import write
from .ask import read as paragraph
from .assess import reference
from . import school, probe, corpus
from .arithmetic import correct, choose
from .reference import select
from .metric import grade
from .predict import winner


def alternatives(binary, folder, x, before):
    result = {"before": before}
    for model in ("natural", "extended"):
        outputs = choose(binary, folder, x, before, model)
        result[model] = [r["answer"] for r in outputs]
        result[model + "_raw"] = [(r["raw"] or {}).get("answer", "") for r in outputs]
    return result


def compare(hits):
    return {
        k: dict(
            n=len(v),
            hits=sum(v),
            won=sum(b and not a for a, b in zip(hits["before"], v, strict=True)),
            lost=sum(a and not b for a, b in zip(hits["before"], v, strict=True)),
        )
        for k, v in hits.items()
    }


def evaluate(binary, revision, reader, study, folder, school_data, raw, ref, pairs, judge, out):
    x = school.exam(school_data)
    old = [r["answer"] for r in paragraph(binary, revision, reader, study, x)]
    responses = alternatives(binary, folder, x, old)
    save(out / "short.json.gz", dict(items=signature(x), answers=responses))
    targets = school.labels(school_data)
    hits = {
        k: [int(correct(a, b)) for a, b in zip(v, targets, strict=True)]
        for k, v in responses.items()
    }
    stats = {"school": compare(hits)}
    subset = select(x, 128)
    indices = [x.index(q) for q in subset]
    external = reference(ref, subset)
    short = {k: [v[i] for i in indices] for k, v in hits.items()}
    short["qwen"] = [
        int(len(v) == 1 and correct(v[0], targets[i]))
        for i, v in zip(indices, external, strict=True)
    ]
    stats["sample"] = compare(short)
    print("short", stats, flush=True)
    x = probe.items()
    doc = read(pairs / "probe.json.gz")
    check(doc["digest"] == signature(x), "different interventions")
    before = [winner(r)["answer"] for r in doc["rows"]]
    options = alternatives(binary, folder, x, before)
    traces = json.loads((pairs / "traces.json").read_bytes())
    totals = {}
    for t in traces:
        i = t["index"]
        label = t["group"]
        rows = totals.setdefault(label, {k: [] for k in options})
        for k, v in options.items():
            rows[k].append(int(correct(v[i], t["target"]) and correct(v[i + 4], t["changed"])))
    stats["interventions"] = {k: compare(v) for k, v in totals.items()}
    save(out / "changes.json.gz", dict(items=signature(x), answers=options))
    for part in corpus.EXAMS:
        x = corpus.questions(reader / "data", part)
        rows = read(judge / (part + "_graded.json.gz"))["rows"]
        check([q["uid"] for q in x] == [r["uid"] for r in rows], "different order")
        old = [r["answers"]["latent"] for r in rows]
        choices = choose(binary, folder, x, old)
        gold = corpus.exam(raw, part, x)
        options = dict(before=old, extended=[c["answer"] for c in choices])
        stats[part] = compare(
            {
                k: [grade([a], b)[0] for a, b in zip(v, gold, strict=True)]
                for k, v in options.items()
            }
        )
        stats[part]["switched"] = sum(c["selected"] for c in choices)
        save(out / (part + "_changes.json.gz"), dict(items=signature(x), choices=choices))
    write(out / "combined.json", stats)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for k in "binary revision reader study folder school_data raw ref pairs judge out".split():
        parser.add_argument(k, type=Path)
    evaluate(**vars(parser.parse_args()))
