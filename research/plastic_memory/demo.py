"""Eine eigene Impulsfolge durch vier NERVA-Lernregeln schicken."""
import argparse
import json
from pathlib import Path
import subprocess

from .experiment import INPUTS, RATES, require


def simulate(binary, sequence, layout, shared):
    require(1 <= len(sequence) <= 16 and set(sequence) <= set("ABab"),
            "Die Folge muss 1 bis 16 Zeichen aus A, B, a und b enthalten.")
    require(layout in INPUTS and 0 <= shared <= 4, "Ungültige Eingangsform.")
    cue = [0]*4
    other = [0]*shared + [1]*(4-shared)
    blocks = []
    for symbol in sequence:
        target = int(symbol.upper() == "B")
        blocks.append([dict(earlier=1-target, cue=cue if symbol.isupper() else other, later=target)])
    requests = [dict(rate=r, input=layout, probes=[cue, other], blocks=blocks) for r in RATES]
    raw = subprocess.check_output([binary.resolve(), "plastic"], text=True,
                                  input="".join(json.dumps(x)+"\n" for x in requests))
    records = dict(zip(RATES, map(json.loads, raw.splitlines()), strict=True))
    require(all(len(r["blocks"]) == len(sequence) for r in records.values()), "Unvollständige Messung.")
    return records


def display(records, sequence, which):
    print("Abfrage nach jeder Beobachtung für Reiz", which+1)
    print("Der Abstand ist die Differenz der gemessenen Potenziale B − A.")
    print("Positive Werte sprechen für B, negative für A. Ein Punkt bedeutet Gleichstand.")
    print()
    print(f"{'Schritt':>7} {'Folge':>5} {'Paar-STDP':>12} {'Viertel':>12} {'Sperre':>12} {'Anpassung':>12}")
    for i, symbol in enumerate(sequence):
        row = []
        for r in RATES:
            a,b = records[r]["blocks"][i]["potentials"][which]
            marker = "A" if a > b else "B" if a < b else "·"
            row.append(f"{marker} {b-a:+7.3f}")
        print(f"{i+1:>7} {symbol:>5}" + "".join(f"{cell:>13}" for cell in row))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("folge", nargs="?", default="AAAABBBBBB",
                        help="A oder B für Reiz 1, a oder b für Reiz 2. Maximal 16 Zeichen.")
    parser.add_argument("--gemeinsam", type=int, default=2, choices=range(5),
                        help="Wie viele der vier Merkmale die beiden Reize teilen.")
    parser.add_argument("--eingang", choices=INPUTS, default="coincidence")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        records = simulate(args.binary, args.folge, args.eingang, args.gemeinsam)
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        parser.error(str(error))
    if args.json:
        print(json.dumps(records, allow_nan=False))
        return
    display(records, args.folge, 0)
    if any(c.islower() for c in args.folge):
        print()
        display(records, args.folge, 1)


if __name__ == "__main__":
    main()
