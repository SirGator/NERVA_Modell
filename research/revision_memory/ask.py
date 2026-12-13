"""Englische Fragen zum vorgegebenen Text mit einer zweiten NERVA-Auswahl."""

import argparse
import json
import os
from pathlib import Path
import re
from capability_lab.experiment import check, signature
from corroboration.evaluate import read as load
from event_memory.ask import build
from event_memory.network import load_net, words
from event_memory.trial import SCALE
from response_memory.verify import scaled
from .course import predict, RANKERS
from .decision import switch, evidence
from .extract import suggest
from .passages import passage, extract
from .prior import guess
from .joint import simultaneous
from .selective import signals

SENTENCE = re.compile(r"\w+(?:['’]\w+)*|[^\s\w]")


def prepare(text, questions, source):
    if source == "paragraph":
        row = passage(text)
        limit = 1024
    else:
        matches = list(SENTENCE.finditer(text))
        row = dict(
            text=text,
            tokens=[m[0] for m in matches],
            offsets=[[m.start(), m.end()] for m in matches],
        )
        check(row["tokens"] == words(text), "Abweichende Wortgrenzen")
        limit = 512
    check(
        0 < len(row["tokens"]) <= limit,
        f"Der Text benötigt 1 bis {limit} Wörter einschließlich Satzzeichen",
    )
    check(
        questions and all(0 < len(words(q)) <= 64 for q in questions),
        "Bitte pro Frage 1 bis 64 Wörter einschließlich Satzzeichen verwenden",
    )
    check(
        all(len(t.encode()) <= 4096 for t in row["tokens"] + words(" ".join(questions))),
        "Zu langes Wort",
    )
    return [dict(**row, question=q) for q in questions]


def readout(root, policy, mode):
    net = load_net(root / "net", mode)
    meta = policy["models"]
    check(
        net["source"] == meta["source"]
        and net["task"] == mode
        and signature(net) == meta["nets"][mode],
        "Falscher Leser",
    )
    return net


def choose_current(row, t):
    j = switch(row, t)
    vals = [scaled(x) for x in row]
    vals[0] += t
    rivals = [v for i, v in enumerate(vals) if i != j]
    gap = vals[j] - max(rivals) if rivals else None
    return j, None if gap is None else gap / (2 * SCALE)


def outputs(binary, root, old, extra, x, source, mode, joint=False):
    check(not joint or source != "paragraph", "Gemeinsame Auswahl ist nur im Satzmodus verfügbar")
    directory = root / source
    policy = load(directory / "use/policy.json")
    check(policy["models"]["source"] == source, "Abweichende Aufgabe")
    if source == "paragraph":
        tips = suggest(binary, load_net(root / "extract", "extract"), x)
    else:
        check(
            mode == "immer" and old is not None,
            "Bitte das Satzmodell mit --satzmodell oder NERVA_EVENTS angeben",
        )
        tips = guess(build(binary, old, source == "free"), x)
    choice = policy["choice"]
    check(choice in RANKERS, "Diese Ausgabe benötigt den kalibrierten zweiten Leser")
    scores = predict(binary, readout(directory, policy, choice), x, tips)
    permit = [None] * len(x)
    if mode != "immer":
        base = predict(binary, readout(directory, policy, "evidence"), x, tips)
        cut = policy["evidence"]["boundary"]
        values = [evidence(r) for r in base]
        if mode == "vorsichtig":
            check(extra is not None, "Für den Zusatzversuch fehlt --zusatz oder NERVA_SELECTIVE")
            plan = load(extra / "strategy.json")
            net = load_net(extra, "useful")
            check(
                signature(policy) == plan["base"] and signature(net) == plan["net"],
                "Falscher Zusatzleser",
            )
            raw = predict(binary, net, x, tips)
            key = plan["choice"]
            values = signals(tips, base, raw)[key]
            cut = plan["stats"][key]["best"]["boundary"]
        permit = [v - cut for v in values]
    separate = [choose_current(v, policy["boundary"]) for v in scores]
    original = [row[0] for row in separate]
    final = simultaneous(x, tips, original) if joint else original
    result = []
    for q, r, (k, radius), j, d in zip(x, tips, separate, final, permit, strict=True):
        span = r["spans"][j]
        text = extract(q, span)
        accepted = d is None or d >= 0
        start = q["offsets"][span[0]][0]
        end = q["offsets"][span[1] - 1][1]
        check(text == q["text"][start:end], "Fehler im Textausschnitt")
        result.append(
            dict(
                question=q["question"],
                answer=text if accepted else None,
                start=start if accepted else None,
                end=end if accepted else None,
                candidate=text,
                first=extract(q, r["spans"][0]),
                rank=j + 1,
                source=source,
                review=choice,
                mode=mode,
                changed=bool(j),
                revision_radius=radius if not joint else None,
                joint=joint,
                independent_rank=k + 1,
                acceptance_margin=None if d is None else d / SCALE,
                proposals=[extract(q, t) for t in r["spans"]],
            )
        )
    return result


def display(rows, details):
    for row in rows:
        print(
            row["question"],
            "→",
            row["answer"] if row["answer"] is not None else "Keine Antwort freigegeben.",
        )
        if details:
            k = row["rank"]
            print(f"  Erste Wahl „{row['first']}“ · nach Prüfung „{row['candidate']}“ (Rang {k})")
            if row["answer"] is not None:
                print(f"  Zeichen [{row['start']}, {row['end']})")
            if row["joint"] and row["rank"] != row["independent_rank"]:
                print("  Erste Stelle erhalten, um eine neue Doppelbelegung zu vermeiden.")
            if row["revision_radius"] is not None:
                print(
                    f"  Störgrenze der Auswahl ≈ {row['revision_radius']:.5g} · keine Wahrscheinlichkeit"
                )
            if row["acceptance_margin"] is not None:
                print(f"  Abstand zur Ausgabeschwelle {row['acceptance_margin']:+.5g}")


def main():
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog="Die Leser können irren. --erklaeren und --json zeigen auch zurückgehaltene Vorschläge.",
    )
    inp = parser.add_mutually_exclusive_group(required=True)
    inp.add_argument("--satz", help="ein englischer Satz")
    inp.add_argument("--absatz", help="englischer Absatz")
    inp.add_argument("--datei", type=Path, help="englischer Absatz als UTF-8-Datei")
    parser.add_argument("--frage", action="append", required=True, help="mehrfach möglich")
    parser.add_argument("--frei", action="store_true", help="frei formulierte Fragen im Satzmodus")
    parser.add_argument(
        "--ausgabe",
        choices=["normal", "vorsichtig", "immer"],
        help="nur bei Absätzen, vorsichtig nutzt den explorativen Zusatzversuch",
    )
    parser.add_argument(
        "--gemeinsam",
        action="store_true",
        help="Zusatzversuch bei mehreren Satzfragen. Bei freien Fragen sank die Trefferzahl.",
    )
    parser.add_argument("--erklaeren", action="store_true")
    parser.add_argument("--json", action="store_true")
    for option, var in (
        ("programm", "NERVA_LAB"),
        ("modell", "NERVA_REVISION"),
        ("satzmodell", "NERVA_EVENTS"),
        ("zusatz", "NERVA_SELECTIVE"),
    ):
        parser.add_argument("--" + option, type=Path, default=os.getenv(var))
    args = parser.parse_args()
    if args.programm is None or args.modell is None:
        parser.error("--programm und --modell oder NERVA_LAB und NERVA_REVISION setzen")
    paragraph = args.satz is None
    if (paragraph and args.frei) or (not paragraph and args.ausgabe):
        parser.error("--frei gehört zum Satzmodus, --ausgabe zum Absatzmodus")
    mode = args.ausgabe or ("normal" if paragraph else "immer")
    source = "paragraph" if paragraph else "free" if args.frei else "bank"
    try:
        text = (
            args.datei.read_bytes().decode("utf-8")
            if args.datei
            else args.absatz
            if paragraph
            else args.satz
        )
        x = prepare(text, args.frage, source)
        rows = outputs(
            args.programm,
            args.modell,
            args.satzmodell,
            args.zusatz,
            x,
            source,
            mode,
            args.gemeinsam,
        )
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, allow_nan=False))
    else:
        display(rows, args.erklaeren)


if __name__ == "__main__":
    main()
