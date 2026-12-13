"""Lokale Antworten aus einspaltigen Bildern und gerasterten PDF-Seiten."""

import argparse
import base64
import html
import io
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
import torch
from .answer import Answerer, boxes
from .image import read, check
from .native import bridge, model, projection
from .scan import Reader, grayscale


def example(work):
    from .pages import render_page

    texts = [
        "Stadtbibliothek Felsenau. Die Bibliothek in Felsenau besitzt 12500 Bücher. Jeden Mittwoch liest der Bibliothekar den Kindern aus einem Bilderbuch vor.",
        "Wetterstation am Lindensteg. Die Ingenieurin Amira Falk entwarf die Wetterstation am Lindensteg. Seit 1996 misst die Station täglich den Niederschlag und die Lufttemperatur.",
        "Forschungsarchiv. Den Leseraum neben dem Garten entwarf der Architekt Henrik Blum. Die Sammlung verfügt über 7300 Bücher zur Geschichte der Stadt.",
    ]
    paths = []
    for i, text in enumerate(texts, 1):
        path = work / f"Beispiel-{i}.png"
        page, _ = render_page(text, 11, size=30, width=48)
        page.save(path)
        paths.append(path)
    return paths


def inputs(files, number, work):
    demo = not files
    if demo:
        files = example(work)
    if number is not None:
        check(
            len(files) == 1 and files[0].suffix.lower() == ".pdf" and number > 0,
            "--seite benötigt genau eine PDF-Datei und eine positive Seitenzahl",
        )
    for doc, file in enumerate(files):
        path = file.resolve(strict=True)
        check(path.is_file(), "Eine normale Bild- oder PDF-Datei ist erforderlich.")
        name = file.name if demo else str(file)
        if path.suffix.lower() != ".pdf":
            yield path, name, 1
            continue
        prefix = work / f"pdf-{doc}"
        command = ["pdftoppm", "-r", "170", "-gray"]
        if number is not None:
            command += ["-f", str(number), "-l", str(number)]
        # Read only rendered pixels. Never inspect a text layer.
        subprocess.run([*command, str(path), str(prefix)], check=True, timeout=240)
        pages = []
        for pgm in work.glob(prefix.name + "-*.pgm"):
            m = re.fullmatch(r".+-(\d+)\.pgm", pgm.name)
            check(m, "Unerwarteter Dateiname des Seitenrasters")
            pages.append((int(m[1]), pgm))
        check(pages, "Keine Seite im PDF-Bereich")
        for i, pgm in sorted(pages):
            yield pgm, name, i


def proof(path, answer, source, page):
    with io.BytesIO() as data:
        source.save(data, format="PNG")
        image = base64.b64encode(data.getvalue()).decode("ascii")
    w, h = source.size
    marks = []
    for left, t, r, b in answer["zeilen"]:
        marks.append(
            f'<rect x="{left - 3}" y="{t - 2}" width="{r - left + 6}" height="{b - t + 4}" fill="#f3bf2140" stroke="#ae6100" stroke-width="1.5" rx="3"/>'
        )
    esc = html.escape
    filename = esc(answer["quelle"])
    content = f"""<!doctype html><html lang="de"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Fundstelle · NERVA</title>
<style>body{{margin:3rem auto;max-width:65rem;padding:0 1.2rem;background:#f4f3ef;color:#172f33;font:1rem/1.5 system-ui}}
h1{{font:600 clamp(2rem,4vw,3rem)/1.13 Georgia,serif;margin:.7rem 0 1.8rem;overflow-wrap:anywhere}}
header{{color:#126253;letter-spacing:.12em;font-size:.81rem;font-weight:700;border-bottom:1px solid #c6d1cf;padding-bottom:1rem}}
article{{background:white;border:1px solid #cad3ce;border-radius:.6rem;overflow:hidden}}
svg{{display:block;width:100%;height:auto}}details,small{{display:block;margin:1.2rem 0;overflow-wrap:anywhere}}
summary{{cursor:pointer;font-weight:600}}article p{{padding:.75rem 1rem;margin:0;border-bottom:1px solid #cad3ce}}
</style>
<header>NERVA &nbsp; / &nbsp; FUNDSTELLE</header><main>
<p>{esc(answer["frage"])}</p><h1>{esc(answer["antwort"])}</h1>
<article><p>{filename} &nbsp; · &nbsp; Seite {answer["seite"]} &nbsp; · &nbsp; Belegzeilen in Gelb</p>
<svg viewBox="0 0 {w} {h}" role="img" aria-label="Gerasterte Seite mit hervorgehobenen Belegzeilen">
<image width="{w}" height="{h}" href="data:image/png;base64,{image}"/>{"".join(marks)}</svg></article>
<details><summary>Erkannte Abschrift</summary><p>{esc(page["text"])}</p></details>
<small>Die Hervorhebung folgt der erkannten Zeile. Lesefehler sind möglich. Bitte mit dem Bild abgleichen.</small>
</main></html>"""
    with path.open("x", encoding="utf-8") as f:
        f.write(content)


def run(opt):
    binary = Path(os.environ["VISUAL_BINARY"])
    folder = Path(os.environ["VISUAL_MODEL"])
    rule = Path(os.environ["VISUAL_PROJECTION"])
    torch.set_num_threads(2)
    net = model(folder)
    check(read(rule) == projection(net)[0], "Gewichte passen nicht zur Zeichenausgabe")
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        origins = {}
        pages = {}
        with bridge(binary, rule) as circuit:
            reader = Reader(net, circuit, 1.25 if opt.kontrast else 1.0)
            for i, entry in enumerate(inputs(opt.dateien, opt.seite, work)):
                file, name, number = entry
                im = grayscale(file)
                key = str(i)
                pages[key] = reader.scan(im)
                origins[key] = (file, name, number)
        if opt.nur_text:
            for k, record in pages.items():
                _, name, num = origins[k]
                if opt.json:
                    print(json.dumps(dict(quelle=name, seite=num, **record), ensure_ascii=False))
                else:
                    print(record["text"])
            return
        engine = Answerer(
            Path(os.environ["VISUAL_READER"]), Path(os.environ["PASSAGE_REPRESENTATION"]), 2
        )
        questions = opt.frage or ["Wer entwarf die Wetterstation am Lindensteg?"]
        for question in questions:
            engine.validate_question(question)
        # Reading pixels or exporting a proof does not require the TF-IDF index.
        from .locate import Finder

        finder = Finder(Path(os.environ["VISUAL_READER"]), pages, engine)
        for q, pick in zip(questions, finder.locate(questions), strict=True):
            k = pick["pages"][0]
            file, name, number = origins[k]
            page = pages[k]
            (reply,) = engine.respond([(page["text"], q)])
            report = dict(
                frage=q,
                antwort=reply["answer"],
                quelle=name,
                seite=number,
                zeilen=boxes(page, reply),
                zeichen=[reply["start"], reply["end"]],
                gelesen=pick["opened"],
                seiten=len(pages),
                demo=not opt.dateien,
            )
            if opt.beleg:
                proof(opt.beleg, report, grayscale(file), page)
            if opt.json:
                print(json.dumps(report, ensure_ascii=False))
            else:
                print(report["antwort"])
                print(f"{name} · Seite {number} · {len(report['zeilen'])} Belegzeile(n)")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "dateien",
        nargs="*",
        type=Path,
        help="Bilder oder PDFs. Ohne Dateien startet ein erfundenes Beispiel.",
    )
    p.add_argument("--seite", type=int, help="Nur diese PDF-Seite ab Seite 1 lesen")
    p.add_argument("--frage", action="append", help="Getippte Frage, auch mehrfach möglich")
    p.add_argument(
        "--beleg",
        type=Path,
        help="Neue lokale HTML-Datei mit den erkannten Zeilen auf dem Seitenbild",
    )
    p.add_argument("--nur-text", action="store_true", help="Nur die Abschrift erzeugen")
    p.add_argument("--kontrast", action="store_true", help="Experimentelle Kontrastkennlinie 1,25")
    p.add_argument("--json", action="store_true")
    opt = p.parse_args()
    if any(not question.strip() for question in opt.frage or []):
        p.error("Bitte eine Frage mit Text eingeben")
    if opt.nur_text and (opt.frage or opt.beleg):
        p.error("--nur-text kann nicht mit Fragen oder Belegen verbunden werden")
    if opt.dateien and not opt.frage and not opt.nur_text:
        p.error("Bitte für eigene Seiten --frage oder --nur-text verwenden")
    if opt.beleg and (len(opt.frage or []) > 1 or opt.beleg.exists()):
        p.error("Ein Beleg erfordert eine neue Datei und höchstens eine Frage")
    try:
        run(opt)
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        p.error(str(error))


if __name__ == "__main__":
    main()
