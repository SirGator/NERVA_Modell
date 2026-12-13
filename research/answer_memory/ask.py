"""Einen experimentellen deutschen Satz aus einer oder zwei Antworten bilden."""

import argparse
from html import escape
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from binding_reader import ask as reader, data, infer
from . import audit, casing, corpus, decode, encode, form, learn, sources

check = data.check
EXAMPLE = (
    (
        "Von wem wurde die Wetterstation in Lindenau eröffnet?",
        "Wann wurde die Wetterstation in Lindenau eröffnet?",
    ),
    (
        "Die Wetterstation in Lindenau wurde von Amira Falk eröffnet. Ein Verein half dabei.",
        "Die Wetterstation in Lindenau wurde 1996 eröffnet. Der genaue Tag ist unbekannt.",
    ),
)
NOTE = "Entwurf aus einem Forschungsmodell. Bitte Belege, Satzbau und Zuordnung prüfen."


def draft(home, questions, evidence):
    row = corpus.Case("lokal", "", "", corpus.Prompt(tuple(questions), tuple(evidence)))
    enc = encode.Encoder(home, "cpu")
    values = enc.features([row.prompt])
    net, fit = learn.restore(home / "writer")
    check(fit["seed"] == 11701 and fit["mode"] == "both", "Anderes Modell")
    with decode.bridge(home / "answer_write") as process:
        result = decode.write_batch(net, [row], values, fit["lex"], fit["vocab"], "both", process)[
            0
        ]
    audit.one(row, result, fit["lex"], True)
    text, changes = casing.apply(result, data.read(home / "case.json"))
    return text, changes, result


def overlap(question, text):
    # A transparent, conservative lexical check. In particular it cannot
    # detect contradictions or recover missing synonyms.
    terms = {w.casefold() for w in corpus.words(question)[1:] if w.isalpha() and len(w) >= 5}
    seen = {w.casefold() for w in corpus.words(text)}
    return len(terms & seen), len(terms)


def admitted(found, total, margin, threshold, mode):
    if mode == "offen":
        return True
    return 2 * found >= total and (mode != "streng" or margin > threshold)


def read_sources(home, questions, docs, mode):
    engine = infer.Engine(home, home, home / "binding_read")
    check(engine.paired, "Gekoppelter Leser erforderlich")
    selected, _ = sources.rank(engine, [("lokal", questions, [d.text for d in docs])])
    rule = data.read(home / "threshold.json")
    check(
        rule["binary"] == data.digest(home / "binding_read")
        and rule["weights"] == data.read(home / "fit.json")["weights"],
        "Unpassende Leseschwelle",
    )
    forms = data.read(home / "form.json")
    facts = []
    for q, item in zip(questions, selected["lokal"], strict=True):
        doc = docs[item["source"]]
        found, total = overlap(q, doc.text)
        if not admitted(found, total, item["margin"], rule["limit"], mode) or (
            mode in ("standard", "streng") and not form.possible(q, item["answer"], forms)
        ):
            return [], q
        facts.append(
            dict(
                frage=q,
                beleg=item["answer"],
                wortabdeckung=[found, total],
                abstand=item["margin"] / infer.SCALE,
                quelle=doc.name,
                seite=doc.page,
                zeichen=[item["start"], item["end"]],
                fundort=item["source"],
            )
        )
    return facts, None


def highlighted(s, pieces):
    parts = []
    cursor = 0
    for p in pieces:
        i, j = p["start"], p["end"]
        nature = ("Ende", "Beleg 1", "Beleg 2", "Gelerntes Wort", "Frage 1", "Frage 2")[p["kind"]]
        parts.append(escape(s[cursor:i]))
        parts.append(f'<span class="k{p["kind"]}" title="{nature}">{escape(s[i:j])}</span>')
        cursor = j
    parts.append(escape(s[cursor:]))
    return "".join(parts)


def proof(path, report, docs):
    sentence = highlighted(report["entwurf"], report["teile"]) or "Kein abgeschlossenes Ergebnis"
    content = []
    for i, f in enumerate(report["belege"], 1):
        excerpt = escape(f["beleg"])
        if "fundort" in f:
            full = docs[f["fundort"]].text
            a, b = f["zeichen"]
            excerpt = (
                escape(full[max(0, a - 120) : a])
                + f"<mark>{excerpt}</mark>"
                + escape(full[b : b + 120])
            )
        label = escape(f["quelle"])
        if "seite" in f:
            label += f" · Seite {f['seite']} · Zeichen [{f['zeichen'][0]}, {f['zeichen'][1]})"
        content.append(
            f"<article><small>Beleg {i} · {label}</small><h2>{escape(f['frage'])}</h2><p>{excerpt}</p></article>"
        )
    with path.open("x", encoding="utf-8") as file:
        file.write("""<!doctype html><html lang="de"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>NERVA · Satz und Belege</title>
<style>body{margin:6vh auto;padding:0 6vw;max-width:52rem;background:#f7f6f1;color:#102e37;font:1rem/1.6 system-ui;overflow-wrap:anywhere}
h1{font:normal clamp(1.7rem,4vw,2.7rem)/1.4 Georgia,serif}h2{font-size:1.12rem}
small{font-size:.85rem;color:#406069}article{padding:1.3rem 0;border-top:1px solid #c1cdca}
.k1,mark{background:#ffdf92;color:inherit}.k2{background:#b4e1ce}.k3{color:#703491}.k4,.k5{border-bottom:1px dotted}
details{padding:1rem 0}</style><main><small>NERVA · Lokaler Satzentwurf</small>""")
        file.write(f"<h1>{sentence}</h1><p>{escape(NOTE)}</p>")
        file.write(
            '<p><span class="k1">Beleg 1</span> · <span class="k2">Beleg 2</span> · <span class="k3">Gelerntes Wort</span> · <span class="k4">Aus der Frage</span></p>'
        )
        file.write(
            f"<details><summary>Ursprüngliche Ausgabe und Eingriffe</summary><p>{escape(report['roh'])}</p><p>{report['schreibweisen']} Änderungen der Großschreibung · {report['sperren']} geänderte Entscheidungen durch die Belegsperre</p></details>"
        )
        file.write("".join(content) + "</main></html>")


def run(opt):
    home = Path(os.environ["NERVA_WRITER"])
    encode.prepare("cpu")
    if not opt.frage:
        opt.frage, opt.text = EXAMPLE
    with TemporaryDirectory() as tmp:
        docs = []
        if opt.antwort:
            facts = [
                dict(frage=q, beleg=a, quelle="Vorgegeben")
                for q, a in zip(opt.frage, opt.antwort, strict=True)
            ]
        else:
            docs = [d for d in reader.sources(opt, Path(tmp)) if d.text.strip()]
            check(docs, "Keine lesbare Textquelle")
            facts, missing = read_sources(home, opt.frage, docs, opt.pruefung)
            if missing:
                reason = "Zu wenig Anhaltspunkte in der gewählten Quelle."
                report = dict(
                    entwurf="",
                    belege=[],
                    beendet=False,
                    hinweis=reason,
                    frage=missing,
                    pruefung=opt.pruefung,
                )
                if opt.beleg:
                    with opt.beleg.open("x", encoding="utf-8") as file:
                        file.write(
                            '<!doctype html><meta charset="utf-8"><title>NERVA</title><p>'
                            + escape(missing)
                            + "</p><p>"
                            + reason
                            + "</p>"
                        )
                print(
                    json.dumps(report, ensure_ascii=False) if opt.json else reason + " " + missing
                )
                return
        text, changes, w = draft(home, opt.frage, [f["beleg"] for f in facts])
        report = dict(
            pruefung="vorgegeben" if opt.antwort else opt.pruefung,
            entwurf=text,
            belege=facts,
            hinweis=NOTE,
            beendet=w["ended"],
            sperren=w["forced"],
            schreibweisen=changes,
            roh=w["sentence"],
            teile=w["pieces"],
        )
        if opt.details:
            report.update(aktionen=w["ids"], ohne_sperre_am_selben_schritt=w["raw"])
        if opt.beleg:
            proof(opt.beleg, report, docs)
        if opt.json:
            print(json.dumps(report, ensure_ascii=False))
        else:
            print(text or "Kein abgeschlossener Satz innerhalb von 48 Schritten.")
            for i, f in enumerate(facts, 1):
                print(f"[{i}] {f['beleg']}  ·  {f['quelle']}")
            if opt.details:
                print(f"Rohfassung  {w['sentence']}")
                print(
                    f"{len(w['ids'])} Schritte, {w['forced']} Eingriffe, {changes} Schreibweisen geändert"
                )
            print(NOTE)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--frage", action="append", default=[], help="Einmal oder zweimal zum selben Ereignis"
    )
    p.add_argument(
        "--antwort", action="append", default=[], help="Wert zur jeweiligen Frage vorgeben"
    )
    p.add_argument("--text", action="append", default=[], help="Quelltext, mehrfach möglich")
    p.add_argument("dateien", nargs="*", type=Path, help="Text, Bild oder PDF-Datei")
    p.add_argument("--seite", type=int)
    p.add_argument(
        "--pruefung",
        choices=("standard", "wort", "streng", "offen"),
        default="standard",
        help="Standard prüft Wortabdeckung und Belegform. Streng verlangt zusätzlich eine hohe Leseschwelle.",
    )
    p.add_argument("--beleg", type=Path, help="Neue lokale HTML-Datei mit den Fundstellen")
    p.add_argument("--json", action="store_true")
    p.add_argument("--details", action="store_true")
    o = p.parse_args()
    src = bool(o.dateien or o.text)
    if len(o.frage) > 2 or any(not q.strip() for q in o.frage) or (src and not o.frage):
        p.error("Eine oder zwei Fragen mit --frage angeben")
    if o.antwort and (src or len(o.antwort) != len(o.frage)):
        p.error("Je eine --antwort pro Frage angeben und Quellen weglassen")
    if o.frage and not src and not o.antwort:
        p.error("Quellen oder vorgegebene Antworten erforderlich")
    if o.seite is not None and (
        len(o.dateien) != 1 or o.text or o.dateien[0].suffix.lower() != ".pdf" or o.seite < 1
    ):
        p.error("--seite erfordert genau eine PDF-Datei und eine positive Seitenzahl")
    if o.beleg and o.beleg.exists():
        p.error("Belegdatei existiert bereits")
    try:
        run(o)
    except (ValueError, KeyError, OSError, subprocess.SubprocessError) as e:
        p.error(str(e))


if __name__ == "__main__":
    main()
