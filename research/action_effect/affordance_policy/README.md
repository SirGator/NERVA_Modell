# Vier Motorpopulationen im gemessenen Debian-Leseraum

Das [vorab festgelegte Erkundungskriterium](PLAN.md) wurde verfehlt. Der lernende Host verwendete die vier Tasten Hoch, Runter, Eingabe und Escape mit jeweils acht nativen Motorzellen. Die Zahl der physisch gemessenen wirksamen Übergänge und der erreichten Ansichten lag unter beiden Hauptkontrollen. **0/12** Netzstarts übertrafen die eingefrorene Variante und Zufall zugleich bei der Zustandsvielfalt. Gegenüber eingefroren lag die mediane Differenz bei −2 Ansichten, gegenüber Zufall bei −2,5.

| Bedingung über 12 Netzstarts | Wirksame Entscheidungen | Insgesamt erreichte Ansichten, je Netzstart getrennt | Insgesamt erreichte Dokumente, je Netzstart getrennt | Warteentscheidungen |
| --- | ---: | ---: | ---: | ---: |
| Lokale Plastizität | 398/768 | 89 | 19 | 58 |
| Eingefroren | 421/768 | 113 | 23 | 47 |
| Kopie unterbrochen | 421/768 | 113 | 23 | 47 |
| Uniforme Auswahl aus vier Tasten | 464/768 | 123 | 25 | 0 |

Die Eingabe bestand aus den tonischen und phasischen Pulsen tatsächlich gemessener Debian-Übergänge. Vier native Quoren bestimmten die jeweilige Tastenausgabe. Die physisch gemessene Umweltmatrix hatte 21 Ansichten. Ihr äußerer Wiedergabeprozess wählte mit der ausgegebenen Taste das passende reale Folgebild und lieferte dessen Pulse. Der Host erhielt neben den Pulsen ausschließlich seine quittierte Motorwahl. Die Bildfolge wurde während der 64 Gelegenheiten je Lauf fortgeführt. Zustandslabels und Dokumentzählungen gingen nur in die Auswertung ein.

## Beobachteter Engpass

Die nachträgliche Ereignisprüfung reproduzierte alle Vorschlags- und Rückmeldehashes des lernenden und eingefrorenen Arms. Im Lernarm erzeugten alle **398** sichtbaren Wirkungen eine native Effektbeobachtung. Alle **370** Gelegenheiten ohne sichtbare Änderung blieben dort ohne Effektbeobachtung. **755/1.779** in der jeweiligen Ansicht wirksame Motorwege wurden trotz ihrer physisch wirksamen Tastenzuordnung durch ein motorisches Hemmzellensignal erreicht. In **194/768** Gelegenheiten betraf das sämtliche in der Ansicht wirksamen Tasten. Die vorhandene Kontaktregel übertrug also einen Teil der erworbenen Hemmung auf andere zulässige Wege. Eine kausale Unterbrechung der Hemmung bei identischem lebendem Zustand bleibt eine eigene Prüfung. [Ereignisdiagnose](results/diagnosis.json)

Eine getrennte Abfrage fand **21** verschiedene binäre native Merkmalsmengen. Je zwei Ansichten überlappten zu bis zu **91,4 %**. Trotzdem enthielt die vorhandene Darstellung für alle **35/35** wirkungslosen Tastenkombinationen mindestens ein Merkmal, das bei den entsprechenden wirksamen Kombinationen fehlte. Das ist eine externe Auswertung auf der bekannten vollständigen Matrix. Sie zeigt die prinzipielle Trennbarkeit für eine disjunktive Merkmalsauslese in diesen Ansichten. Die Auswertung weist keine trainierten Gewichte zu und misst keinen Lerngewinn. [Beobachtung der Kontextmerkmale](results/context_audit.json)

## Reproduktion

Alle **48** Zustandsverläufe wurden vollständig und exakt wiederholt. Ein zweiter Host mit korrigierter Eingabeanalyse für zwei indexierte Motorgruppen reproduzierte dieselben Vier-Gruppen-Verläufe. Die vier physischen Tasten, Rückmeldungen und Zeiten blieben in beiden Versionen gleich. [Antwort- und Reizhashes](results/observations.json.gz) · [Paarweise Auswertung](results/summary.json) · [Kompatibilitätsprüfung](results/compatibility.json)

Aus `NERVA_Modell/research` mit einer separat gebauten Binary des Branches `research/adaptive-generic-motor` ausführen.

```bash
python3 -B -m action_effect.affordance_policy.study verify
python3 -B -m action_effect.affordance_policy.compatibility "$INDEXED_MOTOR_BINARY"
python3 -B -m action_effect.affordance_policy.diagnose "$INDEXED_MOTOR_BINARY"
python3 -B -m action_effect.affordance_policy.context_audit "$INDEXED_MOTOR_BINARY"
```
