"""From two physical decisions to two quoted facts and one sentence."""

import argparse
from dataclasses import replace
from pathlib import Path
import numpy as np
from answer_memory import corpus, decode, encode, lessons, learn, casing, measure, audit
from binding_reader import data
from .experiment import SEEDS, Setting, settings, world, read, check
from .verify import live

BUILDINGS = "die Feuerwache|das Kulturhaus|der Sendeturm|die Jugendherberge|der Lesegarten|das Badehaus|der Kiosk|die Turnhalle|das Atelier|die Fähre|die Passage|der Kindergarten|das Aussichtshaus|die Gießerei|das Brauhaus|der Jugendclub".split(
    "|"
)
TOWNS = "Sonnenweide Lindental Riedheim Moosbach Sternental Tannfeld Kleehausen Rosengrund Westtal Lärchenau Fichtendorf Waldstetten Brunnfeld Eichenort Rosenhagen Kieselbrunn".split()
VERBS = "ausgebaut umgestaltet gestrichen gesichert".split()
NAMES = ("Fiona Amsel", "Dario Berg")
YEARS = ("1967", "2022")


def cue(index, p, q, *, label=False):
    subject = f"{BUILDINGS[index // 16]} in {TOWNS[index % 16]}"
    prompt, plan, _ = lessons.joint(
        subject,
        VERBS[(index // 4) % 4],
        NAMES[p],
        YEARS[q],
        bool(index % 2),
        novel=bool((index // 2) % 2),
    )
    target = lessons.realize(plan, prompt.evidence) if label else ""
    return corpus.Case(f"{index}-{p}-{q}", "", "integration", prompt, target)


def collect(model, trained, binary, out, device):
    encode.prepare(device)
    enc = encode.Encoder(model, device)
    net, fit = learn.restore(trained / "both-11701", device)
    rows = [cue(i, p, q) for i in range(256) for p in range(2) for q in range(2)]
    features = enc.features([r.prompt for r in rows])
    with decode.bridge(binary) as proc:
        result = decode.write_batch(
            net, rows, features, fit["lex"], fit["vocab"], "both", proc, device=device
        )
    for row, w in zip(rows, result, strict=True):
        check(not row.target and not row.plan, "reference exposed")
        audit.one(row, w, fit["lex"], True)
    data.write(
        out / "sentences.json",
        dict(
            inputs=encode.fingerprint(rows),
            trace=data.digest(binary),
            weights=fit["weights"],
            responses=result,
        ),
    )


def recheck(raw, base, blind, table):
    real = corpus.german(raw, base, "test", labels=True)
    stats = {}
    for key, rows in [
        ("real", real),
        ("known", lessons.samples("test")),
        ("novel", lessons.samples("test", novel=True)),
        ("flip", lessons.samples("test", flip=True)),
        ("shift", lessons.samples("test", shift=True)),
    ]:
        scores = []
        for r, w in zip(rows, data.read(blind / key / "both-11701.json")["items"], strict=True):
            check(w["key"] == r.key, "prompt mismatch")
            s, n = casing.apply(w, table)
            scores.append(
                dict(
                    edited=int(n > 0),
                    raw_exact=int(corpus.words(r.target) == corpus.words(w["sentence"])),
                    **measure.score(s, r.target),
                )
            )
        stats[key] = {k: float(np.mean([s[k] for s in scores])) for k in scores[0]}
    return stats


def truth(seed, corrected):
    w = world(seed)
    y = np.array(w["labels"])
    if corrected:
        y[w["change"]] = 1 - y[w["change"]]
    return y


def integrate(raw, base, blind, folder, out):
    table = casing.train(raw, base)
    data.write(out / "case.json", table)
    records = data.read(out / "sentences.json")["responses"]
    lookup = {}
    for w in records:
        i, p, q = map(int, w["key"].split("-"))
        r = cue(i, p, q)
        t, _ = casing.apply(w, table)
        check(
            all(
                t[piece["start"] : piece["end"]] == r.prompt.evidence[piece["kind"] - 1]
                for piece in w["pieces"]
                if piece["kind"] in (1, 2)
            ),
            "altered evidence",
        )
        lookup[i, p, q] = (w["sentence"], t)
    check(len(lookup) == 1024, "choices")
    m = Setting()
    variants = dict(
        separate=replace(m, joint=False),
        joint=m,
        adaptive=replace(m, rate="adaptive"),
        selective=replace(m, bins=16),
        selective_adaptive=replace(m, bins=16, rate="adaptive"),
    )
    details = []
    for a, b in zip(SEEDS[::2], SEEDS[1::2], strict=True):
        first = read(folder / f"{a}.json.gz")
        second = read(folder / f"{b}.json.gz")
        for label, spec in variants.items():
            pos = list(settings()).index(spec)
            x, y = [live(entries[pos]).astype(int) for entries in (first, second)]
            for phase, index in (("after_B", 1), ("revised", 4)):
                ta, tb = truth(a, index == 4), truth(b, index == 4)
                for i, (p, q) in enumerate(zip(x[index], y[index], strict=True)):
                    raw_text, text = lookup[i, p, q]
                    target = cue(i, ta[i], tb[i], label=True).target
                    details.append(
                        dict(
                            pair=a,
                            variant=label,
                            phase=phase,
                            stimulus=i,
                            person=int(p == ta[i]),
                            year=int(q == tb[i]),
                            facts=int(p == ta[i] and q == tb[i]),
                            quoted=int(NAMES[p] in text and YEARS[q] in text),
                            raw=int(corpus.words(raw_text) == corpus.words(target)),
                            sentence=int(corpus.words(text) == corpus.words(target)),
                        )
                    )
    summary = {}
    for label in variants:
        summary[label] = {}
        for phase in ("after_B", "revised"):
            group = [x for x in details if x["phase"] == phase and x["variant"] == label]
            check(len(group) == 2048, "coverage")
            summary[label][phase] = {
                k: sum(r[k] for r in group)
                for k in ("person", "year", "facts", "quoted", "raw", "sentence")
            }
    data.write(out / "detail.json", details)
    data.write(
        out / "report.json", dict(n=2048, results=summary, posthoc=recheck(raw, base, blind, table))
    )
    print("joint", summary["joint"], flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("model", "trained", "binary", "raw", "base", "blind", "folder", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("--device", choices=["cpu", "cuda"], default="cpu")
    args = p.parse_args()
    collect(args.model, args.trained, args.binary, args.out, args.device)
    integrate(args.raw, args.base, args.blind, args.folder, args.out)
