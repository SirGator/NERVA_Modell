"""Neuer Unterricht, Rückfrage und erneuter Abruf ohne Hilfe."""

import argparse
import json
import os
from pathlib import Path
import subprocess
from capability_lab.choice import collect, selection
from .active import ask, phase, target
from .synapses import learn
from .writeback import loop


def extract(seed, index, world, branch, side):
    readings = world["arms"][2 if branch == "kopie" else side]
    early = selection(readings["motor"][0])
    after = selection(
        readings["motor"][{"gezielt": 1, "breit": 2, "kopie": 1, "dreifach": 4}[branch]]
    )
    reports = [r[1:] for r in readings["plan"]["observed"] if r[0] == index]
    return dict(
        vorher=int(early[index]),
        nachher=int(after[index]),
        rueckfrage=bool(world["mask"][index]),
        meldungen=reports,
        impulse=readings["states"]["silent"]["volts"][index][:4],
        abruf=readings["states"][
            "late"
            if branch != "breit" and branch != "dreifach"
            else "all"
            if branch == "breit"
            else "all3"
        ]["volts"][index][:4],
        pruefziel=target(seed, side)[0][index],
    )


def simulate(binary, start, index, branch, side):
    seeds = (start, start + 1)
    original = collect(binary, seeds)
    masks = ask(binary, original, seeds)
    states = learn(binary, [(8, phase(seed)[1]) for seed in seeds])
    evidence = []
    for seed, mask, fit in zip(seeds, masks, states, strict=True):
        item = loop(binary, seed, original[str(seed)], mask, fit)
        evidence.append(extract(seed, index, item, branch, side))
    return dict(
        reiz=index, startwert=start, welt=side, lernen=branch, person=evidence[0], jahr=evidence[1]
    )


def sentences(info, writer):
    from answer_memory import ask as compose, encode
    from capability_lab.joint import cue

    encode.prepare("cpu")
    cache = {}
    for state in ("vorher", "nachher"):
        bits = tuple(info[key][state] for key in ("person", "jahr"))
        if min(bits) < 0:
            info[state] = None
        else:
            if bits not in cache:
                x = cue(info["reiz"], *bits)
                phrase, _, _ = compose.draft(writer, x.prompt.questions, x.prompt.evidence)
                cache[bits] = phrase
            info[state] = cache[bits]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--reiz", type=int, default=4, help="Zahl von 0 bis 255")
    p.add_argument("--startwert", type=int, default=12601)
    p.add_argument("--welt", type=int, choices=[0, 1], default=0)
    p.add_argument("--lernen", choices=["gezielt", "breit", "dreifach", "kopie"], default="gezielt")
    p.add_argument("--ohne-satz", action="store_true")
    p.add_argument("--json", action="store_true")
    args = p.parse_args()
    if not 0 <= args.reiz <= 255:
        p.error("Reiz muss zwischen 0 und 255 liegen")
    try:
        info = simulate(
            Path(os.environ["NERVA_LAB"]), args.startwert, args.reiz, args.lernen, args.welt
        )
        if not args.ohne_satz:
            sentences(info, Path(os.environ["NERVA_WRITER"]))
    except (ValueError, KeyError, OSError, subprocess.SubprocessError) as e:
        p.error(str(e))
    if args.json:
        print(json.dumps(info, ensure_ascii=False))
        return
    print(f"Fiktive Lernaufgabe · Reiz {args.reiz} · Welt {args.welt} · {args.lernen}")
    if not args.ohne_satz:
        for state, when in [
            ("vorher", "Vor der Rückfrage"),
            ("nachher", "Späterer Abruf ohne Quellen"),
        ]:
            print(when + "\n" + (info[state] or "Keine eindeutige oder abgeschlossene Antwort."))
    for name in ("person", "jahr"):
        d = info[name]
        print(
            f"{name.capitalize()} · {len(d['meldungen'])} Beobachtungen · Wahl {d['vorher']} → {d['nachher']} · Prüfziel {d['pruefziel']}"
        )
    print(
        "Zwei simulierte Netze, feste Zuordnung der Ausgänge zu Werten. Die Ereignisse sind erfunden."
    )


if __name__ == "__main__":
    main()
