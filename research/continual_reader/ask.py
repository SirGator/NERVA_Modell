"""Deutsche und englische Aufträge lesen. Führt keine Aufträge aus."""

import argparse
import json
import os
from pathlib import Path
import sqlite3
import subprocess

from capability_lab.experiment import check, read
from corroboration.evaluate import read as load
from role_feedback.ask import display, parse_text
from role_feedback.labels import INTENTS
from .boundaries import automatic
from .index import infer


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--vergleich", action="store_true", help="Ergebnis vor und nach dem Weiterlernen"
    )
    p.add_argument(
        "--umgekehrt", action="store_true", help="Zuerst Englisch, danach Deutsch gelernt"
    )
    p.add_argument("--json", action="store_true", help="Zeichenpositionen im NFC-Text ausgeben")
    p.add_argument(
        "--schwaecher", action="store_true", help="Zusatzversuch mit schwächerem Schutz der Rollen"
    )
    p.add_argument(
        "--erklaeren", action="store_true", help="Alternative Absicht und Abstand anzeigen"
    )
    words = p.add_mutually_exclusive_group()
    words.add_argument(
        "--tokenisiert", action="store_true", help="Wortgrenzen durch Leerraum vorgeben"
    )
    words.add_argument(
        "--einfach", action="store_true", help="Wortgrenzen mit regulärem Ausdruck bestimmen"
    )
    p.add_argument("satz", nargs="+")
    opt = p.parse_args()
    last = "coarse" if opt.schwaecher else "after"
    stages = ("before", last) if opt.vergleich else (last,)
    result = {}
    try:
        text = " ".join(opt.satz)
        check(
            len(text) <= 4096 and all(ch.isprintable() or ch.isspace() for ch in text),
            "Bitte höchstens 4096 druckbare Zeichen eingeben.",
        )
        q = parse_text(text, separated=opt.tokenisiert)
        check(len(q.terms) <= 256, "Bitte höchstens 256 Wörter und Satzzeichen eingeben.")
        var = "NERVA_CONTINUAL_REVERSE" if opt.umgekehrt else "NERVA_CONTINUAL"
        check(os.getenv(var) and os.getenv("NERVA_LAB"), f"Bitte {var} und NERVA_LAB setzen.")
        binary, folder = Path(os.environ["NERVA_LAB"]), Path(os.environ[var])
        check(
            not opt.schwaecher or (folder / "coarse" / "config.json").is_file(),
            "Der Zusatzversuch fehlt. Bitte zuerst continual_reader.variant package ausführen.",
        )
        bank = None
        if not (opt.einfach or opt.tokenisiert):
            bank = read(folder / "boundaries.json.gz")
            check(
                bank["previous"] == load(folder / "selection.json")["previous"],
                "Falscher Zeichenleser.",
            )
        for stage in stages:
            net = bank["before" if stage == "before" else "after"] if bank is not None else None
            lines = automatic(binary, [q], net)
            check(
                len(lines[0].terms) <= 256, "Bitte höchstens 256 Wörter und Satzzeichen eingeben."
            )
            _, (doc,) = infer(binary, folder, lines, stage)
            if opt.erklaeren:
                doc["decision"]["tokens"] = lines[0].terms
                doc["decision"]["boundaries"] = (
                    "manual" if opt.tokenisiert else ("learned" if net else "plain")
                )
            else:
                doc.pop("decision")
            result["before" if stage == "before" else "after"] = doc
    except (ValueError, KeyError, OSError, sqlite3.Error, subprocess.CalledProcessError) as err:
        p.error(str(err))
    if opt.json:
        print(json.dumps(result if opt.vergleich else result["after"], ensure_ascii=False))
        return
    for stage, doc in result.items():
        if opt.vergleich:
            print("Vor dem Weiterlernen" if stage == "before" else "\nNach dem Weiterlernen")
        trace = doc.pop("decision", None)
        display(doc)
        if trace:
            print("Wortgrenzen  " + " | ".join(trace["tokens"]))
        if trace and trace["alternate"] is not None:
            print(
                f"Zweite Absicht „{INTENTS[trace['alternate']]}“, Abstand der Aktivierungen {trace['gap']:.4g}."
            )


if __name__ == "__main__":
    main()
