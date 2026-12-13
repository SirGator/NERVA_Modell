"""An optional character reader trained solely on word boundaries, in the same order."""

import argparse
from collections import Counter
from fractions import Fraction
from pathlib import Path
import re
from unicodedata import normalize

from allocation.corpus import draw
from capability_lab.choice import call
from capability_lab.experiment import check, read, save, signature
from corroboration.evaluate import write
from role_feedback.ask import parse_text
from role_feedback.corpus import Request
from .application import identify, spans
from .corpus import LANGUAGES, sample
from .index import infer
from .inference import currents
from .prepare import union, ROUNDS


def shape(ch):
    if ch.isdigit():
        return "0"
    if ch.isalpha():
        return "a"
    return " " if ch.isspace() else ch


def candidates(text):
    """Only nonspace boundaries outside uninterrupted letter and decimal runs."""
    masked = "".join(map(shape, text))
    for j in range(1, len(text)):
        a, b = text[j - 1], text[j]
        if (
            a.isspace()
            or b.isspace()
            or (a.isalpha() and b.isalpha())
            or (a.isdigit() and b.isdigit())
        ):
            continue
        cues = {""}
        for width in (1, 2, 3):
            start = max(0, j - width)
            for tag, seq in (("x", text), ("s", masked)):
                left = seq[start:j].casefold()
                right = seq[j : j + width].casefold()
                cues.update(
                    (
                        f"{tag}{width}L{left}",
                        f"{tag}{width}R{right}",
                        f"{tag}{width}B{left}\\{right}",
                    )
                )
        yield j, sorted(cues)


def ranges(q):
    def offset(i):
        return len(normalize("NFC", q.text[:i]))

    return tuple((offset(a), offset(b)) for a, b in q.offsets)


def split(q, cuts):
    offsets = []
    for run in re.finditer(r"\S+", q.text):
        start, end = run.span()
        for i in range(start + 1, end):
            if i in cuts:
                offsets.append((start, i))
                start = i
        offsets.append((start, end))
    return Request(q.key, q.text, tuple(q.text[a:b].casefold() for a, b in offsets), tuple(offsets))


def encode(addresses, cues):
    return sorted(addresses[f] for f in cues if f in addresses)


def learn(binary, lines, previous=None):
    points = []
    for q in lines:
        cuts = {a for a, _ in ranges(q)}
        for i, cues in candidates(normalize("NFC", q.text)):
            points.append((q.key + "/" + str(i), cues, int(i in cuts)))
    count = Counter(f for _, cues, _ in points for f in cues)
    lex = union(previous["vocab"] if previous else [], sorted(count))
    positions = {f: i for i, f in enumerate(lex)}
    req = dict(
        inputs=len(lex),
        lessons=[[encode(positions, c), v] for _, c, v in points],
        rounds=[
            sorted(range(len(points)), key=lambda i: draw(points[i][0], 18070 + j))
            for j in range(ROUNDS)
        ],
    )
    if previous:
        req.update(
            op="continue",
            prior=dict(state=previous["state"], counts=previous["counts"], rule="local"),
        )
    else:
        req.update(op="fit", rule="margin", outputs=2, save=True, probes=[], checkpoints=[])
    (reply,) = call(binary, "allocate", [req])
    return dict(
        vocab=lex,
        counts=[count[k] for k in lex],
        state=reply["state"],
        events=len(points),
        course=signature(req),
    )


def automatic(binary, lines, net):
    if net is None:
        return lines
    pos = {f: i for i, f in enumerate(net["vocab"])}
    coords = []
    queries = []
    for k, q in enumerate(lines):
        for j, cues in candidates(q.text):
            coords.append((k, j))
            queries.append(encode(pos, cues))
    if not queries:
        return [split(q, set()) for q in lines]
    scores = currents(binary, net["state"], queries)
    cuts = [set() for _ in lines]
    for (k, i), (no, yes) in zip(coords, scores, strict=True):
        if yes > no:
            cuts[k].add(i)
    return [split(q, c) for q, c in zip(lines, cuts, strict=True)]


def rate(binary, lines, net):
    plain = [parse_text(q.text, key=q.key) for q in lines]
    guess = automatic(binary, plain, net)
    target = [ranges(q) for q in lines]

    def hits(qs):
        return sum(q.offsets == e for q, e in zip(qs, target, strict=True))

    return dict(n=len(lines), plain=hits(plain), learned=hits(guess))


def train(binary, data, lang, out):
    saved = dict(previous=lang)
    reports = {}
    order = [lang, next(k for k in LANGUAGES if k != lang)]
    net = None
    for i, stage in enumerate(("before", "after")):
        lines, _ = sample(data, order[i], "train")
        net = learn(binary, lines, net)
        scores = {k: rate(binary, sample(data, k, "eval")[0], net) for k in order[: i + 1]}
        use = sum(Fraction(d["learned"] - d["plain"], d["n"]) for d in scores.values()) > 0
        saved[stage] = net if use else None
        reports[stage] = dict(
            lang=order[i],
            scores=scores,
            selected=use,
            events=net["events"],
            width=len(net["vocab"]),
            model=signature(net),
        )
        print(stage, reports[stage], flush=True)
    save(out / "boundaries.json.gz", saved)
    write(out / "boundary_dev.json", reports)


def predict(binary, data, model, bank, out):
    from corroboration.evaluate import read as load

    saved = read(bank / "boundaries.json.gz")
    check(load(model / "selection.json")["previous"] == saved["previous"], "wrong language order")
    results = {}
    for lang in LANGUAGES:
        lines, _ = sample(data, lang, "test")
        bare = [parse_text(q.text, key=q.key) for q in lines]
        for stage in ("before", "after"):
            texts = automatic(binary, bare, saved[stage])
            rows, docs = infer(binary, model, texts, stage)
            names = load(model / stage / "config.json")["intents"]
            check(
                all(
                    d["intent"] == (None if i is None else names[i])
                    for d, (i, _) in zip(docs, rows, strict=True)
                ),
                "presentation",
            )
            results[lang + "_" + stage] = dict(
                names=names,
                rows=rows,
                offsets=[q.offsets for q in texts],
                keys=signature([q.key for q in texts]),
            )
            print(lang, stage, len(rows), flush=True)
    save(out / "words_test.json.gz", results)


def score(data, baseline, out):
    stored = read(out / "words_test.json.gz")
    base = read(baseline / "app.json.gz")
    result = {}
    for lang in LANGUAGES:
        lines, truth = sample(data, lang, "test", True)
        for stage in ("before", "after"):
            code = lang + "_" + stage
            src = stored[code]
            check(
                signature([q.key for q in lines]) == src["keys"]
                and src["names"] == base[code]["names"],
                "different inputs",
            )
            report = dict(
                n=len(lines), plain_words=0, learned_words=0, plain=0, learned=0, lost=0, won=0
            )
            for q, a, b, off in zip(
                lines, base[code]["automatic"], src["rows"], src["offsets"], strict=True
            ):
                x = parse_text(q.text, key=q.key)
                y = split(x, {i for i, _ in off})
                check([list(v) for v in y.offsets] == off, "boundary drift")
                intent, marks = truth[q.key]
                goal = intent, spans(q, marks)
                left = identify(x, a, src["names"]) == goal
                right = identify(y, b, src["names"]) == goal
                report["plain_words"] += x.offsets == ranges(q)
                report["learned_words"] += y.offsets == ranges(q)
                report["plain"] += left
                report["learned"] += right
                report["lost"] += left and not right
                report["won"] += right and not left
            result[code] = report
            print(code, report)
    write(out / "words_test.json", result)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True)
    for fn, params in (
        (train, "binary data lang out"),
        (predict, "binary data model bank out"),
        (score, "data baseline out"),
    ):
        cmd = sub.add_parser(fn.__name__)
        cmd.set_defaults(fn=fn)
        for k in params.split():
            if k == "lang":
                cmd.add_argument(k, choices=LANGUAGES)
            else:
                cmd.add_argument(k, type=Path)
    opt = vars(p.parse_args())
    opt.pop("fn")(**opt)
