"""Learn on reviews and preserve the original reader as a separately gated memory."""

import argparse
from pathlib import Path
import random
from capability_lab.choice import call
from capability_lab.experiment import signature, save, read, check
from event_memory.network import batch, load_net, save_net
from revision_memory.course import digest
from revision_memory.passages import train_span
from .cues import shared, addresses, bucket
from .corpus import inputs, labels
from .learning import fit, probe, model_from
from .readers import restore
from .release import score


def exact_span(q, g):
    for a in g["answers"]:
        text = a["text"]
        start = q["text"].find(text)
        while start >= 0:
            s = train_span(q, dict(answers=[dict(answer_start=start, text=text)]))
            if s:
                return s
            start = q["text"].find(text, start + 1)
    return None


def train(binary, old, data, out, kind):
    x = inputs(old, data, "reviews_train")
    y = labels(old, data, "reviews_train", x)
    save_net(out, kind, train_reader(binary, old, x, y, kind))


def train_reader(binary, old, x, y, kind):
    pairs = [(q, exact_span(q, g)) for q, g in zip(x, y, strict=True) if g["present"]]
    items, spans = zip(*((q, s) for q, s in pairs if s is not None), strict=True)
    job = dict(op="events", batch=batch(items), targets=spans, epochs=2)
    if kind == "continued":
        first = load_net(old / "extract", "extract")
        check(first["task"] == "extract" and first["width"] == 262144, "old reader mismatch")
        job.update(phase="continue_extract", state=first["state"])
    else:
        check(kind == "separate", "unknown region")
        job.update(phase="train", task="extract", width=262144)
    (result,) = call(binary, "allocate", [job])
    check(
        result["state"]["outputs"] == 3 and len(result["state"]["rows"]) == 262144, "region shape"
    )
    print(kind, len(items), len(pairs), result["stats"], flush=True)
    return dict(
        task="extract",
        kind=kind,
        course=signature(job),
        examples=signature([digest(items), spans]),
        width=262144,
        **result,
    )


def style(q, df):
    a, b, _, _ = shared(q["question"], q["tokens"], df)
    w = q["tokens"]
    observed = [f"style={v.casefold()}" for v in w[:160]]
    for j, c in enumerate(["!", "?", ".", ",", "'", "I", "my", "we", "it", "The"]):
        observed.append(f"use{j}={bucket(w.count(c))}")
    return sorted(a | b | addresses(observed))


def teach_gate(binary, old, data, cache, out):
    df = read(cache / "frequency.json.gz")
    new = inputs(old, data, "reviews_train")
    prior = sorted(inputs(old, data, "second"), key=lambda q: signature([22004, q["key"]]))[
        : len(new)
    ]
    check(len(prior) == len(new), "unbalanced course")
    bits = [style(q, df) for q in prior + new]
    # Channel 0 selects the review reader. Equality keeps the old reader.
    net = fit(
        binary,
        "domains",
        "route",
        bits,
        ["absent"] * len(prior) + ["correct"] * len(new),
        signature(df),
    )
    save_net(out, "route", net)


def choices(binary, gate, df, x):
    net = model_from(gate, "route", "domains", signature(df))
    return [score(pair) for pair in probe(binary, net, [style(v, df) for v in x])]


def selected(binary, net, x):
    check(net["task"] == "extract", "requires extraction weights")
    rows = []
    for i in range(0, len(x), 3000):
        job = dict(
            op="events",
            phase="predict",
            task="extract",
            batch=batch(x[i : i + 3000]),
            details=False,
            state=net["state"],
        )
        (res,) = call(binary, "allocate", [job])
        rows.extend(s["span"] for s in res)
    check(len(rows) == len(x), "regions incomplete")
    return rows


def combine(original, adapted, gate):
    return [b if d > 0 else a for a, b, d in zip(original, adapted, gate, strict=True)]


def apply(binary, old, extra, data, reader, cache, first, second, gate, part, out):
    x, t, _ = restore(old, extra, data, part, reader)
    df = read(cache / "frequency.json.gz")
    margins = choices(binary, gate, df, x)
    old_spans = [v["spans"][0] for v in t]
    variants = {"original": old_spans}
    perm = margins.copy()
    random.Random(22009).shuffle(perm)
    examples = []
    for folder, name in [(first, "continued"), (second, "separate")]:
        net = load_net(folder, name)
        check(net["kind"] == name, "wrong region")
        examples.append(net["examples"])
        spans = selected(binary, net, x)
        variants[name] = spans
        variants[name + "_gate"] = combine(old_spans, spans, margins)
        variants[name + "_flipped"] = combine(
            old_spans, spans, [1 if v <= 0 else -1 for v in margins]
        )
        variants[name + "_random"] = combine(old_spans, spans, perm)
    check(examples[0] == examples[1], "unequal region courses")
    print(part, len(x), sum(v > 0 for v in margins), flush=True)
    save(
        out / (part + "_regions.json.gz"),
        dict(digest=digest(x), margins=margins, spans=variants, examples=examples[0]),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    subs = p.add_subparsers(required=True)
    for fn, names in (
        (train, "binary old data out kind"),
        (teach_gate, "binary old data cache out"),
        (apply, "binary old extra data reader cache first second gate part out"),
    ):
        s = subs.add_parser(fn.__name__)
        s.set_defaults(run=fn)
        for k in names.split():
            s.add_argument(k, type=str if k in ("kind", "part") else Path)
    args = vars(p.parse_args())
    args.pop("run")(**args)
