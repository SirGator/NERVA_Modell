# E8 · Unterricht geben und die Versuche wiederholen

[Ergebnisse](E8-results.md) · [Versuchsplan](E8.md) ·
[Zweite Dosis](E8b.md) · [Lehrer](tutor.py) · [Steuerung](lesson.py) ·
[Schaltung](../examples/echo/lesson.rs)

## Menschliche Anleitung

Der Modus `--source human` meldet im Bedienterminal den gezeigten Reiz
und die auf dem Gastbild nachgewiesene Antwort. Die leere Eingabe wird
als Stille angezeigt. Zum Unterrichten eine der drei Nummern eingeben
oder einen eigenen kurzen Satz schreiben. Erlaubt sind 1 bis 26
englische Kleinbuchstaben und einzelne Leerzeichen zwischen Wörtern.
Die Eingabetaste am Bedienrechner bestätigt ausschließlich die Auswahl.
Das Programm tippt den Text sichtbar im Gast, ohne die Zeile abzuschicken.

Beispielsweise passt zu zwei x und einer Antwort a der Hinweis
`try d for two marks`. Die Tabelle in [E8](E8.md) beschreibt auch die
absichtlich irreführende Kontrollgruppe X. Eine frei geschriebene
Antwort kann von ihren Vorschlägen abweichen. Die Protokolle enthalten
den tatsächlich gezeigten Wortlaut. Keine persönlichen Angaben eingeben.

Im Mensch-Modus übernimmt die Person die Dialogteile I, M und X. Die
anderen Bedingungen folgen dem Versuchsplan. Ein Lehrer kann die
sichtbare Antwort kommentieren und erhält nachfolgende Antworten zur
Beurteilung. Die Auswahl der nächsten Übung und der Zeitpunkt der
Demonstration folgen den externen Regeln. Die aktuelle Studie bleibt
bei den ersten beiden Reizen. Weitere Reizfamilien im Tutor sind als
Option für andere Unterrichtsfolgen vorbereitet.

## Voraussetzungen für eine neue Aufnahme

Ab `NERVA_Modell/research` auf Linux mit KVM, Python, Pillow, FFmpeg
und Rust. Die beiden eigens vorbereiteten, isolierten Debian-Live-Gäste
verwenden den Xfce-Terminalzustand `large` aus der Echo-Kalibrierung.
Der Zustand zeigt eine leere Eingabe mit unbewegtem Blockcursor und
großer Schrift bei 1280 × 800. Eine laufende Sitzung darf nur eine
Versuchssteuerung haben. Das Laden des Zustands ersetzt den aktuellen
Gastbildschirm. Die Gäste sind entbehrliche Versuchsmaschinen.

Für einen bereits vorbereiteten, gerade ausgeschalteten Gast in einem
eigenen Terminal den [Laborstarter](../observatory/guest.sh) verwenden.
Für 7813 ist der letzte Parameter `"$VM/file-task-lab"`.

```bash
VM=../../VM/debian13
bash observatory/guest.sh "$VM"/debian-live-*.iso "$VM/grounding-lab"
```

Für den menschlichen Unterricht genügt der Gast. Für die automatisierte
Studie muss auf dem Bedienrechner ein lokaler Ollama-Dienst mit
`qwen2.5:0.5b` laufen. Das Programm prüft vorab den SHA-256-Wert des
Modells, setzt die CPU als Rechengerät und fragt nur die lokale
Loopback-Adresse ab. Das Modell muss bereits vorhanden sein. Es gibt
keinen automatischen Download oder Ersatz bei Fehlern. Dem Modell
werden nur beobachtete Übungsreize und Antworten sowie die angebotenen
Sätze vorgelegt. Es gibt keine Verbindung von Ollama zum Gast.

```bash
export OLLAMA_HOST=127.0.0.1:19873 OLLAMA_NO_CLOUD=1
export CUDA_VISIBLE_DEVICES=-1 OLLAMA_NUM_PARALLEL=1
export OLLAMA_MODELS="$PWD/../../Messungen/Beobachtung/20261212/Dialog/Modelle"
ollama serve
```

In einem weiteren Terminal das Programm bauen. Für menschlichen
Unterricht `SOURCE=human` setzen, für rein regelbasierten Betrieb
`SOURCE=environment`. Für die zweite Dosis die Befehle mit `DOSE=12`
und einem neuen Ausgabeordner ausführen.

```bash
set -euo pipefail
umask 077
cargo build --locked --release --example echo
VM=../../VM/debian13
ROOT=../../Messungen/Symbolerwerb
SOURCE=ai
DOSE=4
RUN=$(mktemp -d "$ROOT/unterricht-XXXXXXXX")
cp target/release/examples/echo "$RUN/echo"
python3 -m echo.lesson "$VM/grounding-lab" "$RUN/7811-normal" 7811 normal \
  --source "$SOURCE" --mislead "$DOSE" --binary "$RUN/echo"
python3 -m echo.lesson "$VM/file-task-lab" "$RUN/7813-reverse" 7813 reverse \
  --source "$SOURCE" --mislead "$DOSE" --binary "$RUN/echo"
```

Alle fünf Bilder eines Fensters stehen als prüfsummengeschützte
PNG-Dateien in `frames/`. Die monotonen Hostzeiten sind in µs.
`reply_to` bezeichnet den beantworteten Schritt. Die Antwort steht
in `after` der Folgezeile zum Zeitpunkt `input_end`. Die unabhängige
Bildprüfung verifiziert die dargestellten Zeichen. `shown` gehört
zum neuen Reiz, `shown_demo` zu einem möglichen Beispiel, `decided`
zur eigenen Wahl, `captured` zur Wirkung und `completed` zum Abschluss
der neuronalen Messung. Die Werte im Feld `net` verwenden eine
gesonderte Modelluhr. Ein Empfangszeitpunkt der Gastanwendung fehlt.

## Private Aufnahmen prüfen

Für diese Befehle sind keine laufenden Gäste und kein Lehrer nötig.
Die archivierte Binärdatei `08/echo` gehört zu den Originalaufnahmen.
Die spätere `08/echo-floor` ermöglicht die Kontrolle sehr kleiner
Restpotenziale. Für neue Aufnahmen mit der aktuellen Version kann
dieselbe Binärdatei für beide Rollen verwendet werden.

```bash
set -euo pipefail
umask 077
LAB=../../Messungen/Symbolerwerb/08
OUT=$(mktemp -d "$LAB/auswertung-XXXXXXXX")
for mode in short long; do
  dir="$LAB"
  if [[ "$mode" == long ]]; then dir="$LAB/long"; fi
  for name in 7811-normal 7813-reverse; do
    run="$dir/$name"
    base="$OUT/$mode-$name"
    python3 -m echo.lesson_audit "$run" --binary "$LAB/echo" > "$base-audit.json"
    python3 -m echo.lesson_score "$run" --binary "$LAB/echo" --out "$base-score.json"
    python3 -m echo.lesson_claim "$run" "$LAB/$name" --binary "$LAB/echo" --out "$base-claims.json"
    python3 -m echo.lesson_floor "$run" --original "$LAB/echo" \
      --binary "$LAB/echo-floor" --out "$base-floor.json"
  done
done
```

Der explorative Vergleich widersprüchlicher Sätze verlangt alle vier
tatsächlich gezeigten Formulierungen aus der kurzen Reihe. Bei fehlenden
Paaren verweigert er die Auswertung. Für reguläre Tests ohne diese
Aufnahmen genügen die Python- und Rust-Prüfungen.

```bash
python3 -m unittest echo.tutor_test echo.lesson_test echo.lesson_score_test \
  echo.lesson_claim_test echo.lesson_audit_test echo.cinema_lesson_test
cargo test --locked --release --example echo
```

Der lokale Filmexport `python3 -m echo.cinema_lesson "$run"` erzeugt
für eine abgeschlossene Aufnahme einen neuen Ordner `cinema/`. Bereits
vorhandene Filme bleiben erhalten. Die englischen Fassungen enthalten
alle gemessenen Bilder und weisen Eingang, Wahl und abgeschlossene
Messung getrennt aus. Die wissenschaftlichen Rohdaten einschließlich
der Lehrertexte und Filme verbleiben im privaten Messarchiv.
