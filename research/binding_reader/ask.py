"""Deutsche Fragen zu Texten, einspaltigen Bildern und PDF-Seiten lokal beantworten."""

import argparse
from dataclasses import dataclass
from html import escape
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import torch

from passage_memory import corpus
from . import data, infer
from .data import check


@dataclass
class Source:
    name: str
    page: int
    text: str
    image: Path | None = None
    scan: dict | None = None


def sources(opt, work):
    for i, text in enumerate(opt.text, 1):
        yield Source(f"Eingabe {i}", 1, text)
    images = []
    for path in opt.dateien:
        if path.suffix.casefold() in (".txt", ".md"):
            yield Source(str(path), 1, path.read_bytes().decode("utf-8-sig"))
        else:
            images.append(path)
    if not images and (opt.text or opt.dateien):
        return
    from visual_reader.ask import inputs
    from visual_reader.native import model, bridge, projection
    from visual_reader.scan import Reader, grayscale

    folder = Path(os.environ["BINDING_VISION"])
    net = model(folder)
    rule = folder / "projection.json"
    check(data.read(rule) == projection(net)[0], "Gewichte passen nicht zur Zeichenausgabe")
    with bridge(folder / "visual_read", rule) as circuit:
        reader = Reader(net, circuit, 1.0)
        for file, name, number in inputs(images, opt.seite, work):
            page = reader.scan(grayscale(file))
            yield Source(name, number, page["text"], file, page)


def text_proof(path, report, text):
    a, b = report["zeichen"]
    snippet = escape(text[:a]) + "<mark>" + escape(text[a:b]) + "</mark>" + escape(text[b:])
    with path.open("x", encoding="utf-8") as file:
        file.write(f"""<!doctype html><html lang="de"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Fundstelle · NERVA</title>
<style>body{{margin:3rem auto;max-width:48rem;padding:0 1.2rem;background:#f4f3ef;color:#172f33;font:1rem/1.6 system-ui;overflow-wrap:anywhere}}
header{{color:#126253;letter-spacing:.12em;font-size:.81rem;font-weight:700;border-bottom:1px solid #c6d1cf;padding-bottom:1rem}}
article{{white-space:pre-wrap;background:white;border:1px solid #cad3ce;border-radius:.6rem;padding:1.6rem}}mark{{background:#ffe5a0}}</style>
<header>NERVA &nbsp; / &nbsp; FUNDSTELLE</header><main><p>{escape(report["frage"])}</p><h1>{escape(report["antwort"])}</h1>
<p>{escape(report["quelle"])} · Zeichen {a} bis vor {b}, ab 0 gezählt</p><article>{snippet}</article>
<p>Die Markierung zeigt das ausgewählte Zitat. Prüfe, ob es die Frage beantwortet.</p></main></html>""")


def respond(engine, docs, question, cutoff, details=False):
    rows = [data.Case(str(i), "", corpus.Input(d.text, question)) for i, d in enumerate(docs)]
    records = engine.predict(rows)
    item = min(records, key=lambda r: (-r["answers"]["paired"]["margin"], r["digest"]))
    doc = docs[int(item["key"])]
    answer = item["answers"]["paired"]
    allowed = cutoff is None or answer["margin"] > cutoff
    report = dict(frage=question, antwort=None, quellen=len(docs), vorsichtig=cutoff is not None)
    if details:
        report["abstand_zur_leeren_antwort"] = answer["margin"] / infer.SCALE
        report["schwelle"] = None if cutoff is None else cutoff / infer.SCALE
    if not allowed:
        return report, None
    start, end = answer["start"], answer["end"]
    check(doc.text[start:end] == answer["answer"], "Fundstelle unklar")
    report.update(antwort=answer["answer"], quelle=doc.name, seite=doc.page, zeichen=[start, end])
    if doc.image is not None:
        from visual_reader.answer import boxes

        report["zeilen"] = boxes(doc.scan, answer)
    if details:
        report["umgebung"] = doc.text[max(0, start - 85) : end + 85]
        report["gleiche_quelle_ohne_abfall"] = item["answers"]["held"]["answer"]
        report["gleiche_quelle_ohne_kopplung"] = item["answers"]["additive"]["answer"]
    return report, doc


def run(opt):
    torch.set_num_threads(2)
    torch.use_deterministic_algorithms(True)
    folder = Path(os.environ["BINDING_WEIGHTS"])
    binary = Path(os.environ["BINDING_BINARY"])
    cutoff = None
    if opt.vorsichtig:
        rule = data.read(os.environ["BINDING_THRESHOLD"])
        check(
            rule["binary"] == data.digest(binary)
            and rule["weights"] == data.read(folder / "fit.json")["weights"],
            "Schwelle gehört zu einem anderen Modell",
        )
        cutoff = rule["limit"]
    with TemporaryDirectory() as tmp:
        docs = [d for d in sources(opt, Path(tmp)) if d.text.strip()]
        check(docs, "Keine lesbare Textquelle")
        engine = infer.Engine(Path(os.environ["BINDING_MODEL"]), folder, binary)
        check(engine.paired, "Gekoppeltes Modell erforderlich")
        questions = opt.frage or ["Wer entwarf die Wetterstation am Lindensteg?"]
        for q in questions:
            report, doc = respond(engine, docs, q, cutoff, opt.details)
            if opt.beleg and doc is not None:
                if doc.image is None:
                    text_proof(opt.beleg, report, doc.text)
                else:
                    from visual_reader.ask import proof
                    from visual_reader.scan import grayscale

                    proof(opt.beleg, report, grayscale(doc.image), doc.scan)
            if opt.json:
                print(json.dumps(report, ensure_ascii=False))
                continue
            if len(questions) > 1:
                print(q)
            if doc is None:
                print("Kein Zitat über der gewählten Schwelle.")
                continue
            print(report["antwort"])
            a, b = report["zeichen"]
            print(f"{doc.name} · Seite {doc.page} · Zeichen {a} bis vor {b}")
            if opt.details:
                print(report["umgebung"])
                print("Gleiche Quelle ohne Abfall ·", report["gleiche_quelle_ohne_abfall"])
                print("Gleiche Quelle ohne Kopplung ·", report["gleiche_quelle_ohne_kopplung"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "dateien",
        nargs="*",
        type=Path,
        help="UTF-8 (.txt oder .md), Bilder oder PDFs. Ohne Quelle startet ein erfundenes Beispiel.",
    )
    parser.add_argument(
        "--text", action="append", default=[], help="Text direkt übergeben, auch mehrfach"
    )
    parser.add_argument("--frage", action="append", help="Frage zu den Quellen, auch mehrfach")
    parser.add_argument("--seite", type=int, help="Genau eine PDF-Seite ab Seite 1 lesen")
    parser.add_argument(
        "--vorsichtig",
        action="store_true",
        help="Antwort unterhalb oder auf einer empirischen Schwelle auslassen. Keine Garantie.",
    )
    parser.add_argument(
        "--beleg",
        type=Path,
        help="Bei einer Antwort eine neue HTML-Datei mit der ganzen Quelle oder Bildseite anlegen",
    )
    parser.add_argument(
        "--details",
        action="store_true",
        help="Zusätzlich Kontext und Varianten der Auslese anzeigen",
    )
    parser.add_argument("--json", action="store_true", help="Eine JSON-Zeile je Frage")
    opt = parser.parse_args()
    if any(not q.strip() for q in opt.frage or []) or ((opt.text or opt.dateien) and not opt.frage):
        parser.error("Bitte mit --frage eine Frage übergeben")
    if opt.seite is not None and (
        len(opt.dateien) != 1
        or opt.dateien[0].suffix.lower() != ".pdf"
        or opt.seite < 1
        or opt.text
    ):
        parser.error("--seite erfordert genau eine PDF-Datei und eine positive Seitenzahl")
    if opt.beleg and (len(opt.frage or []) > 1 or opt.beleg.exists()):
        parser.error("--beleg erfordert eine neue Datei und höchstens eine Frage")
    try:
        run(opt)
    except KeyError as error:
        parser.error(f"Fehlende Konfiguration oder Daten für {error}")
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
