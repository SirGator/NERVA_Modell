"""Lokale Textprüfung mit einem vortrainierten Leser und zwei NERVA-Ausgängen."""

import argparse
import json
import os
from pathlib import Path
import subprocess
from unicodedata import normalize

from capability_lab.choice import call
from capability_lab.experiment import check
from .evaluate import read
from .field import channel
from .synapses import probe, advantage
from .text_model import Observer

RELATIONS = ("stützt", "offen", "widerspricht")


def clean(s):
    v = " ".join(normalize("NFC", s).split())
    check(v and all(c.isprintable() for c in v), "Leere Angabe oder Steuerzeichen")
    return v


def distinct(entries):
    origins, contents = {}, set()
    for name, text in entries:
        name, text = clean(name), clean(text)
        key = name.casefold()
        check(origins.setdefault(key, text) == text, "Verschiedene Texte für denselben Ursprung")
        if text not in contents:
            contents.add(text)
            yield name, text


def evidence(binary, model, weights, text, claim):
    (prob,) = model.predict([(text, claim)])
    (record,) = probe(binary, [(weights, [channel(prob)])])
    volts = record["volts"][0]
    best = max(range(3), key=prob.__getitem__)
    winner = advantage(volts)
    # A missing entailment can also mean a neutral statement.
    # Neither a neutral reading nor conflicting signals can cast a vote.
    vote = None
    if prob.count(prob[best]) == 1:
        if best == 0 and winner > 1e-5:
            vote = 1
        if best == 2 and winner < -1e-5:
            vote = 0
    return dict(leser=RELATIONS[best], impulse=volts, stimme=vote)


def judge(binary, entries, inspect):
    """Stop at agreement, or read one more decisive source after disagreement."""
    sources = list(distinct(entries))
    seen = []
    bits = []
    conflict = False
    for name, text in sources:
        result = inspect(text)
        seen.append(dict(quelle=name, **result))
        bit = result["stimme"]
        if bit is None:
            continue
        check(bit in (0, 1), "Ungültige Stimme")
        bits.append(bit)
        if len(bits) == 2:
            x, y = bits
            (mask,) = call(
                binary, "corroboration", [dict(op="conflict", measurements=[[1 - x, x, 1 - y, y]])]
            )
            conflict = mask[0]
            check(conflict == (x != y), "Abweichender Konfliktimpuls")
            if not conflict:
                break
        if len(bits) == 3:
            break
    vote = bits[-1] if len(bits) >= 2 + int(conflict) else None
    return dict(
        urteil={None: "offen", 1: "gestützt", 0: "widersprochen"}[vote],
        konfliktimpuls=conflict,
        kopien=len(entries) - len(sources),
        ungeprueft=len(sources) - len(seen),
        gelesen=seen,
    )


def main():
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog="Reihenfolge der Quellen bestimmt die Abfrage. Textbezug allein belegt keine Tatsache.",
    )
    parser.add_argument("--aussage")
    parser.add_argument("--quelle", nargs=2, action="append", metavar=("URSPRUNG", "TEXT"))
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    sample = args.aussage is None and not args.quelle
    if sample:
        args.aussage = "Die Brücke wurde 1967 eröffnet."
        args.quelle = [
            ("Archiv", "Die Brücke wurde 1967 eröffnet."),
            ("Notiz", "Die Brücke wurde nicht 1967 eröffnet, sondern erst 2022."),
            ("Chronik", "Im Jahr 1967 fand die Eröffnung der Brücke statt."),
        ]
    elif args.aussage is None or not args.quelle:
        parser.error("--aussage und mindestens eine --quelle zusammen angeben")
    try:
        claim = clean(args.aussage)
        binary = Path(os.environ["NERVA_LAB"])
        weights = read(Path(os.environ["NERVA_KONTAKTE"]))["weights"]
        model = Observer(Path(os.environ["NERVA_NLI"]))
        report = judge(
            binary, args.quelle, lambda text: evidence(binary, model, weights, text, claim)
        )
    except (ValueError, KeyError, OSError, RuntimeError, subprocess.SubprocessError) as err:
        parser.error(str(err))
    if args.json:
        print(json.dumps(dict(aussage=claim, beispiel=sample, **report), ensure_ascii=False))
        return
    print(("Fiktives Beispiel · " if sample else "Aussage · ") + claim)
    for row in report["gelesen"]:
        state = {None: "Enthaltung", 1: "dafür", 0: "dagegen"}[row["stimme"]]
        print(f"{row['quelle']} · Leser {row['leser']} · gemeinsame Stimme {state}")
    print("Konfliktimpuls · " + ("ja" if report["konfliktimpuls"] else "nein"))
    print(f"Kopien {report['kopien']} · nicht mehr gelesen {report['ungeprueft']}")
    print("Urteil der gelesenen Texte · " + report["urteil"])
    print(
        "Mindestens zwei übereinstimmende Stimmen erforderlich. Die Quellen können voneinander abhängen."
    )


if __name__ == "__main__":
    main()
