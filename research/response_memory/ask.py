"""Aufträge umformulieren oder englische Dialogantworten vorschlagen. Führt nichts aus."""

import argparse
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
from unicodedata import normalize

from capability_lab.experiment import check
from .corpus import frame
from .lesson import apply, lesson
from .writer import Reader, Writer, result


def plain(text):
    text = normalize("NFC", text.strip())
    check(
        0 < len(text) <= 4096 and text.isprintable(), "Bitte 1 bis 4096 druckbare Zeichen eingeben."
    )
    return text


def structured(lang, service, intent, fields):
    check(bool(service) != bool(intent), "Bitte genau einen Dienst oder eine Absicht angeben.")
    valid = r"[A-Za-z][A-Za-z0-9_]{0,79}"
    check(re.fullmatch(valid, service or intent), "Ungültige Kennung.")
    actions = [] if service else [intent]
    slots = []
    for field in fields:
        name, eq, value = field.partition("=")
        check(
            re.fullmatch(valid + r"(?:\.[A-Za-z][A-Za-z0-9_]*)?", name) and len(name) <= 100,
            "Ungültiges Feld.",
        )
        if eq:
            slots.append((name, plain(value)))
        else:
            check(service, "Bitte das Feld mit = und einem Wert belegen.")
            actions.append(name)
    check(not service or slots, "Bitte mindestens einen Wert angeben.")
    check(
        len(slots) <= 9 and len(actions) <= 16 and sum(len(v) for _, v in slots) <= 4096,
        "Maximal neun Werte mit insgesamt 4096 Zeichen und 16 Handlungen.",
    )
    return frame("sgd" if service else lang, service or "mtop", actions, slots)


def store(example, item, path):
    text = plain(example)
    for _, value in item["slots"]:
        spans = list(re.finditer(re.escape(value), text, re.IGNORECASE))
        check(
            len(spans) == 1 and spans[0].group() == value,
            "Für den Unterricht jeden Wert einmal eindeutig und mit gleicher Schreibweise einsetzen.",
        )
    record = lesson(item, text)
    check(
        record,
        "Jeden Wert wörtlich einfügen. Übrig bleiben dürfen höchstens 200 Zeichen je Lücke und keine Zahlen.",
    )
    with open(
        path, "x", encoding="utf-8", opener=lambda name, flags: os.open(name, flags, 0o600)
    ) as f:
        json.dump(record, f, ensure_ascii=False)
        f.write("\n")
    return apply(item, record)


def generate(opt):
    lang = "en" if opt.englisch else "de"
    check(
        bool(opt.satz) != bool(opt.dienst or opt.absicht),
        "Bitte einen Satz, einen Dienst oder eine Absicht angeben.",
    )
    check(not opt.satz or not opt.feld, "Felder nur zu Dienst oder Absicht angeben.")
    check(
        (opt.beispiel is None) == (opt.speichern is None),
        "--beispiel und --speichern zusammen verwenden.",
    )
    check(
        not opt.ruecklesen or (not opt.dienst and not opt.gelernt and not opt.speichern),
        "Rücklesen ist für MTOP-Aufträge mit den trainierten Formen verfügbar.",
    )
    binary = Path(os.environ["NERVA_LAB"])
    reader = (
        Reader(binary, Path(os.environ["NERVA_CONTINUAL"])) if opt.satz or opt.ruecklesen else None
    )
    if opt.satz:
        (item,) = reader.decode([plain(" ".join(opt.satz))], [lang])
        check(item is not None, "Keine eindeutige Absicht erkannt.")
        check(len(item["slots"]) <= 9, "Höchstens neun Werte.")
    else:
        item = structured(lang, opt.dienst, opt.absicht, opt.feld)
    if opt.speichern:
        answer = store(opt.beispiel, item, opt.speichern)
    else:
        root = Path(os.environ["NERVA_WRITER"])
        writer = Writer(binary, root / "study", root / "static", root / "history")
        (doc,) = writer.write([item], reader if opt.ruecklesen else None)
        answer = result(doc)
        if opt.gelernt:
            check(
                opt.gelernt.is_file() and opt.gelernt.stat().st_size <= 65536,
                "Ungültige Beispieldatei.",
            )
            record = json.loads(opt.gelernt.read_text(encoding="utf-8"))
            check(isinstance(record, dict), "Ungültiges Beispiel.")
            candidate = apply(item, record)
            check(candidate["text"].isprintable(), "Ungültiger Text.")
            # Keep all old outputs unchanged, even if an extra form was supplied.
            if not answer["text"]:
                answer = candidate
    return dict(frame=item, answer=answer)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    source = p.add_mutually_exclusive_group()
    source.add_argument("--dienst", help="GEM-SGD-Dienst für englische Antworten")
    source.add_argument("--absicht", help="MTOP-Kennung, z. B. GET_WEATHER")
    p.add_argument(
        "--feld",
        action="append",
        default=[],
        help="ROLLE=Wert oder Handlung ohne Wert, wiederholbar",
    )
    p.add_argument(
        "--englisch",
        action="store_true",
        help="Auftrag auf Englisch formulieren. Werte bleiben unverändert.",
    )
    p.add_argument(
        "--ruecklesen",
        action="store_true",
        help="Bis zu drei Varianten mit derselben Lesung vergleichen",
    )
    p.add_argument(
        "--json", action="store_true", help="Eingaben, Entscheidung und Zeichenbereiche ausgeben"
    )
    p.add_argument("--erklaeren", action="store_true", help="Rollen und Reihenfolge anzeigen")
    extra = p.add_mutually_exclusive_group()
    extra.add_argument("--beispiel", help="Form mit den angegebenen Werten demonstrieren")
    extra.add_argument(
        "--gelernt", type=Path, help="Gespeichertes Beispiel bei fehlender Form verwenden"
    )
    p.add_argument("--speichern", type=Path, help="Neue Datei für das Beispiel")
    p.add_argument("satz", nargs="*")
    opt = p.parse_args()
    try:
        doc = generate(opt)
    except (
        ValueError,
        TypeError,
        KeyError,
        OSError,
        sqlite3.Error,
        subprocess.CalledProcessError,
    ) as err:
        p.error(str(err))
    if opt.json:
        print(json.dumps(doc, ensure_ascii=False))
        return
    a = doc["answer"]
    f = doc["frame"]
    if opt.speichern:
        print(f"Beispiel gespeichert in {opt.speichern}")
    if opt.dienst and a["text"]:
        print("Englischer Textvorschlag")
    print(a["text"] or "Für diese Kombination fehlt eine Formulierung.")
    if opt.erklaeren or opt.satz:
        print(
            "Eingabe  "
            + " · ".join([f["service"], *f["actions"], *(k + "=" + v for k, v in f["slots"])])
        )
    if opt.erklaeren and a["text"]:
        print("Reihenfolge  " + " → ".join(f["slots"][j][0] for j in a["order"]))
        print(
            dict(whole="Ganze Form", pieces="Gelernte Verbindungen", lesson="Eigenes Beispiel")[
                a["origin"]
            ]
        )
    if opt.ruecklesen and a["text"]:
        print("Gleiche Lesung" if a["match"] else "Abweichende Lesung")


if __name__ == "__main__":
    main()
