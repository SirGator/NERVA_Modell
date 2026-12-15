# NDM-0 auf dem Debian-Desktop

[Messplan](PLAN.md) · [Ergebnisse](REPORT.md) · [Rohzählungen](results/summary.json)

Die Kopplung verwendet das gemeinsame Rust-Modell [ndm0](../examples/ndm0.rs).
Jedes abgetastete RGB-Bild erreicht dessen reguläre Rezeptorprojektion.
Das Programm im Gast zeichnet einen hellen beweglichen Punkt, eine per
Klick ein- und ausblendbare Markierung und zwei Textzeilen. Die obere
Zeile zeigt eine lokale Eingabe. In der unteren erscheinen höchstens
die letzten 48 Buchstaben aus Tastendrücken im Gast. Diese Oberfläche
kennt weder Gewichte noch Zielzustände. Sie gibt keine Punkte, Befehle
oder Handlungsfolgen vor.

## Archiv prüfen

Arbeitsverzeichnis ist `NERVA_Modell/research`. Python mit NumPy und
Pillow, DejaVu Sans, vorhandener Cargo-Cache und Rust reichen für die Prüfung. Sie
startet keine VM.

```bash
PYTHON=python3 bash ndm_desktop/verify.sh
```

Der Test prüft manuelle Übernahme gegen eine simulierte laufende
Modellantwort, die erlaubten Richtungsschritte sowie die Sperre bei
verlorenem Bildrand. Danach läuft der echte Rust-Prozess mit den
gespeicherten Bildern, ohne Betätigung eines Gasts. Die Zeitwerte in
`journal.jsonl.gz` sind relative Mikrosekunden der Hostuhr.
`captured_us` liegt nach dem Einlesen des RGB-Bildes, `us` beim
Protokollieren des Ereignisses. Jede Zeile mit `rgb` nennt den SHA-256
des vollständigen RGB8-Puffers in Zeilenreihenfolge. `frames.xor.gz`
enthält jedes verschiedene Bild in Reihenfolge seines ersten Auftretens.
Je 3 072 000 Bytes kodieren das bitweise XOR mit dem zuletzt **archivierten**
Bild, anfangs mit Schwarz. Der Algorithmus ist verlustfrei. Vor jedem
Aufruf erhält das Modell das rekonstruierte vollständige Bild. Der zweite
Satz Antworten und die Kontrollarme stehen in `replay.json.gz`.

## Einen eigenen Gast starten

Benötigt werden das vorhandene lokale Labor unter `../../VM/debian13`
mit der auf SHA-256 geprüften Debian-Live-13.8-Xfce-ISO und den
QEMU-Werkzeugen, KVM, cpio, bsdtar und vier GiB Gast-RAM.
[boot.sh](boot.sh) entnimmt der ISO Kernel und initrd. Ein kleines
zusätzliches Archiv installiert [guest.py](guest.py) ausschließlich im
flüchtigen Live-System. QEMU erhält nur die schreibgeschützte ISO.
Bestehende QCOW-Dateien, gespeicherte Sitzungen, virtuelle Netzwerkkarten,
Hostfreigaben und Weiterleitungen zu Diensten bleiben außen vor.
QMP und der Textkanal verwenden lokale Unix-Sockets im privaten,
neu erstellten Verzeichnis. Der Adapter akzeptiert keine Adresse eines
anderen Gasts. Das Beenden der Sitzung verwirft den Gast. Lokale
Messdaten und Modellzustände bleiben im angegebenen neuen Ordner.

```bash
umask 077
export PYTHONDONTWRITEBYTECODE=1
cargo build --offline --locked --release --example ndm0
python3 -m ndm_desktop.live /tmp/ndm-manuell-01 --steps 200
```

## Forschungsansicht

Das Terminal startet auf Pause. In einem zweiten lokalen Terminal zeigt
`python3 -m ndm_desktop.view /tmp/ndm-manuell-01` den Stand des
Bedienjournals. Die Ansicht benötigt zusätzlich DejaVu Sans und für ein
lokales Fenster ffplay. Es liest ausschließlich von einer Pipe. Das
Schließen des Fensters beeinflusst weder die Modelluhr noch den Gast.
`journal.jsonl` ist während der Sitzung lesbar. Die Anzeige liest nur
vollständige Einträge und das zugehörige Bild per Prüfsumme. Sie hat
keinen Zugriff auf die Eingabegeräte des Gasts.

![Rein lesende Forschungsansicht in Schritt 100](../ndm-preview.png)

Die Anzeige trennt den Modellvorschlag vom an QEMU ausgegebenen
Befehl. Die drei Diagramme zeigen jeweils bis zu 100 Schritte mit
eigener Skalierung. Bei Übernahme bleiben die Messwerte des letzten
Modellschritts erhalten. Die Quelle der jüngsten physischen Ausgabe
wechselt zum Bediener. Das Bild einer Modellzeile ist die Aufnahme
**vor** der angezeigten Handlung. Nach dem letzten Schritt zeigt die
Ansicht die zusätzliche Schlussaufnahme. Bei parallel laufenden
Prozessen kann die Anzeige einzelne Zwischenstände überspringen.

Ein archivierter Schritt lässt sich ohne VM und ohne grafische
Sitzung als PNG speichern. Der Zielpfad muss neu sein.

```bash
python3 -m ndm_desktop.view ndm_desktop/results --step 100 --snapshot /tmp/ndm100.png
```

## Manuelle Übernahme

| Terminaleingabe | Wirkung |
| --- | --- |
| `run` | Modell übernimmt, eine Antwort je neuem Bild |
| `pause` | Neue Anfragen aussetzen und noch ausstehende Bewegung verwerfen |
| `take` | Manuelle Übernahme bei ausgesetztem Modell |
| `left`, `right`, `up`, `down`, `click`, `a`, `b`, `wait` | Bei Übernahme jeweils eine Einzelaktion pro Zeile |
| `text ab` | Bei Pause oder Übernahme lokal eine Zeile in der oberen Anzeige darstellen |
| `quit` | Geordnet beenden, nach mindestens einem Schritt Modellzustand speichern |

Das Terminal liest an Schrittgrenzen und unmittelbar nach jeder
Modellantwort. Eine angefangene Berechnung kann bis zur Rückkehr des
Modells dauern. Bei Unterdrückung einer Antwort bleibt deren Vorschlag
im Journal, `applied` ist leer. Die interne motorische Kopie kennt
weiter den Vorschlag. Manuelle Schritte, Nachrichten und Zustandswechsel
haben eigene Zeilen. Sie gelangen nur über das nächste tatsächliche Bild
zum Modell. Die Übernahme ist eine Bedienfunktion. Sie eignet sich nicht
als kausale Kontrollbedingung. Bei Pause bleibt die Betriebssystemuhr im
Gast aktiv. Das Modell erhält keine neuen Bilder.

Die relative Richtung verschiebt den Sollpunkt um höchstens 32 Pixel.
Die Umsetzung erfolgt über die absolute QEMU-Tabletposition, mit
80 Pixeln Seitenrand und 120 Pixeln vertikalem Rand. Klick ist ein
einzelner linker Druck mit Loslassen. Nur `a` und `b` sind als Tasten
erlaubt. Vor physischer Einwirkung müssen Format und optischer Rahmen
des aktiven GTK-Vollbilds erneut stimmen. Diese Kontrolle erkennt z. B.
Fokusverlust, garantiert aber keine vollständige Erkennung von
Überlagerungen. Der eigentliche Schutz ist der wegwerfbare isolierte Gast.

Der lokale Textkanal verwendet einen Virtio-Port. In Richtung Gast
sind 1 bis 48 druckbare ASCII-Zeichen möglich. In Gegenrichtung liefert
er nur einzelne `a` und `b` aus dem GTK-Tastenereignis. Diese Meldungen
erscheinen im Terminal und im Journal und dienen ausschließlich der
Beobachtung. Es gibt keine automatische Antwort. Ausschließlich
Testtexte verwenden, da die vollständigen Bilder gespeichert werden.
Bedienersitzungen sind vom wissenschaftlichen Export ausgeschlossen.

## Physische Wiederholung

```bash
umask 077
D=/tmp/ndm-debian-01
python3 -m ndm_desktop.live "$D" --batch --steps 200 --seed 85010 --sensor 8510 --restart 100 --passive 200
python3 -m ndm_desktop.archive "$D" "$D/compact"
python3 -m ndm_desktop.replay "$D/compact" --record
python3 -m ndm_desktop.replay "$D/compact"
```

`--batch` deaktiviert die Terminalsteuerung. Der Lauf ist auf die
angegebene Schrittzahl begrenzt und mit Strg+C abbrechbar. Die
Modellzustände enthalten den vorherigen Reiz, die interne Uhr und
die ausstehende motorische Kopie. Die VM selbst wird bei diesem
Neustart fortgeführt. Physisch neue Aufnahmen können durch das Timing
des Desktops abweichen. Die exakte Regression bezieht sich auf den
jeweils archivierten Bildstrom.

## Grenzen des Betriebs

Ein Browser wurde in dieser Studie weder geöffnet noch gesteuert.
Webzugang und Kommunikation mit öffentlichen Diensten, echte
Benutzersitzungen, freies Schreiben und dauerhafter Betrieb eines
Desktop-Agenten bleiben außerhalb des geprüften Umfangs. Der Gast
besteht nur für die Sitzung. Der lokale Bildschirm ist eine einfache
grafische Testfläche in einem echten Debian-Xfce-Desktop. Die einzige
Gegenstelle für Text befindet sich am Terminal desselben Rechners.
Die Darstellung öffnet weder eine Browserseite noch einen Netzwerkport.

Im nativen Modell bedeutet `pending` die Absicht aus `result.action`.
Das getrennte [Übergabeprotokoll](results/handover.json) bezeichnet
sie als `intended`. Nur `applied` erfasst die Ausgabe des Adapters.
Eine unterdrückte Handlung ist dort `null`. Der Versuchsablauf mit
konstanter Bedienhoheit und die zusätzliche [Übergabeprüfung](REPORT.md)
werden getrennt ausgewertet.
