"""Deutsche Aufträge als Absicht und Angaben lesen. Führt keine Aufträge aus."""

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
from unicodedata import normalize

from allocation.ask import TITLES
from allocation.corpus import Utterance, words
from capability_lab.experiment import check, signature
from clarification.crossfit import probe
from corroboration.evaluate import read as load
from role_memory.ask import ROLES as MASSIVE_ROLES
from role_memory.corpus import tokenize
from .circuit import collect, gaps, model, route
from .context import offer
from .corpus import Request
from .labels import INTENTS, ROLES
from .path_study import BASE, again, candidates


def parse_text(text, corpus="mtop", separated=False, key="local"):
    text = normalize("NFC", text)
    check(words(text), "Bitte einen Auftrag mit Wörtern eingeben.")
    check(not any(0x3400 <= ord(ch) <= 0x34FE for ch in text), "Reserviertes Rollensymbol.")
    if corpus == "massive":
        check(not separated, "Die manuelle Worttrennung ist nur bei MTOP verfügbar.")
        return tokenize(Utterance(key, text))
    check(corpus == "mtop", "Unbekanntes Modell.")
    hits = list(re.finditer(r"\S+" if separated else r"\w+|[^\w\s]", text))
    return Request(key, text, tuple(m[0].casefold() for m in hits), tuple(m.span() for m in hits))


def infer(binary, folder, lines, corpus):
    """Run only the selected reader combination. No test outputs or labels are needed."""
    models = folder / "models"
    trajectory = folder / "trajectory"
    info = load(models / "readers.json")
    policy = load(folder / "development/policy.json")
    choice = load(folder / "tuning/choice.json")
    check(corpus == info["corpus"] and policy["models"] == signature(info), "Falsches Modell.")
    check(
        choice["inputs"]
        == dict(policy=signature(policy), training=signature(load(trajectory / "training.json"))),
        "Auswahl passt nicht zu den Gewichten.",
    )
    view = policy["deployed"]
    key = choice["chosen"]
    if view == "neutral":
        stub = collect(binary, models, lines, controls=False)
    else:
        values = probe(binary, model(models, info, "best"), lines)
        pairs = [offer(v) for v in values]
        stub = dict(
            first=[[a, []] for a, _ in pairs],
            second=[[b, []] for _, b in pairs],
            gap=gaps(values, pairs, early=True),
        )
    if key == "original":
        kind, setting = "old", BASE
    else:
        kind, phase = key.split("_")
        check(kind in ("old", "new") and phase in ("fresh", "pinned"), "Unbekannter Leser.")
        setting = choice["settings"][kind]
    at = candidates(binary, models, trajectory, info, lines, stub, kind)
    first, second = at(setting)
    support = (first, second)
    if key.endswith("_pinned"):
        old = (
            at
            if kind == "old"
            else candidates(binary, models, trajectory, info, lines, stub, "old")
        )
        support = old(BASE)
    bits = again(binary, models, info, lines, stub, policy, *support)
    answers = route(dict(first=first, second=second), bits)
    cfg = policy["selected"][view]
    names = info["intents"]

    def name(row):
        return None if row[0] is None else names[row[0]]

    traces = [
        dict(
            first=name(x),
            alternate=name(y),
            gap=gap,
            switched=bit,
            reader=key,
            view=view,
            gain=cfg["gain"],
            hold=cfg["hold"],
        )
        for x, y, gap, bit in zip(first, second, stub["gap"], bits, strict=True)
    ]
    return answers, traces, names


def titles(corpus):
    return (INTENTS, ROLES) if corpus == "mtop" else (TITLES, MASSIVE_ROLES)


def present(q, answer, trace, names, corpus, explain):
    intent, spans = answer
    labels, roles = titles(corpus)
    index = None if intent is None else names[intent]
    result = dict(
        corpus=corpus,
        intent=index,
        title=labels[index] if index else "Keine eindeutige Absicht",
        arguments=[
            dict(
                role=r,
                title=roles[r],
                text=q.fragment(a, b),
                start=q.offsets[a][0],
                end=q.offsets[b - 1][1],
            )
            for a, b, r in spans
        ],
    )
    if explain:
        result["decision"] = trace
    return result


def display(result):
    print(result["title"])
    for item in result["arguments"]:
        print(f"  {item['title']}  {item['text']}")
    if "decision" not in result:
        return
    step = result["decision"]
    if step["first"] is None:
        print("Die beiden höchsten Werte liegen zu dicht beieinander.")
        return
    labels, _ = titles(result["corpus"])
    print(
        f"Erste Wahl war „{labels[step['first']]}“, die Alternative „{labels[step['alternate']]}“."
    )
    print(
        "Der Rückweg hat die Wahl geändert."
        if step["switched"]
        else "Die erste Wahl blieb erhalten."
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--massive", action="store_true", help="MASSIVE mit 60 Absichten verwenden")
    parser.add_argument(
        "--tokenisiert", action="store_true", help="MTOP-Wortgrenzen durch Leerraum vorgeben"
    )
    parser.add_argument(
        "--erklaeren", action="store_true", help="Beide Vorschläge und Wechsel anzeigen"
    )
    parser.add_argument(
        "--json", action="store_true", help="Strukturierte Ausgabe mit Zeichenpositionen"
    )
    parser.add_argument(
        "--liste", action="store_true", help="Alle unterstützten Absichten und Rollen anzeigen"
    )
    parser.add_argument("satz", nargs="*")
    opt = parser.parse_args()
    corpus = "massive" if opt.massive else "mtop"
    if opt.liste:
        labels, roles = titles(corpus)
        print(json.dumps(dict(intents=labels, roles=roles), ensure_ascii=False, indent=2))
        return
    try:
        text = " ".join(opt.satz)
        check(
            len(text) <= 4096 and all(ch.isprintable() or ch.isspace() for ch in text),
            "Bitte höchstens 4096 druckbare Zeichen eingeben.",
        )
        q = parse_text(text, corpus, opt.tokenisiert)
        check(len(q.terms) <= 256, "Bitte höchstens 256 Wörter und Satzzeichen eingeben.")
        var = "NERVA_FEEDBACK_MASSIVE" if opt.massive else "NERVA_FEEDBACK"
        check(os.getenv(var) and os.getenv("NERVA_LAB"), f"Bitte {var} und NERVA_LAB setzen.")
        answers, traces, names = infer(
            Path(os.environ["NERVA_LAB"]), Path(os.environ[var]), [q], corpus
        )
        data = present(q, answers[0], traces[0], names, corpus, opt.erklaeren)
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as err:
        parser.error(str(err))
    if opt.json:
        print(json.dumps(data, ensure_ascii=False))
    else:
        display(data)


if __name__ == "__main__":
    main()
