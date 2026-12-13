"""Deutsche Anfragen in eine Absicht und ihre Angaben zerlegen. Keine Handlung ausführen."""

import argparse
import json
import os
from pathlib import Path
import subprocess
from allocation.ask import TITLES, LIMIT, locked, store
from allocation.corpus import Utterance
from capability_lab.choice import call
from capability_lab.experiment import check, read, signature
from clarification.crossfit import probe
from clarification.policy import choose
from corroboration.evaluate import read as load
from .corpus import tokenize, decode
from .integration import combine, readers, personal, sentence_key
from .memory import question, job, context
from .signals import best_path, legal

ROLES = {
    "alarm_type": "Weckertyp",
    "app_name": "App",
    "artist_name": "Interpret",
    "audiobook_author": "Hörbuchautor",
    "audiobook_name": "Hörbuch",
    "business_name": "Unternehmen",
    "business_type": "Branche",
    "change_amount": "Änderung",
    "coffee_type": "Kaffeesorte",
    "color_type": "Farbe",
    "cooking_type": "Zubereitung",
    "currency_name": "Währung",
    "date": "Datum",
    "definition_word": "Begriff",
    "device_type": "Gerät",
    "drink_type": "Getränk",
    "email_address": "E-Mail-Adresse",
    "email_folder": "E-Mail-Ordner",
    "event_name": "Ereignis",
    "food_type": "Gericht",
    "game_name": "Spiel",
    "game_type": "Spielart",
    "general_frequency": "Häufigkeit",
    "house_place": "Raum",
    "ingredient": "Zutat",
    "joke_type": "Witzkategorie",
    "list_name": "Liste",
    "meal_type": "Mahlzeit",
    "media_type": "Medium",
    "movie_name": "Film",
    "movie_type": "Filmgenre",
    "music_album": "Album",
    "music_descriptor": "Musikmerkmal",
    "music_genre": "Musikgenre",
    "news_topic": "Nachrichtenthema",
    "order_type": "Bestellart",
    "person": "Person",
    "personal_info": "Persönliche Angabe",
    "place_name": "Ort",
    "player_setting": "Wiedergabe",
    "playlist_name": "Wiedergabeliste",
    "podcast_descriptor": "Podcastmerkmal",
    "podcast_name": "Podcast",
    "radio_name": "Sender",
    "relation": "Beziehung",
    "song_name": "Lied",
    "sport_type": "Sportart",
    "time": "Uhrzeit",
    "time_zone": "Zeitzone",
    "timeofday": "Tageszeit",
    "transport_agency": "Verkehrsunternehmen",
    "transport_descriptor": "Verkehrsmerkmal",
    "transport_name": "Verbindung",
    "transport_type": "Verkehrsmittel",
    "weather_descriptor": "Wettermerkmal",
}
CODES = {"kein": "Ohne Rolle", **ROLES}


def label(tag, names):
    return "kein" if not tag else names[(tag - 1) // 2]


def apply_memory(
    binary,
    line,
    intents,
    first,
    names,
    raw,
    binding,
    directory,
    general=False,
    position=None,
    role=None,
    continuation=False,
):
    learn = position is not None
    check(learn == (role is not None), "--position und --rolle zusammen angeben.")
    check(
        not continuation or (learn and not general and role != "kein"),
        "Eine Fortsetzung ist nur für eine konkrete Rolle im selben Satz möglich.",
    )
    check(not (general or learn) or directory, "Bitte --speicher ORDNER angeben.")
    c = context(first)
    exact = [sentence_key(line, i) for i in range(len(raw))]
    broad = [personal(w) for w in line.terms] if general else []
    lessons = []
    if learn:
        check(1 <= position <= len(raw), "Wortnummer außerhalb der Anfrage.")
        check(role in CODES, "Unbekannte Rolle. --liste zeigt die gültigen Kürzel.")
        i = position - 1
        tag = 0 if role == "kein" else 1 + 2 * names.index(role) + int(continuation)
        lessons = [((broad if general else exact)[i], c, tag)]
    with locked(directory, binding, learn) as prior:
        probes = [(w, c) for w in exact + broad]
        (r,) = call(binary, "allocate", [job("recheck", LIMIT, lessons, probes, prior)])
        check(
            not r["costs"]["refused"],
            "Kein freier Platz oder noch eine Rückfrage offen. Änderung verworfen.",
        )
        choices = r["choices"]
        selected = list(raw)
        sources = ["Modell"] * len(raw)
        questions = {}
        for j in range(len(raw)):
            if choices[j] is not None:
                selected[j], sources[j] = choices[j], "Satz"
            if general:
                word = broad[j]
                match = choices[len(raw) + j]
                if match is not None and choices[j] is None:
                    selected[j], sources[j] = match, "Wort"
                pending = question(r["image"], word)
                if pending:
                    a, b = pending
                    category = intents[a["context"]] if a["context"] < 60 else None
                    questions[word] = dict(
                        word=line.fragment(j, j + 1),
                        intent=category,
                        old=label(a["role"], names),
                        new=label(b["role"], names),
                    )
                    if a["context"] == c and choices[j] is None:
                        sources[j] = "Offen"
        if learn:
            check(
                choices[(len(raw) if general else 0) + i] == tag,
                "Korrektur konnte nicht abgerufen werden.",
            )
            check(
                not continuation or (i > 0 and label(selected[i - 1], names) == role),
                "Das vorherige Wort muss dieselbe Rolle haben.",
            )
            store(directory, binding, r["image"])
        elif prior is not None:
            check(prior == r["image"], "Abruf veränderte den Speicher.")
    return selected, dict(
        used=r["used"],
        sources=sources,
        questions=list(questions.values()),
        provisional="Offen" in sources,
        learned=learn,
        released=r["costs"]["released"],
    )


def infer(binary, root, text, directory=None, **options):
    check(
        0 < len(text) <= 2048 and Utterance("local", text).group,
        "Eine kurze Anfrage mit Wörtern oder Zahlen eingeben.",
    )
    q = tokenize(Utterance("local", text))
    config = load(root / "selection.json")
    settings = load(root / "integration.json")
    model = read(root / "best.json.gz")
    intents = model["names"]
    check(
        model["mode"] == "D"
        and len(intents) == 60
        and set(intents) == set(TITLES)
        and signature([model["training"], intents, model["state"]]) == config["base"]
        and settings["config"] == signature(config)
        and settings["selected"],
        "Modelle und Einstellungen passen nicht zusammen.",
    )
    (scores,) = probe(binary, model, [q])
    first = choose(scores)
    names, direct, seq, trans = readers(binary, [q], [first], root, config)
    check(names == sorted(ROLES), "Unerwartete Rollennamen.")
    chosen = settings["selected"]
    e, t = combine(direct, seq, trans, chosen["mix"], chosen["offset"])
    raw = best_path(e, legal(t))
    binding = signature(["role_memory/1", config, chosen, names])
    selected, info = apply_memory(
        binary, q, intents, first, names, raw, binding, directory, **options
    )
    code = intents[first] if first is not None else None
    spans = [
        dict(role=r, title=ROLES[r], text=q.fragment(a, b), first=a + 1, last=b)
        for a, b, r in decode(selected, names)
    ]
    tokens = [
        dict(
            position=i + 1,
            text=q.fragment(i, i + 1),
            role=label(tag, names),
            continuation=bool(tag and tag % 2 == 0),
            base=label(raw[i], names),
        )
        for i, tag in enumerate(selected)
    ]
    return dict(
        intent=code,
        title=TITLES.get(code, "Keine eindeutige Absicht"),
        arguments=spans,
        tokens=tokens,
        executed=False,
        **info,
    )


def show(result, opt):
    if opt.json:
        print(json.dumps(result, ensure_ascii=False, sort_keys=True))
        return
    print(result["title"], f"({result['intent'] or '–'})")
    if result["provisional"]:
        print("Vorläufige Deutung. Eine frühere Verwendung ist noch offen.")
    for arg in result["arguments"]:
        print(f"  {arg['title']:20s} {arg['text']}")
    if not result["arguments"]:
        print("  Keine Angaben erkannt.")
    if opt.tokens:
        for t, source in zip(result["tokens"], result["sources"], strict=True):
            suffix = " +" if t["continuation"] else ""
            print(f"{t['position']:3d}  {t['text']:20s} {t['role'] + suffix:24s} {source}")
    if opt.speicher:
        if result["learned"]:
            print(
                "Korrektur für das Wort gespeichert."
                if opt.allgemein
                else "Korrektur für diese Wortfolge und Position gespeichert."
            )
        if result["released"]:
            print("Ein Platz wurde wieder frei.")
        print(f"{result['used']} von {LIMIT} Plätzen belegt.")
    if opt.allgemein:
        print("Wortregeln gelten auch in anderen Anfragen. Satzkorrekturen haben Vorrang.")
    for pending in result["questions"]:
        title = TITLES.get(pending["intent"], "Keine eindeutige Absicht")
        print(
            f"Welche Rolle hat „{pending['word']}“ bei „{title}“? Bisher {pending['old']}, neu {pending['new']}."
        )
        print("Frühere Anfrage mit --allgemein --position NUMMER --rolle KÜRZEL bestätigen.")
    print("Keine Handlung ausgeführt.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("frage", nargs="*", help="Kurze Anfrage")
    parser.add_argument("--json", action="store_true", help="Maschinenlesbare Antwort")
    parser.add_argument("--tokens", action="store_true", help="Wortnummern und Rollen anzeigen")
    parser.add_argument("--liste", action="store_true", help="Rollenkürzel anzeigen")
    parser.add_argument(
        "--speicher", type=Path, metavar="ORDNER", help="Eigener privater Ordner für 256 Plätze"
    )
    parser.add_argument("--position", type=int, metavar="NUMMER", help="Wort ab 1 berichtigen")
    parser.add_argument("--rolle", metavar="KÜRZEL", help="Gewünschte Rolle oder kein")
    parser.add_argument(
        "--fortsetzung", action="store_true", help="Das Wort gehört zur vorherigen Angabe"
    )
    parser.add_argument(
        "--allgemein",
        action="store_true",
        help="Auch Wortregeln nutzen. Überträgt Korrekturen auf andere Sätze und kann sie verschlechtern.",
    )
    opt = parser.parse_args()
    action = (
        opt.speicher
        or opt.position is not None
        or opt.rolle is not None
        or opt.allgemein
        or opt.fortsetzung
    )
    if opt.liste:
        if opt.frage or action or opt.tokens:
            parser.error("--liste bitte separat verwenden.")
        if opt.json:
            print(json.dumps(CODES, ensure_ascii=False, sort_keys=True))
        else:
            for k, v in sorted(CODES.items()):
                print(f"{k:24s} {v}")
        return
    if not opt.frage and action:
        parser.error("Die Anfrage fehlt.")
    text = " ".join(opt.frage) or "Stell bitte den Wecker für morgen früh um sieben Uhr"
    if not opt.frage and not opt.json:
        print("Beispiel ·", text)
    try:
        result = infer(
            Path(os.environ["NERVA_LAB"]),
            Path(os.environ["NERVA_TASK"]),
            text,
            opt.speicher,
            general=opt.allgemein,
            position=opt.position,
            role=opt.rolle,
            continuation=opt.fortsetzung,
        )
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as err:
        parser.error(str(err))
    show(result, opt)


if __name__ == "__main__":
    main()
