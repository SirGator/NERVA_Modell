"""Deutsche Aufträge lesen, Angaben zusammenführen und Teilaufträge anzeigen. Führt nichts aus."""

import argparse
import json
import os
from pathlib import Path
import sqlite3
import subprocess
from capability_lab.experiment import check
from role_feedback.ask import parse_text, titles
from .index import outer
from .joining import gaps, apply
from .expand import Reader
from .trees import node, literal, nested


def labels(corpus):
    intents, roles = titles(corpus)
    if corpus == "mtop":
        intents = dict(
            intents,
            GET_BIRTHDAY="Geburtstag erfragen",
            GET_EVENT_ATTENDEE="Teilnehmer erfragen",
            GET_TODO="Aufgabe ermitteln",
            REPLY_MESSAGE="Nachricht beantworten",
        )
        roles = dict(
            roles,
            METHOD_MESSAGE="Nachrichtenweg",
            MUTUAL_EMPLOYER="Gemeinsamer Arbeitgeber",
            MUTUAL_SCHOOL="Gemeinsame Schule",
        )
    return intents, roles


def pieces(q, indices):
    result = []
    prev = -2
    for i in indices:
        check(prev < i < len(q.terms), "unsorted positions")
        if i != prev + 1:
            result.append(dict(start=q.offsets[i][0]))
        result[-1]["end"] = q.offsets[i][1]
        prev = i
    for p in result:
        p["text"] = q.text[p["start"] : p["end"]]
    return result


def display_tree(q, root, groups, reader, cut, labels_for_input, remaining):
    intents, roles = labels_for_input
    result = dict(
        intent=root or None,
        title=intents[root] if root else "Keine eindeutige Absicht",
        arguments=[],
    )
    for role, indices in groups:
        terms = tuple(q.terms[k] for k in indices)
        segments = pieces(q, indices)
        item = dict(
            role=role,
            title=roles[role],
            text=" ".join(p["text"] for p in segments),
            pieces=segments,
        )
        if remaining:
            key = (root, role, terms)
            name, voltage = reader.votes[key]
            if voltage > cut:
                children = [(r, indices[a:b]) for a, b, r in reader.boundaries[name, terms]]
                item["request"] = display_tree(
                    q, name, children, reader, cut, labels_for_input, remaining - 1
                )
        result["arguments"].append(item)
    return result


def canonical(q, out):
    """Recover a canonical tree solely from the public structure and text positions."""
    slots = []
    for item in out["arguments"]:
        terms = []
        last = -1
        for part in item["pieces"]:
            start, end = part["start"], part["end"]
            check(
                last <= start < end <= len(q.text) and q.text[start:end] == part["text"],
                "invalid fragment",
            )
            indexes = [i for i, (a, b) in enumerate(q.offsets) if start <= a and b <= end]
            check(
                indexes and q.offsets[indexes[0]][0] == start and q.offsets[indexes[-1]][1] == end,
                "split word",
            )
            terms.extend(q.terms[i] for i in indexes)
            last = end
        check(" ".join(p["text"] for p in item["pieces"]) == item["text"], "value gap")
        if "request" in item:
            slots.append(nested(item["role"], canonical(q, item["request"])))
        else:
            slots.append(literal(item["role"], terms))
    return node(out["intent"] or "", slots)


def infer(binary, folder, lines, corpus):
    answers, traces, config = outer(binary, folder, lines, corpus)
    return interpret(binary, folder, lines, corpus, answers, traces, config)


def interpret(binary, folder, lines, corpus, answers, traces, config):
    """Apply the shared inner reader to predicted spans and recover their text positions."""
    names = config["intents"]
    language = labels(corpus)
    reader = None
    cut = 0
    levels = 0
    if corpus == "mtop":
        mode = config["links"]["method"]
        values = gaps(binary, folder, lines, answers, names, mode)
        states, layouts = apply(lines, answers, names, values, config["links"]["cutoff"])
        reader = Reader(binary, folder, config["tree"]["method"])
        cut = config["tree"]["cutoff"]
        trees = reader.decode(states, cut)
        levels = reader.levels
    else:
        layouts = [[[k] for k in range(len(m))] for _, m in answers]
    output = []
    for idx, (q, (i, marks), trace, layout) in enumerate(
        zip(lines, answers, traces, layouts, strict=True)
    ):
        groups = [
            (marks[ids[0]][2], [t for k in ids for t in range(marks[k][0], marks[k][1])])
            for ids in layout
        ]
        row = display_tree(
            q, names[i] if i is not None else "", groups, reader, cut, language, levels
        )
        trace["joined"] = sum(len(g) - 1 for g in layout)
        row.update(corpus=corpus, decision=trace)
        tree = canonical(q, row)
        if corpus == "mtop":
            check(tree == trees[idx], "display differs from learned tree")
        output.append(row)
    return output, answers


def display(row, explain=False, prefix=""):
    print(prefix + row["title"])
    for item in row["arguments"]:
        print(prefix + "  " + item["title"] + "  " + " … ".join(p["text"] for p in item["pieces"]))
        if "request" in item:
            display(item["request"], prefix=prefix + "    ")
    if explain:
        step = row["decision"]
        names, _ = labels(row["corpus"])
        if step["first"] is None:
            print("Die beiden höchsten Werte liegen zu dicht beieinander.")
            return
        print(
            f"Erste Wahl war „{names[step['first']]}“, die Alternative „{names[step['alternate']]}“."
        )
        print(
            "Die Absicht hat gewechselt."
            if step["switched"]
            else "Die erste Absicht blieb erhalten."
        )
        if step["segmentation_changed"]:
            print("Der zusätzliche Leser hat die Wortmarkierung verändert.")
        if step["joined"]:
            print("Die Punkte zwischen den Textstücken zeigen eine Lücke in der Eingabe.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--massive", action="store_true", help="Flachen MASSIVE-Leser verwenden")
    parser.add_argument(
        "--erklaeren",
        action="store_true",
        help="Absichtswahl und Änderung der Markierungen anzeigen",
    )
    parser.add_argument(
        "--json", action="store_true", help="Struktur mit Originalpositionen ausgeben"
    )
    parser.add_argument(
        "--liste",
        action="store_true",
        help="Alle Kategorien einschließlich innerer Rollen anzeigen",
    )
    parser.add_argument(
        "--tokenisiert", action="store_true", help="Leerraum als MTOP-Wortgrenzen verwenden"
    )
    parser.add_argument("satz", nargs="*")
    opt = parser.parse_args()
    corpus = "massive" if opt.massive else "mtop"
    if opt.liste:
        intents, roles = labels(corpus)
        print(json.dumps(dict(intents=intents, roles=roles), ensure_ascii=False, indent=2))
        return
    try:
        text = " ".join(opt.satz)
        check(
            len(text) <= 4096 and all(ch.isprintable() or ch.isspace() for ch in text),
            "Bitte höchstens 4096 druckbare Zeichen eingeben.",
        )
        q = parse_text(text, corpus, opt.tokenisiert)
        check(len(q.terms) <= 256, "Bitte höchstens 256 Wörter und Satzzeichen eingeben.")
        key = "NERVA_SEGMENTS_MASSIVE" if opt.massive else "NERVA_SEGMENTS"
        check(os.getenv(key) and os.getenv("NERVA_LAB"), f"Bitte {key} und NERVA_LAB setzen.")
        rows, _ = infer(Path(os.environ["NERVA_LAB"]), Path(os.environ[key]), [q], corpus)
        row = rows[0]
    except (OSError, ValueError, KeyError, sqlite3.Error, subprocess.CalledProcessError) as err:
        parser.error(str(err))
    if opt.json:
        if not opt.erklaeren:
            row.pop("decision")
        print(json.dumps(row, ensure_ascii=False))
    else:
        display(row, opt.erklaeren)


if __name__ == "__main__":
    main()
