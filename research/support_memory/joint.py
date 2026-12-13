"""An integrated routing, reading and release path shared by evaluation and the CLI."""

from pathlib import Path
import argparse
from capability_lab.experiment import signature, check, read, save
from event_memory.network import load_net
from event_memory.trial import SCALE
from revision_memory.extract import suggest
from revision_memory.passages import extract
from revision_memory.course import digest
from .cues import views
from .readers import rows_for_text
from .learning import model_from, probe
from .regions import choices, style
from .specialist import local
from .release import score, top
from .corpus import inputs


def run(binary, old, extra, cache, main, gate, new, special, x):
    df = read(cache / "frequency.json.gz")
    value = signature(df)
    margins = choices(binary, gate, df, x)
    result = [None] * len(x)
    for adapted in (False, True):
        ids = [i for i, v in enumerate(margins) if (v > 0) == adapted]
        if not ids:
            continue
        items = [x[i] for i in ids]
        if adapted:
            net = load_net(new, "continued")
            check(net["kind"] == "continued", "expected continuation")
            tips = suggest(binary, net, items)
            bits = [local(q, t, df) for q, t in zip(items, tips, strict=True)]
            verifier = model_from(special, "specialist", "reviews_train", value)
            spans = [t["spans"][0] for t in tips]
        else:
            tips, rows = rows_for_text(binary, old, extra, items)
            bits = [
                sorted(views(q, t, r, df)[0]["selected"])
                for q, t, r in zip(items, tips, rows, strict=True)
            ]
            verifier = model_from(main, "selected", "second", value)
            spans = [t["spans"][r["pick"]] for t, r in zip(tips, rows, strict=True)]
        for i, span, volts in zip(ids, spans, probe(binary, verifier, bits), strict=True):
            result[i] = dict(
                span=span,
                gate=margins[i],
                reader="reviews" if adapted else "article",
                volts=volts,
                margin=score(volts),
            )
    check(all(result), "routing incomplete")
    return result


def display(x, rows, k=None, always=False):
    check(not (always and k is not None), "Nur eine Ausgaberegel wählen")
    mask = (
        top([v["margin"] for v in rows], k)
        if k is not None
        else [always or v["margin"] > 0 for v in rows]
    )
    result = []
    for q, r, m in zip(x, rows, mask, strict=True):
        a, b = r["span"]
        candidate = extract(q, r["span"])
        start = q["offsets"][a][0]
        end = q["offsets"][b - 1][1]
        check(q["text"][start:end] == candidate, "invalid offsets")
        result.append(
            dict(
                question=q["question"],
                answer=candidate if m else None,
                candidate=candidate,
                start=start if m else None,
                end=end if m else None,
                reader=r["reader"],
                route_value=r["gate"] / SCALE,
                difference=r["margin"] / SCALE,
                correct_signal=r["volts"][0],
                absent_signal=r["volts"][1],
            )
        )
    return result


def freeze(binary, old, extra, data, cache, main, gate, new, special, decision, region, part, out):
    x = inputs(old, data, part)
    rows = run(binary, old, extra, cache, main, gate, new, special, x)
    stored = read(region / (part + "_regions.json.gz"))
    v = read(decision / (part + "_decisions.json.gz"))
    check(stored["digest"] == v["ids"] == digest(x), "prior mismatch")
    df = read(cache / "frequency.json.gz")
    for j, r in enumerate(rows):
        check(r["gate"] == stored["margins"][j], "different gate")
        if r["gate"] > 0:
            check(r["span"] == stored["spans"]["continued"][j], "different continuation")
        else:
            check(r["volts"] == v["volts"]["selected"][j], "different evidence")
    save(
        out / (part + "_joint.json.gz"),
        dict(digest=digest(x), rows=rows, style=[signature(style(q, df)) for q in x]),
    )
    print(part, len(rows), sum(r["margin"] > 0 for r in rows), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in (
        "binary",
        "old",
        "extra",
        "data",
        "cache",
        "main",
        "gate",
        "new",
        "special",
        "decision",
        "region",
        "part",
        "out",
    ):
        p.add_argument(key, type=str if key == "part" else Path)
    freeze(**vars(p.parse_args()))
