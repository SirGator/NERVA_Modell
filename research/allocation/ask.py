"""Deutsche Absichten lokal erkennen und einzelne Zuordnungen berichtigen."""

import argparse
from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import stat
import subprocess
import tempfile
from capability_lab.choice import call
from capability_lab.experiment import read, check, signature, dump
from .corpus import Utterance
from .storage import pairs, plan

TITLES = {
    "datetime_query": "Uhrzeit oder Datum abfragen",
    "iot_hue_lightchange": "Lichtfarbe ändern",
    "transport_ticket": "Fahrkarte suchen oder buchen",
    "takeaway_query": "Essenslieferung erfragen",
    "qa_stock": "Aktienkurs abfragen",
    "general_greet": "Begrüßung",
    "recommendation_events": "Veranstaltung empfehlen",
    "music_dislikeness": "Musik negativ bewerten",
    "iot_wemo_off": "Steckdose ausschalten",
    "cooking_recipe": "Rezept suchen",
    "qa_currency": "Währung umrechnen",
    "transport_traffic": "Verkehrslage abfragen",
    "general_quirky": "Ungewöhnliche Gesprächsanfrage",
    "weather_query": "Wetter abfragen",
    "audio_volume_up": "Lautstärke erhöhen",
    "email_addcontact": "Kontakt hinzufügen",
    "takeaway_order": "Essen bestellen",
    "email_querycontact": "Kontakt suchen",
    "iot_hue_lightup": "Licht heller stellen",
    "recommendation_locations": "Ort empfehlen",
    "play_audiobook": "Hörbuch abspielen",
    "lists_createoradd": "Liste anlegen oder ergänzen",
    "news_query": "Nachrichten abfragen",
    "alarm_query": "Wecker abfragen",
    "iot_wemo_on": "Steckdose einschalten",
    "general_joke": "Witz erzählen",
    "qa_definition": "Begriff erklären",
    "social_query": "Soziales Netzwerk abfragen",
    "music_settings": "Musikeinstellungen ändern",
    "audio_volume_other": "Lautstärke einstellen oder abfragen",
    "calendar_remove": "Termin löschen",
    "iot_hue_lightdim": "Licht dimmen",
    "calendar_query": "Kalender abfragen",
    "email_sendemail": "E-Mail senden",
    "iot_cleaning": "Reinigungsgerät bedienen",
    "audio_volume_down": "Lautstärke senken",
    "play_radio": "Radio abspielen",
    "cooking_query": "Frage zum Kochen",
    "datetime_convert": "Zeitzone umrechnen",
    "qa_maths": "Rechenaufgabe stellen",
    "iot_hue_lightoff": "Licht ausschalten",
    "iot_hue_lighton": "Licht einschalten",
    "transport_query": "Verbindung oder Fahrplan abfragen",
    "music_likeness": "Musik positiv bewerten",
    "email_query": "E-Mails abfragen",
    "play_music": "Musik abspielen",
    "audio_volume_mute": "Ton stummschalten",
    "social_post": "Beitrag veröffentlichen",
    "alarm_set": "Wecker stellen",
    "qa_factoid": "Sachfrage stellen",
    "calendar_set": "Termin eintragen",
    "play_game": "Spiel starten",
    "alarm_remove": "Wecker löschen",
    "lists_remove": "Listeneintrag löschen",
    "transport_taxi": "Taxi bestellen",
    "recommendation_movies": "Film empfehlen",
    "iot_coffee": "Kaffeemaschine bedienen",
    "music_query": "Musikinformationen abfragen",
    "play_podcasts": "Podcast abspielen",
    "lists_query": "Liste abfragen",
}

FORMAT = "nerva-de-intent/1"
LIMIT = 256


def validate(record, binding):
    check(
        isinstance(record, dict)
        and set(record) == {"format", "binding", "image", "digest"}
        and record.get("format") == FORMAT
        and record.get("binding") == binding,
        "Der Speicher gehört nicht zu diesem Modell.",
    )
    image = record["image"]
    check(
        isinstance(image, dict)
        and signature(image) == record["digest"]
        and isinstance(image.get("traces"), list)
        and len(image["traces"]) == LIMIT,
        "Speicher beschädigt.",
    )
    return image


def store(directory, binding, image):
    record = dict(format=FORMAT, binding=binding, image=image, digest=signature(image))
    with tempfile.NamedTemporaryFile(dir=directory, delete=False) as tmp:
        path = Path(tmp.name)
        try:
            tmp.write(dump(record))
            tmp.flush()
            os.fsync(tmp.fileno())
            os.replace(path, directory / "kontakte.json")
        finally:
            path.unlink(missing_ok=True)


@contextmanager
def locked(directory, binding, write):
    if directory is None:
        check(not write, "Zum Lernen einen privaten Ordner mit --speicher angeben.")
        yield None
        return
    if write:
        directory.mkdir(mode=0o700, exist_ok=True)
    check(not directory.is_symlink() and directory.is_dir(), "Kein eigener Speicherordner.")
    fd = os.open(directory, os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        info = os.fstat(fd)
        check(
            info.st_uid == os.getuid() and info.st_mode & 0o077 == 0,
            "Speicherordner benötigt private Rechte (700).",
        )
        fcntl.flock(fd, fcntl.LOCK_EX if write else fcntl.LOCK_SH)
        path = directory / "kontakte.json"
        files = set(os.listdir(fd))
        if not files and write:
            yield None
        else:
            check(
                files == {"kontakte.json"},
                "Bitte einen eigenen leeren oder bereits eingerichteten Speicherordner wählen.",
            )
            info = path.lstat()
            check(
                stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_size <= 16_000_000,
                "Ungültige Speicherdatei.",
            )
            yield validate(json.loads(path.read_bytes()), binding)
    finally:
        os.close(fd)


def infer(binary, file, text, teacher, directory):
    check(0 < len(text) <= 2048, "Bitte eine kurze deutsche Anfrage eingeben.")
    model = read(file)
    names = model["names"]
    check(len(names) == 60 and set(names) == set(TITLES), "Unbekannte Kategorien.")
    key = Utterance("local", text)
    check(bool(key.group), "Bitte Wörter oder Zahlen eingeben.")
    (cue,) = pairs([key], model)
    learn = teacher is not None
    if learn:
        check(teacher in names, "Diese Kategorie fehlt. --liste zeigt die gültigen Kürzel.")
    lessons = [[cue, names.index(teacher)]] if learn else []
    binding = signature([model["training"], names, model["state"]])

    def name(i):
        return None if i is None else names[i]

    with locked(directory, binding, learn) as prior:
        job = dict(
            op="stream",
            state=model["state"],
            plans=[plan("selective", LIMIT)],
            phases=[dict(lessons=lessons, probes=[cue])],
            prior=prior,
        )
        ((result,),) = call(binary, "allocate", [job])
        f = result["frames"][0]
        r = f["probes"][0]
        chosen = name(r["choice"])
        if learn:
            check(chosen == teacher, "Korrektur nicht abrufbar.")
            store(directory, binding, result["image"])
        elif prior is not None:
            check(result["image"] == prior, "Abruf veränderte den Speicher.")
    return dict(
        code=chosen,
        title=TITLES.get(chosen, "Keine eindeutige Wahl"),
        base=name(r["base"]),
        source="Speicher" if r["exact"] is not None else "Grundmodell",
        known=len(cue[0]) - 1,
        used=f["used"],
        capacity=LIMIT,
        before=name(f["before"][0]["choice"]) if learn else None,
        learned=learn,
        evicted=f["costs"]["evicted"],
        released=f["costs"]["restored"],
        executed=False,
    )


def main():
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog="Nur Klassifikation. Keine Ausführung. Lokale Korrekturen können Rückschlüsse auf Eingaben erlauben.",
        allow_abbrev=False,
    )
    parser.add_argument("frage", nargs="*", help="Kurze Anfrage auf Deutsch")
    parser.add_argument("--liste", action="store_true", help="Alle Kürzel anzeigen")
    parser.add_argument("--lernen", metavar="KÜRZEL", help="Antwort korrigieren oder bestätigen")
    parser.add_argument(
        "--speicher",
        type=Path,
        metavar="ORDNER",
        help="Privater Ordner für 256 Plätze. Ohne Angabe bleibt der Abruf zustandslos.",
    )
    parser.add_argument("--json", action="store_true", help="Maschinenlesbare Antwort")
    opt = parser.parse_args()
    if opt.liste:
        if opt.frage or opt.lernen is not None or opt.speicher:
            parser.error("--liste bitte separat verwenden.")
        if opt.json:
            print(json.dumps(TITLES, ensure_ascii=False, sort_keys=True))
        else:
            for k, v in sorted(TITLES.items()):
                print(f"{k:26s} {v}")
        return
    if not opt.frage and (opt.lernen is not None or opt.speicher is not None):
        parser.error("Die Anfrage fehlt.")
    text = " ".join(opt.frage) if opt.frage else "Wie wird das Wetter morgen in Berlin?"
    if not opt.frage and not opt.json:
        print("Beispiel ·", text)
    try:
        result = infer(
            Path(os.environ["NERVA_LAB"]),
            Path(os.environ["NERVA_INTENT"]),
            text,
            opt.lernen,
            opt.speicher,
        )
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as err:
        parser.error(str(err))
    if opt.json:
        print(json.dumps(result, ensure_ascii=False, sort_keys=True))
        return
    if result["learned"]:
        print("Vorher ·", TITLES.get(result["before"], "Keine eindeutige Wahl"))
    print(f"{result['title']} ({result['code'] or '–'}) · {result['source']}")
    if result["known"] == 0 and result["source"] == "Grundmodell":
        print("Keine bekannten Textmerkmale. Die Wahl beruht allein auf dem konstanten Eingang.")
    if opt.speicher:
        print(f"{result['used']} von {LIMIT} Plätzen belegt.")
    if result["evicted"]:
        print("Ein älterer Eintrag wurde verdrängt.")
    if result["released"]:
        print("Die allgemeine Zuordnung passt wieder. Ein Platz wurde frei.")
    print("Nur die Absicht wurde ausgewertet. Keine Handlung ausgeführt.")


if __name__ == "__main__":
    main()
