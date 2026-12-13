"""Lerne deutsche Antworten lokal und frage sie auch in anderer Form ab."""

import argparse
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import unicodedata

from passage_memory import corpus as c
from . import encoding as enc, memory


def visible(text):
    return "".join(ch if not unicodedata.category(ch).startswith("C") else " " for ch in text)


class Documents:
    def __init__(self, paths, direct, check, root, representation):
        self.paths = paths
        self.direct = direct
        self.check = check
        self.root = root
        self.representation = representation
        self.reader = None
        self.vectors = None

    def __call__(self, q):
        if self.reader is None:
            from context_memory import ask
            from document_memory import corpus as files, library
            from passage_memory import encode

            p = self.root
            encoder = encode.Encoder(self.representation)
            self.vectors = library.Vectors(encoder, None)
            source = ask.Source(
                self.paths, self.vectors, p / "fast_memory", p, p / "policy.json", self.direct
            )
            gate = files.read(p / "gate.json") if self.check else None
            self.reader = ask.Answer(
                source,
                encoder,
                p / "context_read",
                p / "fast_memory",
                p,
                p / "learned",
                p / "decision.json",
                gate,
            )
        return self.reader.ask(q)

    def close(self):
        if self.vectors is not None:
            self.vectors.close()


def action(reader, item, mode, doc):
    c.check(
        isinstance(item, dict)
        and set(item)
        in ({"frage"}, {"frage", "lehren"}, {"frage", "lehren", "regel"}, {"frage", "beobachten"})
        and ("regel" not in item or item["regel"] in memory.RULES),
        "Erwartet wird eine Frage und optional eine Lehre oder Beobachtung.",
    )
    question = item["frage"]
    if "lehren" in item or "beobachten" in item:
        force = "lehren" in item
        return reader.memory.store(
            question,
            item["lehren" if force else "beobachten"],
            reader.encoder,
            force,
            item.get("regel"),
        )
    return reader.ask(question, mode, doc)


def render(result):
    print(visible(result["question"]))
    where = result["source"]
    value = visible(result["answer"]) if result["answer"] is not None else ""
    if where == "document":
        from context_memory import ask

        ask.render(result["document"], False)
        if result["memory"] is not None:
            hint = result["memory"]
            print(f"  Ähnliche gelernte Frage „{visible(hint['key'])}“ → {visible(hint['answer'])}")
    elif where == "unknown":
        print("Keine passende Erinnerung gefunden.")
    elif where == "similar":
        print(f"{value}  [ähnliche Frage „{visible(result['memory']['key'])}“]")
    elif where == "exact":
        print(f"{value}  [gelernt]")
    elif where == "taught":
        print(f"{value}  [verbindlich gespeichert, Lernregel {result['rule']}]")
    elif where == "observed":
        detail = "Beobachtung übernommen" if result["accepted"] else "bisherige Antwort beibehalten"
        print(f"{value}  [{detail}]")


EXAMPLE = [
    dict(frage="Wann öffnet das Lesecafé in Lindenau?", lehren="Um 9 Uhr."),
    dict(frage="Wann macht das Lesecafé in Lindenau auf?"),
    dict(frage="Um wie viel Uhr öffnet das Lesecafé in Lindenau?"),
    dict(frage="Wann öffnet das Lesecafé in Mahlow?"),
    dict(frage="Wann öffnet das Lesecafé in Lindenau?", beobachten="Um 10 Uhr."),
    dict(frage="Wann öffnet das Lesecafé in Lindenau?", lehren="Ab Montag um 10 Uhr."),
    dict(frage="Wann öffnet das Lesecafé in Lindenau?"),
    dict(frage="Wie viele Haltestellen hat die Buslinie 12?"),
]


def requests(args):
    if args.speicher is None:
        yield from EXAMPLE
    elif args.lehren:
        lesson = dict(frage=args.lehren[0], lehren=args.lehren[1])
        if args.regel:
            lesson["regel"] = args.regel
        yield lesson
    elif args.beobachten:
        yield dict(frage=args.beobachten[0], beobachten=args.beobachten[1])
    elif args.frage:
        for q in args.frage:
            yield dict(frage=q)
    else:
        if sys.stdin.isatty():
            print("Eine Eingabe je Zeile. Mit Strg+D beenden.", file=sys.stderr)
        for raw in sys.stdin:
            if raw.strip():
                yield json.loads(raw) if args.strom else dict(frage=raw.rstrip("\r\n"))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--speicher",
        type=Path,
        help="Lokale SQLite-Datei. Ohne Eingaben läuft ein flüchtiges Beispiel.",
    )
    op = p.add_mutually_exclusive_group()
    op.add_argument(
        "--lehren",
        nargs=2,
        metavar=("FRAGE", "ANTWORT"),
        help="Verbindlich speichern oder ersetzen.",
    )
    op.add_argument(
        "--beobachten",
        nargs=2,
        metavar=("FRAGE", "ANTWORT"),
        help="Eine möglicherweise fehlerhafte Meldung aufnehmen.",
    )
    op.add_argument(
        "--frage", action="append", help="Frage stellen, wiederholbar. Sonst eine Frage je Zeile."
    )
    op.add_argument(
        "--strom",
        action="store_true",
        help="Ein JSON-Objekt je Zeile mit frage und optional lehren oder beobachten.",
    )
    p.add_argument("--modus", choices=("vorsichtig", "exakt", "weit"), default="vorsichtig")
    p.add_argument(
        "--regel",
        choices=memory.RULES,
        help="Lernregel für künftige Beobachtungen dieser Frage beim Lehren wählen.",
    )
    p.add_argument(
        "--quelle",
        type=Path,
        action="append",
        help="Text oder Ordner für den bisherigen Leser, wiederholbar.",
    )
    p.add_argument("--direkt", action="store_true", help="Genau eine Quelle vollständig lesen.")
    evidence = p.add_mutually_exclusive_group()
    evidence.add_argument(
        "--pruefen",
        dest="evidence",
        action="store_const",
        const=True,
        help="Unzureichend belegte Fundstellen zurückhalten (Standard).",
    )
    evidence.add_argument(
        "--immer-zitieren",
        dest="evidence",
        action="store_const",
        const=False,
        help="Auch bei schwachem Beleg einen Textausschnitt ausgeben.",
    )
    p.add_argument("--json", action="store_true", help="Pro Eingabe eine JSON-Ausgabe.")
    for name in ("model", "reader", "representation"):
        p.add_argument("--" + name, type=Path, required=True, help=argparse.SUPPRESS)
    args = p.parse_args()
    if args.speicher is None and (
        args.lehren or args.beobachten or args.frage or args.strom or args.quelle
    ):
        p.error("Bitte mit --speicher eine lokale Datei angeben.")
    if args.regel and not args.lehren:
        p.error("--regel gehört zu --lehren. Im JSON-Strom das Feld regel verwenden.")
    if (args.direkt or args.evidence is not None) and not args.quelle:
        p.error("Diese Option erfordert --quelle.")
    if args.direkt and (len(args.quelle) != 1 or not args.quelle[0].is_file()):
        p.error("Im Direktmodus genau eine Datei angeben.")
    if args.quelle and (args.lehren or args.beobachten):
        p.error("Lehre und Beobachtung werden unabhängig von Dateien eingegeben.")
    os.umask(0o077)
    m = args.model
    source = (
        Documents(
            args.quelle, args.direkt, args.evidence is not False, args.reader, args.representation
        )
        if args.quelle
        else None
    )
    create = bool(args.lehren or args.beobachten or args.strom or args.speicher is None)
    try:
        encoder = enc.Encoder(args.representation)
        with memory.Memory(args.speicher, m / "edit_trace", create) as db:
            client = memory.Reader(
                db, encoder, m / "edit_read", m / "gate.json", m / "care.json", m
            )
            count = 0
            for item in requests(args):
                result = action(client, item, args.modus, source)
                if args.json:
                    print(memory.pack(result), flush=True)
                else:
                    render(result)
                    sys.stdout.flush()
                count += 1
            if not count:
                p.error("Keine Eingabe.")
    except (OSError, ValueError, TypeError, sqlite3.Error, subprocess.CalledProcessError) as e:
        p.error(str(e))
    finally:
        if source is not None:
            source.close()


if __name__ == "__main__":
    main()
