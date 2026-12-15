"""Live German research log. Reads progress and completed cuts, never controls a VM."""

import argparse
import csv
import os
import time
from datetime import datetime
from pathlib import Path

from baby0.state import atomic, load

from .timeline import timeline


def page(root, totals):
    lines = [
        "# Baby-0 · LR-0086",
        "",
        (
            f"Stand {datetime.now().astimezone().isoformat(timespec='seconds')}. "
            "Ein Takt umfasst 100 ms Modellzeit. Die Hostdauer enthält auch den Gaststart und Sicherungen."
        ),
        "",
        "| Modell | Takte | Ziel | Modellminuten | Hostminuten | Funktionen | Rand / Bewegungen | Bildwechsel | Bedienereingriffe |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for arm, label, limit in [
        ("joint", "Lernend", 864000),
        ("frozen", "Eingefroren", 6000),
        ("random", "Zufall", 6000),
    ]:
        state = load(root / arm / "progress.json")
        a = state["actions"]
        n = sum(a.get(k, 0) for k in ("left", "right", "up", "down"))
        lines.append(
            f"| {label} | {state['step']} | {limit} | {state['step'] / 600:.2f} | "
            f"{state['us'] / 60e6:.2f} | {state['seen'].bit_count()}/12 | {state['blocked']}/{n} | "
            f"{state['changed']} | {state['interventions']} |"
        )
    lines.extend(
        [
            "",
            (
                "Nur gleich lange Abschnitte eignen sich für den Vergleich. Gezählt werden im Gast betätigte Funktionen. "
                "Ein Bildschirmwechsel allein weist keine neue Fähigkeit nach."
            ),
            "",
            "## Verlauf des lernenden Modells",
            "",
            (
                "Die Zeilen beziehen sich jeweils auf ein abgeschlossenes Intervall von zehn simulierten Minuten. "
                "Neue Bilder zählen unterschiedliche RGB-Prüfsummen seit dem ersten Ausgabebild. "
                "Wiederholung meint zwei gleiche aufeinanderfolgende Befehle ohne Warten. "
                "Eine Kopieantwort zählt bei eindeutiger Übereinstimmung mit der Referenz nach zehn Minuten "
                "und bestandenem Schnittvergleich. Das erste Intervall ist der Selbstvergleich."
            ),
            "",
            "| Bis Minute | Neue Funktionen | Neue Bilder | Wiederholungen | Blockierte Bewegungen | Neue Kontakte | Stille / Sättigung | Kopieantworten |",
            "|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    responses = {}
    path = root / "observations" / "responses.csv"
    if path.exists():
        with path.open() as f:
            responses = {int(row["step"]): row for row in csv.DictReader(f)}
    prev = {}
    for row in totals:
        if row["step"] % 6000:
            continue
        v = {k: x - prev.get(k, 0) for k, x in row.items() if isinstance(x, int)}
        result = responses.get(row["step"])
        cell = (
            f"{result['strict']}/{result['baseline_supported']}" if result else "offen"
        )
        lines.append(
            f"| {row['step'] // 600} | {v['functions']} | {v['new_images']} | {v['repeated']} | "
            f"{v['blocked']}/{v['movements']} | {v['growth']} | {v['silent']}/{v['saturated']} | {cell} |"
        )
        prev = row
    status = root / "joint" / "status.json"
    if status.exists():
        end = load(status)
        lines.append("")
        if not end.get("ok"):
            lines.append(
                "Der Prozess meldet einen Abbruch. Grund laut Statusdatei "
                + end["reason"]
                + "."
            )
        elif end["step"] == 864000:
            lines.append(
                "Der Prozess hat die 24 Stunden Modellzeit erreicht. Die Abschlussprüfung steht im Prozessprotokoll."
            )
        else:
            lines.append("Der Prozess wurde vor dem Ziel angehalten.")
    lines.extend(
        [
            "",
            (
                "[Prozessprotokoll](desktop/joint.log) · [Kopieantworten](desktop/observations/responses.csv) · "
                "[Versuchsbericht](../../NERVA_Modell/research/NDM-1.md)"
            ),
            "",
        ]
    )
    return "\n".join(lines).encode()


def run(root, output, watch):
    totals = []
    saved = 0
    while True:
        current = root / "joint" / "current.json"
        if current.exists():
            step = load(current)["step"]
            if step > saved:
                totals = timeline(root / "joint", step)
                saved = step
        atomic(output, page(root, totals))
        if not watch:
            break
        if not load(root / "joint" / "session.json")["running"]:
            # Allow the detached probe to read the final committed model.
            time.sleep(30)
            atomic(output, page(root, totals))
            break
        time.sleep(30)


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--watch", action="store_true")
    args = parser.parse_args()
    run(args.root, args.output, args.watch)
