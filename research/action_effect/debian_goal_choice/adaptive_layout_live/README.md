# Wiederanpassung bei vertauschter Tastaturbelegung

Der Versuch verbindet die [physische A/B-Umschaltung](../layout_native/README.md)
mit der [lokal lernenden Handlungsauswahl](../saturation_live/README.md).
Die zwei Netzstarts erleben je einen festen visuellen Kontext und
die Belegungsfolge normal, getauscht, wiederhergestellt.
Vor jedem Eingriff kehrt der Gast zum selben RGB-Zustand zurück.
Der jeweils wirksame physische Motorport ändert sich mit der
Belegung. Das Modell erhält pro Gelegenheit nur seinen tonischen
Eingang und nach der Ausführung die eigene quittierte
physische Taste mit dem gemessenen phasischen Signal.
Der eingefrorene Vergleich erhält dieselbe Art von Eingabe.

[Versuchsplan und Entscheidungskriterium](PLAN.md) ·
[Versuchsablauf](study.py) · [Prüfung und Replay](verify.py)

## Ergebnisse

Das vorab festgelegte Kriterium für Wiederanpassung wurde
verfehlt. Der lokale Arm verbesserte sich in der zweiten Hälfte
der getauschten Belegung gegenüber seiner ersten Hälfte.
Er blieb mit 7 von 16 sichtbaren Wirkungen unter den
vorgegebenen 12 und unter den 8 erwarteten Wirkungen einer
uniformen Wahl zwischen den beiden Tasten.

| Belegung | Lokal, alle | Eingefroren, alle | Lokal, letzte Hälfte | Eingefroren, letzte Hälfte |
| --- | ---: | ---: | ---: | ---: |
| Normal | 24/32 | 15/32 | 16/16 | 7/16 |
| Getauscht | 7/32 | 13/32 | 7/16 | 6/16 |
| Wiederhergestellt | 28/32 | 16/32 | 16/16 | 8/16 |

Beim Wechsel wählten beide lokalen Hosts zuerst die zuvor
wirksame physische Taste. Sie blieb unter der getauschten
Belegung wirkungslos. Netzstart 94531 fand im Verlauf die
andere Taste und erzielte nach der Umkehr sieben sichtbare
Wirkungen. Netzstart 94532 wählte 15-mal die ehemals wirksame
Taste und wartete einmal. Für diesen Netzstart gab es im
gesamten getauschten Abschnitt keine Effektpakete. In zwölf
Gelegenheiten meldete der native Host Aktivität an beiden
Bremsausgängen. Nach der Rückstellung wirkte die beim
zweiten Netzstart beibehaltene Taste sofort wieder. Der
Versuch zeigt Unterschiede im Entdecken der neuen Wirkung.
Die Einzelmessungen stammen aus zwei Netzverläufen mit je
einem festen visuellen Kontext.

Alle 192 physischen Entscheidungen wurden anhand der
Referenzbilder, Gastquittungen und wiederhergestellten
Startbilder geprüft. Der Offline-Replay reproduzierte
alle nativen Vorschläge und Rückmeldungen. Der Abgleich
mit den privaten Bildern lieferte dieselben
Differenzpulse und Pixelzählungen.
[Beobachtungen](results/observations.json.gz) ·
[Auswertung pro Gast und Phase](results/summary.json)

## Reproduktion

Aus `NERVA_Modell/research` mit der bestehenden
`nerva-contextual-motor`-Binary aus `adaptive_motor`.
Jeder Lauf startet zwei neue Offline-Gäste nacheinander.
Die private Ausgabe muss in einem neuen Verzeichnis außerhalb
des Repositorys liegen. Das Replay wiederholt die
nativen Entscheidungen und Rückmeldungen ohne Gaststart.
Mit privaten RGB-Dateien berechnet es auch die phasischen
Pulse aus den zuvor aufgezeichneten Bildern erneut.

```sh
CARGO_TARGET_DIR="$PWD/target" cargo build --offline --locked --release \
  --manifest-path action_effect/debian_goal_choice/adaptive_motor/Cargo.toml
python3 -B -m action_effect.debian_goal_choice.adaptive_layout_live.study \
  --binary "$PWD/target/release/nerva-contextual-motor" --private "$PRIVATE_LAB"
python3 -B -m action_effect.debian_goal_choice.adaptive_layout_live.verify \
  "$PRIVATE_LAB/observations.json.gz" --binary "$PWD/target/release/nerva-contextual-motor" \
  --private "$PRIVATE_LAB"
```
