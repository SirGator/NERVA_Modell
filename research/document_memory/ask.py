"""Deutsche Fragen zu lokalen Texten. Jede vorgeschlagene Antwort ist ein wörtlicher Ausschnitt."""
import argparse
import json
import os
from pathlib import Path
import sqlite3
import sys
import unicodedata

from passage_memory import corpus as c, encode, evidence
from . import corpus, extend, library, policy, read, run, search


DEMO = [
    "Wer entwarf die Wetterstation am Lindensteg?",
    "Wie viele Bücher besitzt die Bibliothek in Felsenau?",
    "In welchem Jahr wurde die Sternwarte in Wiesenbrück eröffnet?",
]


class Collection:
    def __init__(self, documents, vectors, binary, weights, plan, gate=None):
        self.texts, self.references = library.collect(documents)
        self.plan, self.gate = plan, gate
        self.vectors = vectors
        self.bank = search.Bank(self.texts, vectors.get)
        # Only a source can request a persistent entry. A new arbitrary
        # question is always encoded in memory, even with a disk cache.
        self.bank.encoder = vectors.memory
        sources = set(self.texts)
        def lookup(text):
            return vectors.get(text) if text in sources else vectors.memory(text)
        self.reader = read.Reader(binary, weights, self.texts, lookup)
        if gate:
            c.check(gate["reader"] == plan["gate"]["reader"], "Falsche Belegprüfung.")

    def ask(self, q, entire=False):
        c.check(1 <= len(c.words(q)) <= 256, "Bitte eine Frage von 1 bis 256 Worteinheiten stellen.")
        rank, = self.bank.candidates([q], entire=entire)
        gate, scale = self.plan["gate"], self.plan["scale"]
        live, = policy.active(self.reader, [q], [rank], gate, scale)
        chosen = policy.choose(rank, live, scale)
        row = live[chosen["winner"]]
        value, place = chosen["value"], chosen["winner"]
        certified, reads, screened = chosen["certified"], len(live), 0
        if entire and not certified:
            result, = extend.resume(self.reader, [q], [rank], [live], gate, scale)
            value, place, row = result["score"], result["place"], result["winner"]
            certified = True
            reads += result["reads"]
            screened = result["screened"]
        support = None
        addr = row["address"]
        if self.gate:
            seq = self.reader.sequence
            entry = evidence.features(seq(self.texts[addr]), seq(q), row)
            support, = evidence.predict(self.reader.binary, [entry], self.gate)
        locations = [ref.locate(row) for ref in self.references[addr]]
        quote = row["answer"]
        return dict(question=q, answer=quote if support is None or support >= 0 else None,
                    candidate=quote, locations=locations, evidence=support, margin=row["margin"],
                    rank=place+1, score=value, certified=certified, passages=len(self.texts),
                    opened=reads, additional_checks=screened,
                    residual=0 if certified else rank["coarse"][len(live)]-value)


def visible(s):
    return "".join(ch if not unicodedata.category(ch).startswith("C") else " " for ch in s)


def render(result, details=False):
    first = result["locations"][0]
    a, b = first["line"], first["end_line"]
    place = f"Zeile {a}" if a == b else f"Zeilen {a}–{b}"
    where = f'[{visible(first["path"])}, {place}]'
    if result["answer"] is None:
        print("Keinen hinreichenden Beleg erkannt.")
        if details:
            print(f'  Zurückgehaltener Vorschlag „{visible(result["candidate"])}“  {where}')
    else:
        print(f'{visible(result["answer"])}  {where}')
    if not result["certified"]:
        print("  Leselimit erreicht. Ein weiterer Absatz könnte höher bewertet sein.")
    if details:
        print(f'  {result["opened"]} von {result["passages"]} Textabschnitten vollständig gelesen.'
              f' Gewählt wurde Suchrang {result["rank"]}.')
        if result["additional_checks"]:
            print(f'  {result["additional_checks"]} weitere Abschnitte auf Wortmerkmale geprüft.')
        if result["certified"]:
            print("  Die verbleibenden Quellen können die Modellwahl nicht mehr ändern.")
        if result["evidence"] is not None:
            print(f'  Belegsignal {result["evidence"]:.3f}')
    sys.stdout.flush()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("quellen", nargs="*", type=Path, help="UTF-8-Dateien (.txt oder .md) oder Ordner")
    parser.add_argument("--frage", action="append", help="Wiederholbar, sonst eine Frage pro Zeile.")
    parser.add_argument("--speicher", type=Path, help="Wortvektoren der Quellen lokal wiederverwenden.")
    parser.add_argument("--pruefen", action="store_true", help="Optional bei schwachem Belegsignal schweigen.")
    parser.add_argument("--vollstaendig", action="store_true", help="Bei Bedarf über acht Lesevorgänge hinaus suchen.")
    parser.add_argument("--details", action="store_true", help="Suchrang und Leseaufwand anzeigen.")
    parser.add_argument("--json", action="store_true", help="Je Frage ein JSON-Objekt mit allen Fundstellen.")
    for name in ("binary", "weights", "config", "representation"):
        parser.add_argument("--"+name, type=Path, required=True, help=argparse.SUPPRESS)
    args = parser.parse_args()
    os.umask(0o077)
    example = not args.quellen
    paths = args.quellen or [Path(__file__).parent/"beispiele"]
    try:
        plan = run.frozen(args.config, args.binary)
        gate = corpus.read(args.weights/"gate.json") if args.pruefen else None
        vectors = library.Vectors(encode.Encoder(args.representation), args.speicher)
        try:
            collection = Collection(paths, vectors, args.binary, args.weights, plan, gate)
            count = 0
            if not args.frage and not example and sys.stdin.isatty():
                print("Eine Frage pro Zeile. Mit Strg+D beenden.", file=sys.stderr)
            for raw in args.frage or (DEMO if example else sys.stdin):
                q = raw.strip()
                if not q:
                    continue
                result = collection.ask(q, args.vollstaendig)
                if args.json:
                    print(json.dumps(result, ensure_ascii=False, allow_nan=False), flush=True)
                else:
                    if example or args.frage and len(args.frage) > 1:
                        print(visible(q))
                    if example:
                        for location in result["locations"]:
                            location["path"] = Path(location["path"]).name
                    render(result, args.details)
                count += 1
            if not count:
                parser.error("Keine Frage übergeben.")
        finally:
            vectors.close()
    except (OSError, ValueError, sqlite3.Error) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
