# Motorwahl durch zeitgleiche Erregung und Gegenhemmung

Im synthetischen Test erhielten beide Motorports native Vorhersagen. Drei
Prognosespikes gegen einen führten zur früheren Motorantwort des stärker
gestützten Ports. Vertauschte Zuordnungen kehrten die Wahl um. Zwei gegen
einen und Gleichstand führten zu zwei späten Antworten und Warten. Die OR-
Schaltung mit gleichem Zell- und Kontaktbudget reagierte auf drei gegen
einen zweimal früh und wartete. Die Schwelle und das 50-µs-Kriterium wurden
vor der physischen Wiedergabe festgelegt. [Versuchsplan](BALANCED_MOTOR_PLAN.md)

In den vier bereits verwendeten Endpunktfällen wählte die balancierte
Schaltung unter der gelernten Zuordnung jeweils den wirksamen Port
(4/4). Vertauschter Erwerb kehrte alle vier Entscheidungen um (4/4), bei
unveränderter Tastenbelegung und identischem Bildpräfix. Die anatomisch
gleich große OR-Kontrolle wartete bei beiden Zuordnungen (je 0/4 passende
Portwahlen). Beide Schaltungen hatten dieselben frühen Prognosespikes.
Die folgende Ladung misst die netto am wirksamen Port eingetroffene
Erregung bei normaler gelernter Zuordnung.
[Archiv der nativen Antworten](balanced_results.json.gz)

| Quellaufnahme | Wirksamer Port | Prognosespikes der Ports 0 / 1 | Nettoeingang am wirksamen Port |
|---|---:|---:|---:|
| Nah links, rechter Anschlag | 1 | 29 / 45 | 1,95233 |
| Nah links, linker Anschlag | 0 | 32 / 25 | 0,86540 |
| Nah rechts, rechter Anschlag | 1 | 29 / 39 | 1,21994 |
| Nah rechts, linker Anschlag | 0 | 37 / 35 | 0,25334 |

Der Vorsprung entstand in der nativen Motorbahn. Der ausgewählte Port
reagierte bei 22 ms und der andere bei 38 ms. Beide Kontrollports
reagierten bei 38 ms und der Host gab Warten aus, wenn der Erwerb
eingefroren war, der eigentliche Wirkungsreiz im Erwerb unterbrochen war
oder die Prognosekontakte zur Bereitschaft im Test abgetrennt waren.
Der letzte Schnitt ließ die Vorbereitung und frühen Prognosespikes
unverändert und entfernte alle gemessenen Erregungs- und Hemmungsankünfte
an der Bereitschaft. Die erste quittierte Aufnahme zeigte Bewegung bei
normaler Zuordnung und Stillstand bei vertauschter Zuordnung.

Alle acht Arme verwendeten 171.380 Zellen, 765.100 Kontakte und 40 Felder.
Das sind 2.560 zusätzliche Zellen und 10.240 zusätzliche Kontakte relativ
zum ursprünglichen OR-Aufbau. Die budgetgleiche OR-Kontrolle reserviert
diese Kontakte und lässt ihre hemmende Übertragung abgeschaltet. Der
Vergleich ändert auch die feste erregende Kontaktstärke und Schwelle.
Die geladenen Prognosegewichte lernten weiter aus quittierten Bewegungen.
Im Entscheidungstest liefen Vorbereitung und Vergleich in einer gefrorenen
Zustandskopie. Der Host wählte ausschließlich aus den gemessenen nativen
Motorzeiten. Ein ungewichteter Vorsprung von zwei Ereignissen kann bei
abweichender räumlicher Dämpfung unterschiedlich viel Ladung liefern.

Die vier Fälle stammen aus zwei Quellaufnahmen und wurden bereits im
vorigen Versuch verwendet. Der Befund gilt für die Wiedergabe dieser
Endpunkte und den gezielten kausalen Schnitt. Übertragung auf neue
Erscheinungen, Lernen des Motorvergleichs und freie Exploration bleiben
offen. Die Werte der vertauschten Zuordnung messen die absichtliche
Umkehr der Vorhersage, während die physische Tastenfunktion gleich bleibt.

## Reproduktion

Der Prüfcode übernimmt die öffentlich versionierte Reizaufteilung und
NDJSON-Auswertung. Das zweite Archiv wird nur für die unveränderte Prüfung
der Quellenaufteilung gelesen. Die Testantworten hier stammen alle aus
`step_transfer`. Der Rust-Testlauf umfasste sieben Unit-Tests und einen
Kaltstart-Test. Acht bisherige NDJSON-Aufträge lieferten bytegleiche
Antworten zum früheren Host, einschließlich Anfragen ohne explizites
`motor_readout`.
[Auswertung und Aufnahmequellen](https://github.com/SirGator/NERVA_Modell/tree/686fa86aac6100b92967395063433dad6501fd85/research/action_effect/active_blender/debian_viewport/parallax)

Zum nativen Quellcommit `8582d8c3ae355a72ab4c91f880549e60bf80bf48`
gehört der Kernstand `6080dca17177925178b4e64656757a212420207e`. Das
geprüfte Release-Binary hat SHA-256
`ae81efe346cf7a22485bb1517fa4fa1659dec7d879ea952a6057b25704b39a08`.
Die komprimierten Ergebnisse haben SHA-256
`1fa7dc069cdc454472d527b89ad7e1a4e3eee55917115e309de0e83c02fe7e7b`.

Im Verzeichnis `parallax_forecast` mit dem genannten Datenstand unter
`DATA_REPO` und dem gepinnten Release-Binary unter `host`:

```bash
data="$DATA_REPO/research/action_effect/active_blender/debian_viewport/parallax"
PYTHONPATH="$DATA_REPO/research" python3 -B balanced_replay.py \
  --source "$data/step_transfer/results/observations.json.gz" \
  --confirmation "$data/step_confirmation/results/observations.json.gz" \
  --binary "$host" --output "$neue_ausgabe" \
  --verify-against balanced_results.json.gz
```
