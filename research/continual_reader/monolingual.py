"""Independently reproduce a single-language reader with the same teaching protocol."""

import argparse
from pathlib import Path
from allocation.corpus import draw
from capability_lab.experiment import check, save, signature
from clarification.crossfit import probe
from corroboration.evaluate import write
from role_feedback.context import classifier, offer
from role_feedback.fit import summary
from role_memory.train import fold_predictions
from role_memory.corpus import encode
from category_memory.learn import profiles, learn, SIZES
from category_memory.features import dictionary, lexical, categorical, WIDTH, ADDED
from category_memory.train import encode_all, fit
from .corpus import LANGUAGES, training, sample


def groups(binary, data, lang, out):
    lines, _ = sample(data, lang, "train")
    sentences = [q.terms for q in lines]
    counts, words, vocab, cues = profiles(sentences)
    records = [learn(binary, words, counts, cues, len(vocab), n) for n in SIZES]
    assignment = {w: [r["frames"][-1]["labels"][i] for r in records] for i, w in enumerate(words)}
    bank = dict(source=signature(sentences), counts=counts, groups=assignment, sizes=SIZES)
    save(out / "words.json.gz", bank)
    save(out / "learning.json.gz", dict(words=words, vocab=vocab, cues=cues, records=records))
    write(
        out / "groups.json",
        dict(dictionary=signature(bank), sizes=[len(lines), len(counts), len(words), len(vocab)]),
    )
    print("groups", len(words), len(vocab))


def intent(binary, data, lang, out):
    lines, names, _, truth = training(data, lang)
    targets = {k: y for k, (y, _) in truth.items()}
    split = {q.group: int(draw(q.group, 14002), 16) % 8 for q in lines}
    folds = []
    for i in range(8):
        seen = [q for q in lines if split[q.group] != i]
        held = [q for q in lines if split[q.group] == i]
        check(held and {q.group for q in seen}.isdisjoint(q.group for q in held), "fold leak")
        model = classifier(binary, seen, names, targets)
        predictions = {
            q.key: offer(v)[0] for q, v in zip(held, probe(binary, model, held), strict=True)
        }
        folds.append(dict(id=i, predictions=predictions, course=model["training"]))
        print("fold", i, len(predictions), flush=True)
    save(out / "contexts.json.gz", folds)
    model = classifier(binary, lines, names, targets)
    save(out / "best.json.gz", model)
    print("intent", summary(model))


def reader(binary, data, lang, context, words, out):
    lines, intents, roles, truth = training(data, lang)
    ids = fold_predictions(context, lines)
    bank = dictionary(words)
    check(bank["source"] == signature([q.terms for q in lines]), "different vocabulary")
    order = [
        sorted(range(len(lines)), key=lambda i: draw(lines[i].key, 17021 + j)) for j in range(8)
    ]
    targets = [encode(q, truth[q.key][1], roles) for q in lines]
    base, plain = encode_all(lines, ids, lexical, bank["counts"], WIDTH)
    extra, active = encode_all(lines, ids, categorical, bank["groups"], ADDED)
    check((len(base), len(extra)) == (WIDTH, ADDED), "feature capacity")
    net, stats = fit(binary, base, plain, extra, active, intents, "learned", roles, order, targets)
    save(out / "learned.json.gz", net)
    write(
        out / "readers.json",
        dict(
            source=signature(bank),
            context=signature(ids),
            plain=len(base),
            order=signature(order),
            files=dict(learned=summary(net)),
            updates=dict(learned=stats),
        ),
    )
    print("roles", summary(net), stats[-1])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True)
    for fn, names in (
        (groups, "binary data lang out"),
        (intent, "binary data lang out"),
        (reader, "binary data lang context words out"),
    ):
        cmd = sub.add_parser(fn.__name__)
        cmd.set_defaults(fn=fn)
        for name in names.split():
            if name == "lang":
                cmd.add_argument(name, choices=LANGUAGES)
            else:
                cmd.add_argument(name, type=Path)
    opt = vars(p.parse_args())
    opt.pop("fn")(**opt)
