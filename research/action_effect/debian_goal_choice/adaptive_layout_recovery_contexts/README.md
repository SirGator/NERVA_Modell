# Wiederanpassung bei getrennten Bild- und Belegungswechseln

Der [Gegentastenregler](../adaptive_layout_recovery_live/README.md)
wird in zwei neuen Offline-Gästen über sechs Abschnitte
mit jeweils zwölf Gelegenheiten geprüft. Je Gast
verwenden beide Vergleichsarme dieselbe Initialisierung
und lokale Plastizität. Nur ein Arm nutzt den Regler.
Die Reihenfolge der beiden sichtbaren Ausgangslagen
ist über die zwei Netzstarts gespiegelt.

Die ersten drei Abschnitte wechseln von X nach Y
und zurück zu X bei normaler Tastenbelegung.
Dann wird bei festem Kontext X die Belegung getauscht,
bei weiterhin getauschter Belegung auf Y gewechselt
und schließlich bei gleichbleibendem Kontext Y die
ursprüngliche Belegung wiederhergestellt.
Die Umschaltung und die vorbereitenden Tasten laufen
außerhalb der Modellgelegenheiten. Die Motorhosts
erhalten pro Gelegenheit einen tonischen Sensoreingang
und die Rückmeldung zu ihrer eigenen ausgeführten Taste.

[Versuchsplan und Entscheidungskriterium](PLAN.md) ·
[Aufnahme](study.py) · [Prüfung](verify.py)

## Ergebnisse

Das vorab festgelegte Kriterium für einen Vorteil bei
den Belegungswechseln wurde verfehlt. In der zweiten
Hälfte waren bei getauschter Belegung beide Arme
bei 8/12 und nach Rückstellung beide bei 9/12.
Im gesamten Versuch gab es einen erzwungenen
Gegentastentest. Er fiel auf die Rückkehr zum
ersten sichtbaren Kontext bei unveränderter
Tastaturbelegung.

| Abschnitt | Wirksame native Vorschläge in der zweiten Hälfte, Kontrolle | Regler | Eingriffe des Reglers |
| --- | ---: | ---: | ---: |
| 1 · Kontext X, normale Belegung | 9/12 | 9/12 | 0 |
| 2 · Wechsel zu Y | 11/12 | 11/12 | 0 |
| 3 · Rückkehr zu X | 6/12 | 12/12 | 1 |
| 4 · Tausch der Belegung bei X | 8/12 | 8/12 | 0 |
| 5 · Wechsel zu Y bei getauschter Belegung | 6/12 | 12/12 | 0 |
| 6 · Rückstellung der Belegung bei Y | 9/12 | 9/12 | 0 |

Der Eingriff in Abschnitt 3 erfolgte bei Gelegenheit 5
in Gast 94551. In derselben Sitzung traten auch
die Unterschiede in Abschnitt 5 auf. Ab dem
einmaligen Eingriff entwickeln sich die Lernverläufe
der zwei Hosts getrennt weiter. In Gast 94552
blieben die Reglerentscheidungen mit der Kontrolle
identisch. Bei den Belegungswechseln überschritten
die regulären Vorschläge die Auslöseschwelle des
Reglers in keinem der beiden Gäste.

Im ersten Anlauf änderte ein erneuter Klick auf die
Hintergrundkachel das vorbereitete Bild. Der Lauf
stoppte an der Bildprüfung. Der gewertete Lauf
startete in neuen Gästen. Bei reinem Textwechsel
wurde der alte Text durch 48 quittierte Zeichen
überschrieben und die Hintergrundkachel blieb
in ihrer bisherigen Stellung. Die Phasenfolge
und das Kriterium waren für beide Anläufe gleich.

[288 physische Entscheidungen](results/observations.json.gz) ·
[Auswertung je Gast und Phase](results/summary.json)

## Reproduktion

Aus `NERVA_Modell/research` mit der vorhandenen
`nerva-contextual-motor`-Binary aus `adaptive_motor`.
Die private Ausgabe muss in einem neuen Verzeichnis
außerhalb des Repositorys liegen. Das Replay kann
zusätzlich die archivierten privaten Bildpaare prüfen.

```sh
python3 -B -m action_effect.debian_goal_choice.adaptive_layout_recovery_contexts.study \
  --binary "$PWD/target/release/nerva-contextual-motor" --private "$PRIVATE_LAB"
python3 -B -m action_effect.debian_goal_choice.adaptive_layout_recovery_contexts.verify \
  "$PRIVATE_LAB/observations.json.gz" --binary "$PWD/target/release/nerva-contextual-motor" \
  --private "$PRIVATE_LAB"
python3 -B -m unittest action_effect.debian_goal_choice.adaptive_layout_recovery_contexts.test_study
```
