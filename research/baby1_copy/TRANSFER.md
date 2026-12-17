# Baby-1 · Was ruft eine quittierte Aktion ohne RGB-Rückmeldung ab?

In 70 vorab ausgewählten Checkpoint-Fällen erzeugte die
Aktionsquittung in **einem späten Immediate-Fall** eine
zusätzliche frühe Effektzelle. Ihre Adresse lag außerhalb
der Effektzellmenge, die beim echten Folgebild zusätzlich
aktiv wurde. Der geplante Nachweis eines
identitätsspezifischen Effektabrufs bleibt offen.

[Vorabplan](TRANSFER_PLAN.md) · [Auswertung](transfer_results/summary.csv) ·
[Abgeleitete Probeantworten](transfer_results/observations.json.gz)

## Beobachteter Eingriff

Für jede Probe rekonstruierten wir denselben nativen
Zustand nach Ausgabe und vor Quittung der tatsächlich
gesendeten Aktion. Vier unabhängige Kopien erhielten den
nachfolgenden Eingangsframe. Zwei sahen dasselbe
einheitlich schwarze Feld mit null Rezeptorimpulsen.
Nur eine dieser beiden Kopien erhielt die tatsächliche
Aktuatorquittung. Die übrigen Kopien erhielten bei
zurückgehaltener Quittung das tatsächlich gemessene
Folgebild oder das unveränderte vorherige Bild. Keine
dieser Proben sendete ein Kommando an einen Gast.

Der Nur-Lese-Inspektor verifizierte im gespeicherten
nativen Graphen den frühesten Beitrag frisch zugeführten
RGBs bei 2.220 µs. Er las die zusätzlichen Spikezähler
und die zugehörigen letzten Spikezeiten aus.
Alle 70 Pre-Ack-Checkpoints waren frei von ausstehenden
Ereignissen mit explizitem Bezug auf Sensorik, Kopie
oder Effektzellen. Mehrfachspikes führten in den
Blank-Proben zu keinem zusätzlichen Ausschluss.
Anfangspotentiale und weitere Vorgeschichte blieben
in jeder Vierergruppe durch denselben Checkpoint
kontrolliert. Die verworfenen Kopien behalten die
native Lernschaltung ihrer jeweiligen Kampagnenarme.

## Frühaktivität und Wirkungsevidenz

| Arm | Frühe/späte Proben | Früh zusätzliche Effektantworten in frühen/späten Proben | A/B mit beiden Phasen |
| --- | ---: | ---: | ---: |
| Immediate | 6 / 6 | 0 / 1 | 0/6 |
| Delayed | 6 / 6 | 0 / 0 | 0/6 |
| Frozen | 7 / 7 | 0 / 0 | 1/6 |
| No-Copy | 6 / 6 | 0 / 0 | 0/6 |
| Random | 10 / 10 | 0 / 0 | 4/6 |

Die einzige frühe zusätzliche Zelle trat im Farbzustand
des Netzstarts 91002 nach links in Schritt 38 auf.
Zelle 1691 feuerte im quittierten Blank-Fork nach 850 µs.
Frisches RGB hätte sie frühestens nach 2.220 µs erreicht. Der Blank-Fork ohne Quittung zeigte diese
Antwort nicht. Das echte Folgebild aktivierte gegenüber
dem unveränderten vorherigen Bild zusätzlich die Zellen
1871 und 1908. Damit gibt es hier einen Nachweis einer
quittungsabhängigen Aktivierung. Die gemessene
visuelle Differenz rekrutierte andere Effektzellen.

Für die strengere Prüfung mussten beide Tasten
`a` und `b` in beiden Phasen tatsächlich
ausgeführt werden und unterscheidbare visuelle
Zielaktivität auslösen. Immediate und Delayed
hatten in keiner Sitzung diese zwei balancierten
Aktionsfolgen. Frozen und Random hatten in
einigen Sitzungen beide Tasten. Keines ihrer Paare
hatte zwei verschiedene, nichtleere visuelle
Zielmengen. Der geplante Identitätsvergleich
bleibt daher offen. Die Messung relativ zum
jeweiligen Zeitpunkt der Kopie ergab dieselbe
einzige zusätzliche Effektzelle. Die bloße
Effektspikezahl war bei der vorher
festgelegten Identitätsprüfung kein Erfolg.

Die Absicht, die vollständige Wirkung eines
erneut ausgeführten Kommandos an den gleichen
Effektzellen zu repräsentieren, geht über diese
Momentaufnahme hinaus. RGB-Änderungen können
im aktuellen Sensor- und Relaispfad fehlen
oder sich auf wenige Zellen verteilen. Das
gleiche ausbleibende Ausgangsmuster passt
dadurch sowohl zu fehlendem Erwerb als auch
zu einer eingeschränkten Messbarkeit der
sensorischen Folge. Die technischen
Motor-Kontrollen und die gemessene seltene
Effektaktivierung bleiben davon getrennte
Befunde.

## Reproduktion

Der separate Inspektor öffnet die native
Checkpoint-Datei ausschließlich lesend. Der
Probe-Host schreibt wegwerfbare Checkpoints
in ein temporäres Verzeichnis. Die veröffentlichte
Tabelle enthält abgeleitete Zell-IDs und
Prüfsummen. Echte Gastbilder und vorübergehende
Checkpoints verbleiben im privaten Archiv.

```bash
export OPENBLAS_NUM_THREADS=1
cargo build --offline --locked --release --example baby1_copy_state -j 3
ziel=$(mktemp -d)
python3 -B -m baby1_copy.transfer_probe "$kampagne" --out "$ziel/proben"
cmp "$ziel/proben/observations.json.gz" baby1_copy/transfer_results/observations.json.gz
cmp "$ziel/proben/summary.csv" baby1_copy/transfer_results/summary.csv
```

`kampagne` bezeichnet den vollständigen privaten
Kampagnenordner. Die beiden Baby-1-Live-Binaries
blieben bei Aufbau und Prüfung des Inspektors
bytegleich.
