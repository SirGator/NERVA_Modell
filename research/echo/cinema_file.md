# F1-Filme lokal reproduzieren

Der Export arbeitet offline mit einem vollständigen [F1-Archiv](FILE_PAIR.md).
Er startet weder die VM noch das Modell und veröffentlicht nichts. Neben den
Versuchsordnern benötigt die Prüfung das zugehörige `observe` und
`source/instruction.py` aus demselben Archiv. Die Messdaten, Prüfsummen
der Gastfilme und redaktionellen Notizen bleiben beim Archiv.

## Installation

Ab `NERVA_Modell/research` auf Linux. Benötigt werden Python ab 3.11 mit
Pillow, Fontconfig mit Inter und Liberation Sans, FFmpeg mit libx264,
drawtext und ssim, ffprobe sowie Node.js ab 20 mit npm. Die folgenden
Befehle installieren das Canvas-Modul außerhalb des Repositorys.

```sh
deps="${XDG_DATA_HOME:-$HOME/.local/share}/nerva-cinema"
npm install --prefix "$deps" --ignore-scripts --no-save --no-package-lock @napi-rs/canvas@1.2.1
export NODE_PATH="$deps/node_modules"
```

## Sichtung und Export

`run` bezeichnet einen vollständigen Lauf mit dem ursprünglichen Namen
`closed-contents`, `closed-location`, `open-contents` oder `open-location`.

```sh
run="$ARCHIV/closed-contents"
python3 -B -m echo.cinema_file --prepare "$run"
```

Bei vorhandener `cinema_review.json` entfällt `--prepare`. Für neue Aufnahmen
die Datei anhand von `guest.mp4` ausfüllen. `result` beschreibt das
tatsächlich sichtbare Endergebnis auf Englisch. Unter `cues` mindestens
fünf Paare aus Bildnummer und einzeiligem englischem Kommentar eintragen.
Die Bildnummern beginnen bei null und steigen nach der Übergabe streng an
(10 Bilder/s). Einrichtung und Übergabe erhalten automatisch Untertitel.
Die SHA-256-Prüfsumme bindet die Notizen an den Gastfilm.

```sh
python3 -B -m echo.cinema_file "$run"
python3 -B -m echo.cinema_file --verify "$run"
```

Der erste Befehl erzeugt `cinema/` mit Vollfassung, 1,5-facher Wiedergabe
aller Bilder, englischen Begleittexten, SRT, Kapiteln, Thumbnail,
Bildzuordnung und Herkunftsnachweis. Vorhandene Ausgaben bleiben erhalten.
Der zweite Befehl rendert temporär neu und vergleicht die Dateien per
SHA-256. Er lässt `Provenance.json` aus, da diese Datei die Versionen der
Quellen protokolliert. Andere Schriften, Codecs oder Bibliotheksversionen
können die Bytes verändern. Geprüft mit Python 3.14, Pillow 13, Node.js 26
und FFmpeg 9.1 auf Linux x86-64.
