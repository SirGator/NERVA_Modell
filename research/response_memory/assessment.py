"""Count slot plans, value recovery, utterances and blocked comparisons after freezing."""

import argparse
from pathlib import Path
import numpy as np
from sacrebleu.metrics import BLEU, CHRF

from capability_lab.experiment import check, read, signature
from corroboration.evaluate import write, read as load
from role_feedback.assessment import paired
from .corpus import goals, locate
from .order import MODES, TRACES
from .review import comparison
from .study import order_tables


def overlap(text, values):
    if not text.strip():
        return False
    if not values:
        return True
    spans = locate(text, values)
    return spans is not None and all(text[a:b] == values[j] for a, b, j in spans)


def measures(items, gold, texts):
    check(len(items) == len(gold) == len(texts), "length")
    bleu = BLEU(effective_order=False)
    chrf = CHRF()
    refs = [g["text"] for g in gold]
    values = [[v for _, v in q["frame"]["slots"]] for q in items]
    texts = [s.strip() for s in texts]
    nonempty = sum(bool(s) for s in texts)
    kept = sum(overlap(t, v) for t, v in zip(texts, values, strict=True))
    return dict(
        n=len(items),
        present=nonempty,
        values=kept,
        same=sum(a == b for a, b in zip(texts, refs, strict=True)),
        bleu=bleu.corpus_score(texts, [refs]).score,
        chrf=chrf.corpus_score(texts, [refs]).score,
    )


def emitted(out, frame, order):
    if out["origin"] == "absent":
        check(out["text"] == "" and not out["trace"], "silent")
        return False
    check(order == [i for i, a, b in out["trace"]], "unknown emission")
    pos = 0
    for i, a, b in out["trace"]:
        check(
            pos <= a < b <= len(out["text"]) and out["text"][a:b] == frame["slots"][i][1],
            "unfaithful copy",
        )
        pos = b
    return True


def diff(x, y, groups):
    return paired(
        np.asarray(x, dtype=np.int64)[:, None], np.asarray(y, dtype=np.int64)[:, None], groups
    )


def segment(ids, items, gold, doc, tables, mode):
    n = len(ids)
    group = [items[j]["group"] for j in ids]
    multi = [j for j in ids if len(items[j]["frame"]["slots"]) >= 2]
    targets = [gold[j]["order"] for j in multi]
    paths = {
        "sorted": [list(range(len(items[j]["frame"]["slots"]))) for j in multi],
        "common": [doc["rows"][j]["common"] for j in multi],
    }
    for m in MODES:
        paths[m] = [tables[m]["rows"][j]["long"] for j in multi]
    for k in TRACES:
        paths[k] = [tables[mode]["rows"][j][k] for j in multi]
    trace = {}
    hits = {}
    for k, outputs in paths.items():
        complete = [sorted(p) == list(range(len(p))) for p in outputs]
        correct = [a == b for a, b in zip(outputs, targets, strict=True)]
        trace[k] = dict(complete=sum(complete), order=sum(correct))
        hits[k] = correct
    good = {}
    texts = {}
    qs = [items[j] for j in ids]
    gs = [gold[j] for j in ids]
    for kind in ("whole", "sorted", "common", "pieces", "hybrid"):
        outs = [doc["rows"][j]["outputs"][kind] for j in ids]
        good[kind] = [bool(o["text"].strip()) for o in outs]
        texts[kind] = measures(qs, gs, [o["text"] for o in outs])
        texts[kind]["assembled"] = sum(o["assembled"] for o in outs)
    mgroups = [items[j]["group"] for j in multi]
    contrasts = (
        {
            a + " vs " + b: diff(hits[a], hits[b], mgroups)
            for a, b in (
                ("long", "common"),
                ("long", "sorted"),
                ("history", "static"),
                ("long", "short"),
            )
        }
        if multi
        else {}
    )
    return dict(
        n=n,
        multi=len(multi),
        aligned=sum(t is not None for t in targets),
        plan=trace,
        text=texts,
        contrasts=contrasts,
        more=diff(good["hybrid"], good["whole"], group),
    )


def inspect(data, mtop, base, static, history, study, external, out):
    inputs = read(base / "test.json.gz")
    report = load(study / "policy.json")
    doc = read(study / "test_responses.json.gz")
    tab = order_tables("test", inputs, static, history)
    check(
        doc["plans"] == signature(inputs)
        and doc["policy"] == signature(report)
        and doc["nets"] == {k: v["net"] for k, v in tab.items()},
        "sealed results",
    )
    truth = goals(data, mtop, "test", inputs)
    result = {}
    for j, (row, q) in enumerate(zip(doc["rows"], inputs, strict=True)):
        mode, kind = report["choices"][q["frame"]["source"]]
        check(row["choice"] == kind, "selection")
        for t, r in row["outputs"].items():
            order = (
                row["common"]
                if t in ("whole", "common")
                else (
                    list(range(len(q["frame"]["slots"])))
                    if t == "sorted"
                    else tab[mode]["rows"][j]["long"]
                )
            )
            emitted(r, q["frame"], order)
    for src, (mode, kind) in report["choices"].items():
        ids = [j for j, q in enumerate(inputs) if q["frame"]["source"] == src]
        splits = dict(
            all=ids,
            known=[j for j in ids if doc["rows"][j]["known"]],
            new=[j for j in ids if not doc["rows"][j]["known"]],
        )
        result[src] = {}
        for name, part in splits.items():
            r = segment(part, inputs, truth, doc, tab, mode)
            result[src][name] = r
            print(src, name, r["n"], r["multi"], r["plan"]["long"], r["text"][kind], flush=True)
    if external == Path("-"):
        write(out / "evaluation.json", result)
        return
    by_key = {q["key"]: i for i, q in enumerate(inputs)}
    comparison_set = comparison(base, study, external)
    result["control"] = {}
    for name, cases in (
        ("all", comparison_set),
        ("known", comparison_set[:48]),
        ("new", comparison_set[48:]),
    ):
        block = [by_key[q["key"]] for q, _ in cases]
        report = {
            k: measures(
                [inputs[i] for i in block],
                [truth[i] for i in block],
                [replies[k] for _, replies in cases],
            )
            for k in ("qwen", "nerva")
        }
        print("control", name, report)
        result["control"][name] = report
    write(out / "evaluation.json", result)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("data", "mtop", "base", "static", "history", "study", "external", "out"):
        p.add_argument(name, type=Path)
    inspect(**vars(p.parse_args()))
