"""Englische Fragen beantworten, deren Antwort wörtlich im Satz steht."""

import argparse
from fractions import Fraction
from itertools import permutations
import json
import os
from pathlib import Path
from capability_lab.experiment import check, read, signature
from corroboration.evaluate import read as load
from .course import MODES
from .free import BRANCHES
from .groups import Gates
from .network import load_net, words
from .reader import Reader
from .trial import currents, score, advantages, SCALE
from .candidates import shortlist


class OpenReader(Reader):
    def __init__(self, binary, root):
        self.binary = Path(binary)
        self.locate = load_net(root / "loc", "locate")
        selection = load(root / "transfer/policy.json")
        self.mode = selection["choice"]
        check(self.mode in BRANCHES, "Kein QAMR-Leser ausgewählt")
        self.answer = load_net(root / self.mode, "answer")
        data = read(root / "store/gates.json.gz")
        meta = load(root / "store/gates.json")
        check(
            self.mode == self.answer["mode"]
            and selection["nets"][self.mode] == signature(self.answer)
            and meta["digest"] == signature(data)
            and meta["locate"] == signature(self.locate),
            "Abweichender Leser oder Gruppen",
        )
        self.gates = Gates(data)

    def route(self, x):
        codes, known = self.gates.route(x)
        return codes["grounded"] if self.mode in ("group", "combined") else [0] * len(x), known


def build(binary, root, free):
    if free:
        return OpenReader(binary, root)
    name = load(root / "policy/policy.json")["choice"]
    check(name in MODES, "Unbekannter Leser")
    return Reader(binary, root / "loc", root / "groups", root / name, root / "policy")


def candidate(tokens, text):
    seq = words(text)
    starts = [i for i in range(len(tokens)) if tokens[i : i + len(seq)] == seq]
    check(seq and len(starts) == 1, "Jede vorgeschlagene Antwort muss genau einmal vorkommen")
    return starts[0], starts[0] + len(seq)


def match(table):
    """For 2 or 3 supplied spans, report ties and the sharp entrywise error radius."""

    def value(p):
        return sum(row[j] for row, j in zip(table, p, strict=True))

    perms = list(permutations(range(len(table))))
    best = max(map(value, perms))
    winners = [p for p in perms if value(p) == best]
    if len(winners) > 1:
        return dict(optima=len(winners), order=None, radius=0.0)
    order = winners[0]
    gaps = advantages([[row[i] for i in order] for row in table])
    radius = min(Fraction(d, 2 * m * SCALE) for d, m in gaps)
    return dict(optima=1, order=list(order), radius=float(radius))


def prepare(sentence, questions, candidates):
    tokens = words(sentence)
    check(1 <= len(tokens) <= 512, "Der Satz braucht 1 bis 512 Wörter einschließlich Satzzeichen")
    check(
        questions and all(1 <= len(words(q)) <= 64 for q in questions),
        "Je Frage sind 1 bis 64 Wörter einschließlich Satzzeichen möglich",
    )
    check(
        all(len(t.encode()) <= 4096 for t in tokens + words(" ".join(questions))), "Zu langes Wort"
    )
    spans = []
    if candidates:
        check(
            len(questions) == len(candidates) in (2, 3),
            "Bitte zwei oder drei Fragen mit ebenso vielen Vorschlägen angeben",
        )
        spans = [candidate(tokens, t) for t in candidates]
        check(len(set(spans)) == len(spans), "Doppelter Vorschlag")
    return [dict(tokens=tokens, question=q) for q in questions], spans


def evaluate(reader, x, spans, limit=1):
    p = reader.anchor(x)
    c, known = reader.route(x)
    replies = reader.query(x, p, c, details=bool(spans) or limit > 1)
    tokens = x[0]["tokens"]
    rows = []
    for q, r, i, k, f in zip(x, replies, p, c, known, strict=True):
        a, b = r["span"]
        rows.append(
            dict(
                question=q["question"],
                answer=" ".join(tokens[a:b]),
                span=[a, b],
                anchor=i,
                pivot=tokens[i],
                gate=k,
                familiar=f,
                gap=r["gap"],
            )
        )
        if limit > 1:
            rows[-1]["more"] = [
                dict(answer=" ".join(tokens[u:v]), span=[u, v]) for u, v in shortlist(r, limit)[1:]
            ]
    info = dict(mode=reader.mode, tokens=tokens, answers=rows)
    if spans:
        table = [[score(row, t) for t in spans] for row in map(currents, replies)]
        binding = match(table)
        binding["candidates"] = [" ".join(tokens[a:b]) for a, b in spans]
        info["binding"] = binding
    return info


def display(info, details):
    if details:
        print(f"Leser {info['mode']} · Wortpositionen ab 0 · Abstand ist keine Wahrscheinlichkeit")
    for row in info["answers"]:
        print(row["question"], "→", row["answer"])
        if details:
            a, b = row["span"]
            gap = "–" if row["gap"] is None else f"{row['gap']:.4f}"
            form = "bekannt" if row["familiar"] else "neu"
            print(
                f"  [{a}, {b}) · Bezug {row['pivot']} [{row['anchor']}] · Gruppe {row['gate']} · Form {form} · Abstand {gap}"
            )
        for i, other in enumerate(row.get("more", []), 2):
            print(f"  {i}. {other['answer']}")
    if "binding" in info:
        binding = info["binding"]
        print("Getrennte Prüfung mit angebotenen Antworten")
        if binding["order"] is None:
            print(f"Gleichstand zwischen {binding['optima']} Zuordnungen")
        else:
            for row, i in zip(info["answers"], binding["order"], strict=True):
                print(row["question"], "→", binding["candidates"][i])
            print(f"Störgrenze pro Tabellenwert ≈ {binding['radius']:.6g} (strikt darunter)")


def main():
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog="Der Leser wählt immer eine Textstelle. Antworten können falsch sein, auch wenn der Satz keine Antwort enthält.",
    )
    parser.add_argument("--satz", required=True)
    parser.add_argument("--frage", required=True, action="append", help="mehrfach möglich")
    parser.add_argument(
        "--kandidat",
        action="append",
        help="zwei oder drei mögliche Antworten für eine zusätzliche Zuordnungsprobe",
    )
    parser.add_argument(
        "--frei", action="store_true", help="auf freier formulierten Fragen nachgeschulter Leser"
    )
    parser.add_argument(
        "--anzahl", type=int, choices=range(1, 9), default=1, help="Vorschläge je Frage"
    )
    parser.add_argument("--erklaeren", action="store_true")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--modell", type=Path, default=os.getenv("NERVA_EVENTS"))
    parser.add_argument("--programm", type=Path, default=os.getenv("NERVA_LAB"))
    args = parser.parse_args()
    if args.modell is None or args.programm is None:
        parser.error("Bitte --modell und --programm oder NERVA_EVENTS und NERVA_LAB setzen")
    try:
        x, spans = prepare(args.satz, args.frage, args.kandidat)
        result = evaluate(build(args.programm, args.modell, args.frei), x, spans, args.anzahl)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    if args.json:
        print(json.dumps(result, ensure_ascii=False, allow_nan=False))
    else:
        display(result, args.erklaeren)


if __name__ == "__main__":
    main()
