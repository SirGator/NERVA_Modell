"""Zwei frische Netze erhalten Unterricht, dann erzeugen zwei Motorentscheidungen eine Antwort."""

import argparse
import json
import os
from pathlib import Path
import subprocess
from . import choice, hierarchy
from .experiment import check


def evidence(seed, i, item, mode):
    states = choice.decode_record(seed, item)
    value = int(states[mode][i])
    a, b, u, v = hierarchy.partition(seed)
    kind = "A" if i in a else "B" if i in b else "neu"
    if kind == "neu":
        check(i in u + v, "Unklare Zuordnung")
    # Ground truth is attached only after both motor choices have been made.
    rule = hierarchy.labels(seed, "rule")[i]
    exception = i in choice.exceptions(seed)
    return dict(
        ausgang=value,
        unterricht=kind,
        abweichend=exception,
        ziel_falls_ausnahme=rule ^ int(exception),
        ziel_falls_lehrfehler=rule,
        beide_stufen=states["mixed"][i].item(),
        spannung=item["simulation"]["states"][1]["volts"][i][:4],
        impulsmaske=item["spikes"][0][i],
    )


def run(binary, writer_home, start, index, mode, nosentence):
    seeds = (start, start + 1)
    records = choice.collect(binary, seeds)
    choices = [evidence(s, index, records[str(s)], mode) for s in seeds]
    report = dict(
        reiz=index,
        x=index // 16,
        y=index % 16,
        startwert=start,
        verfahren=mode,
        person=choices[0],
        jahr=choices[1],
        entwurf=None,
    )
    p, q = [v["ausgang"] for v in choices]
    if min(p, q) < 0 or nosentence:
        return report
    from answer_memory import ask, encode
    from .joint import cue

    encode.prepare("cpu")
    r = cue(index, p, q)
    check(not r.target and not r.plan, "unzulässiges Ziel")
    text, changes, raw = ask.draft(writer_home, r.prompt.questions, r.prompt.evidence)
    report.update(
        fragen=r.prompt.questions,
        werte=r.prompt.evidence,
        entwurf=text,
        roh=raw["sentence"],
        schreibweisen=changes,
    )
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--startwert", type=int, default=12301)
    parser.add_argument("--reiz", type=int, default=0, help="Zahl von 0 bis 255")
    parser.add_argument(
        "--ausgabe", choices=("hemmung", "summe", "unten", "oben", "getrennt"), default="hemmung"
    )
    parser.add_argument(
        "--ohne-satz", action="store_true", help="Nur das lokale Impulsnetz verwenden"
    )
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    if not 0 <= args.reiz < 256:
        parser.error("--reiz muss zwischen 0 und 255 liegen")
    mode = dict(hemmung="inhibited", summe="mixed", unten="lower", oben="upper", getrennt="cut")[
        args.ausgabe
    ]
    try:
        report = run(
            Path(os.environ["NERVA_LAB"]),
            Path(os.environ.get("NERVA_WRITER", ".")),
            args.startwert,
            args.reiz,
            mode,
            args.ohne_satz,
        )
    except (ValueError, KeyError, OSError, subprocess.SubprocessError) as e:
        parser.error(str(e))
    if args.json:
        print(json.dumps(report, ensure_ascii=False))
        return
    print(f"Künstliche Lernaufgabe · Reiz {args.reiz} · {args.ausgabe}")
    if not args.ohne_satz:
        print(report["entwurf"] or "Keine eindeutige oder abgeschlossene Antwort.")
    for key in ("person", "jahr"):
        d = report[key]
        learned = "ohne Unterricht" if d["unterricht"] == "neu" else "aus Block " + d["unterricht"]
        predicted = "unentschieden" if d["ausgang"] < 0 else str(d["ausgang"])
        print(
            f"{key.title()} · {learned} · Wahl {predicted} · Ziel bei gültiger Ausnahme {d['ziel_falls_ausnahme']} · Ziel bei Lehrfehler {d['ziel_falls_lehrfehler']}"
        )
    if not args.ohne_satz:
        print(
            "Die Verbindung zwischen Ausgang und Wort ist vorgegeben. Namen und Ereignisse sind erfunden."
        )


if __name__ == "__main__":
    main()
