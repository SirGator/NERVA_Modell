"""Wortgruppen aus dem Training und dem aktuellen deutschen Auftrag untersuchen."""

import argparse
from collections import defaultdict
import json
import os
from pathlib import Path
import sqlite3
import subprocess

from capability_lab.experiment import check
from role_feedback.ask import parse_text
from segment_memory.ask import display, interpret
from . import currents, index, context
from .study import MATCHED

VIEWS = ("auswahl", "bisher", "woerter", "gruppen", "situation")


def examples(bank):
    by_id = defaultdict(list)
    for w in sorted(bank["groups"], key=lambda w: (-bank["counts"][w], w)):
        group = bank["groups"][w][-1]
        if len(by_id[group]) < 5 and w.isalpha():
            by_id[group].append(w)
    return by_id


def describe(q, bank, attempt, others, mode, view):
    rows = []
    for w, pos, alternate in zip(q.terms, q.offsets, attempt, strict=True):
        known = bank["groups"].get(w)
        used = known if mode == "learned" else None
        if view == "situation" and w not in bank["counts"]:
            used = alternate

        def peers(pair):
            return [x for x in others.get(pair[-1], ()) if x != w][:4] if pair else []

        rows.append(
            dict(
                text=q.text[slice(*pos)],
                count=bank["counts"].get(w, 0),
                stored=known,
                local=alternate,
                used=used,
                used_examples=peers(used),
                stored_examples=peers(known),
                local_examples=peers(alternate),
            )
        )
    return rows


def infer(binary, base, folder, lines, corpus, view, explain=False):
    check(view in VIEWS, "unknown view")
    rows, steps, config, old = currents.previous(binary, base, lines, corpus)
    ids = [v[0] for v in rows]
    info, bank = index.restore(folder, config)
    if view == "situation" or explain:
        attempts = context.propose(binary, lines, bank)
    mode = "original"
    j, k = 0, 0
    changes = [0] * len(lines)
    answers = rows
    if view == "auswahl":
        mode = info["selection"]["chosen"]
        if mode != "original":
            opt = info["selection"]["best"][mode]
            j, k = opt["quarter"], opt["offset"]
    if view in ("woerter", "gruppen"):
        mode = "wide" if view == "woerter" else "learned"
        j, k = MATCHED
    if view == "situation":
        mode = "learned"
        opt = info["selection"]["best"][mode]
        j, k = opt["quarter"], opt["offset"]
        answers, changes = context.new_read(
            binary, folder, lines, ids, config, old, info, bank, attempts, "new"
        )
    elif j:
        qs = currents.prompts(lines, ids, bank, mode, 1 + 2 * len(config["roles"]))
        new = index.response(binary, folder, info, mode, qs)
        answers = currents.combine(lines, ids, config, old, new, j, k)
    if explain:
        others = examples(bank)
    for i, step in enumerate(steps):
        check(rows[i][0] == answers[i][0], "intent drift")
        step.update(
            view=view,
            reader=mode,
            additional_share=j / 4,
            bias=k / 8,
            adapted=changes[i],
            outer_changed=rows[i] != answers[i],
        )
        if explain:
            step["groups"] = describe(lines[i], bank, attempts[i], others, mode, view)
    return interpret(binary, base, lines, corpus, answers, steps, config)


def group_name(pair):
    return "–" if pair is None else "/".join(map(str, pair))


def explain(row):
    decision = row["decision"]
    title = {"original": "keiner", "wide": "Wortumfeld", "learned": "Wortgruppen"}
    print(f"Zusätzlicher Leser   {title[decision['reader']]}   {decision['additional_share']:.0%}")
    if decision["outer_changed"]:
        print("Die äußeren Angaben haben sich gegenüber dem bisherigen Leser geändert.")
    print(
        "Wort   Häufigkeit   gespeichert   vorgeschlagen   verwendet   Beispiele der verwendeten Gruppe"
    )
    for item in decision["groups"]:
        print(
            item["text"],
            item["count"],
            group_name(item["stored"]),
            group_name(item["local"]),
            group_name(item["used"]),
            ", ".join(item["used_examples"]),
            sep="   ",
        )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--sicht", dest="view", choices=VIEWS, default="auswahl")
    p.add_argument("--massive", action="store_true", help="MASSIVE mit flachen Aufträgen")
    p.add_argument("--erklaeren", action="store_true", help="Wortgruppen und Vergleich zeigen")
    p.add_argument("--tokenisiert", action="store_true", help="MTOP-Wörter an Leerraum trennen")
    p.add_argument("--json", action="store_true", help="Struktur und Textpositionen ausgeben")
    p.add_argument("satz", nargs="+")
    opt = p.parse_args()
    corpus = "massive" if opt.massive else "mtop"
    suffix = "_MASSIVE" if opt.massive else ""
    try:
        text = " ".join(opt.satz)
        check(
            len(text) <= 4096 and all(ch.isprintable() or ch.isspace() for ch in text),
            "Bitte höchstens 4096 druckbare Zeichen eingeben.",
        )
        q = parse_text(text, corpus, opt.tokenisiert)
        check(len(q.terms) <= 256, "Bitte höchstens 256 Wörter und Satzzeichen eingeben.")

        def get(name):
            check(os.getenv(name), f"Bitte {name} setzen.")
            return Path(os.environ[name])

        out, _ = infer(
            get("NERVA_LAB"),
            get("NERVA_SEGMENTS" + suffix),
            get("NERVA_CATEGORIES" + suffix),
            [q],
            corpus,
            opt.view,
            opt.erklaeren,
        )
    except (OSError, ValueError, KeyError, sqlite3.Error, subprocess.CalledProcessError) as err:
        p.error(str(err))
    row = out[0]
    if opt.json:
        if not opt.erklaeren:
            row.pop("decision")
        print(json.dumps(row, ensure_ascii=False))
    else:
        display(row)
        if opt.erklaeren:
            explain(row)


if __name__ == "__main__":
    main()
