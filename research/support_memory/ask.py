"""Englische Texte lesen und Antworten bei fehlender Grundlage zurückhalten."""

import argparse
import json
import os
from pathlib import Path
from capability_lab.experiment import check
from revision_memory.ask import prepare
from .joint import run, display


def batch(path):
    rows = json.loads(path.read_bytes())
    check(
        isinstance(rows, list) and 0 < len(rows) <= 512,
        "Eine Liste mit 1 bis 512 Einträgen angeben",
    )
    items = []
    for r in rows:
        check(
            isinstance(r, dict)
            and set(r) == {"text", "question"}
            and all(isinstance(s, str) for s in r.values()),
            "Jeder Eintrag braucht genau text und question als Zeichenketten",
        )
        items.extend(prepare(r["text"], [r["question"]], "paragraph"))
    return items


def explain(rows, verbose):
    for r in rows:
        print(
            r["question"],
            "→",
            r["answer"] if r["answer"] is not None else "Keine Antwort freigegeben.",
        )
        if verbose:
            mode = "Rezension" if r["reader"] == "reviews" else "Sachtext"
            print(
                f"  Leser für {mode} · Wertdifferenz {r['difference']:+.3f} · keine Wahrscheinlichkeit"
            )
            if r["answer"] is None:
                print(f"  Zurückgehaltener Vorschlag „{r['candidate']}“")
            else:
                print(f"  Zeichen [{r['start']}, {r['end']})")


def main():
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog="Fehler sind möglich. Die Diagnose und die JSON-Ausgabe zeigen auch abgewiesene Vorschläge.",
    )
    inp = parser.add_mutually_exclusive_group(required=True)
    inp.add_argument("--absatz", help="englischer Text")
    inp.add_argument("--datei", type=Path, help="englische Textdatei (UTF-8)")
    inp.add_argument("--liste", type=Path, help="JSON-Liste mit je text und question")
    parser.add_argument("--frage", action="append", help="englische Frage, mehrfach möglich")
    limit = parser.add_mutually_exclusive_group()
    limit.add_argument(
        "--anzahl", type=int, help="genau so viele Antworten freigeben, auch bei schwachem Beleg"
    )
    limit.add_argument("--immer", action="store_true", help="alle Antworten anzeigen")
    parser.add_argument("--erklaeren", action="store_true")
    parser.add_argument("--json", action="store_true")
    paths = []
    for opt, env in (
        ("programm", "NERVA_LAB"),
        ("vorstufe", "NERVA_REVISION"),
        ("zusatz", "NERVA_SELECTIVE"),
        ("modell", "NERVA_SUPPORT"),
    ):
        parser.add_argument("--" + opt, type=Path, default=os.getenv(env))
        paths.append(opt)
    args = parser.parse_args()
    for key in paths:
        if getattr(args, key) is None:
            parser.error("--" + key + " oder passende Umgebungsvariable fehlt")
    try:
        if args.liste is not None:
            check(not args.frage, "--liste enthält bereits die Fragen")
            x = batch(args.liste)
        else:
            check(args.frage and len(args.frage) <= 512, "Bitte 1 bis 512 Fragen angeben")
            text = args.datei.read_bytes().decode("utf-8") if args.datei else args.absatz
            x = prepare(text, args.frage, "paragraph")
        check(args.anzahl is None or 0 <= args.anzahl <= len(x), "Ungültige Anzahl")
        root = args.modell
        rows = run(
            args.programm,
            args.vorstufe,
            args.zusatz,
            root / "sensory",
            root / "main",
            root / "gate",
            root / "continued",
            root / "specialist",
            x,
        )
        out = display(x, rows, k=args.anzahl, always=args.immer)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    if args.json:
        print(json.dumps(out, ensure_ascii=False, allow_nan=False))
    else:
        explain(out, args.erklaeren)


if __name__ == "__main__":
    main()
