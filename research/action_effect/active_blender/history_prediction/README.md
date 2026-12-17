# Native Nutzung der vorausgegangenen Kamerabewegung

Bei identischem aktuellem Blender-Bild und identischer aktueller Motorkopie gab der chronologisch trainierte Graph **12/12** vollständige signierte Vorhersagen in **3/3** Netzstarts aus. Beide Szenen und beide Motorrichtungen waren im selben Gewebe erworben. Der Austausch allein der authentischen vorherigen Translationsimpulse vertauschte die Vorhersagen in allen zwölf Vergleichen. Vor Erwerb, mit eingefrorenen Gewichten und bei zeitversetztem Erwerb lagen die exakten Treffer jeweils bei **0/12**. [Vorabplan](PLAN.md) · [Native Raster](results/observations.json.gz) · [Primärauswertung](results/summary.json)

| Fortsetzungsrichtung | Exklusive frühere Träger je Szene | Exklusive spätere Träger je Szene | Exakte Ausgaben |
| --- | ---: | ---: | ---: |
| Links | 4 | 2 | 6/6 |
| Rechts | 2 | 4 | 6/6 |

Alle **180** isolierten Kontrollen blieben ohne Ausgabe oder Vorhersagespike. Die Proben trennten Unterbrechung der früheren Spur, fehlende frühere Wirkung, fehlende frühere Kopie, fehlenden aktuellen Tonus und Unterbrechung der aktuellen Motorkopie. Der Schnitt der Spur lässt die echten früheren Rezeptorspikes bestehen und unterbricht ausschließlich deren Zugang zu den lokalen Speicherzellen. Das Gewebe erhält ausschließlich Motorimpulse und RGB-Rezeptorimpulse.

## Zeitliche Kausalität

| Beobachtung | Zeit |
| --- | ---: |
| Frühere native Kopie | 2.400 µs |
| Abgetastete frühere signierte Wirkung | 8.500 µs |
| Aktuelle native Kopie | 22.400 µs |
| Koinzidenz aus Spur, Tonus und aktueller Kopie | 22.600 µs |
| Native Vorhersagespikes | 22.850 µs |
| Vorhersage an den nachgelagerten Zellen | 23.100 µs |
| Frühester physischer Rezeptorspike der späteren Referenz | 25.250 µs |

Jeder Arm hat **3.849 Zellen und 597.508 Kontakte**. Die 108 sensorischen Referenzen bewahrten ihre vollständigen tatsächlichen signierten Adressträger. Die gespeicherten Muster unterscheiden sich je Richtung in zwei beziehungsweise vier exklusiven früheren Adressen pro Szene am 8×8-Gitter. Die Kontrollproben verwenden denselben geklonten Gewebezustand und verändern jeweils nur sensorische Ankunft oder Kopie.

Die frühere reine Drehung um das feste Kamerazentrum löste in beiden Szenen denselben signierten Adressträger der Speicherzellen aus. Unterschiede in den Eingangszeiten ändern dieses Ergebnis der abgetasteten Mengen nicht. Die Drehvorgeschichte aktivierte in beiden Szenen dieselbe gelernte Ausgabe. Der allein mit Translation trainierte Graph traf dabei keine vollständige spätere Drehungsreferenz. Die erlernte Nutzung der Vorgeschichte betrifft die beiden beobachteten Translationsfolgen am gemeinsamen Mittelpunkt. Unbekannte Ausgangsbilder und quantitative Szenengeometrie bleiben eigene Prüfungen. [Physischer Blender-Datensatz](https://github.com/SirGator/NERVA_Modell/blob/3a618a1e2070c746aa72c6c97366ea3007194288/research/action_effect/active_blender/results/receptor_transitions.json) · [Vorhersage ohne Vorgeschichte](../prediction/README.md)

## Reproduktion

Aus `research` dieses Forschungsbranches den Pfad zum publizierten Blender-Datensatz im Hauptcheckout angeben. Alle neun nativen Läufe wurden vollständig und exakt wiederholt.

```bash
CARGO_TARGET_DIR="$PWD/target" cargo build --offline --locked --release --manifest-path action_effect/active_blender/history_prediction/Cargo.toml
capture=/pfad/zum/hauptcheckout/research/action_effect/active_blender/results/receptor_transitions.json
python3 -B -m action_effect.active_blender.history_prediction.study verify --capture "$capture"
python3 -B -m action_effect.active_blender.history_prediction.study replay --capture "$capture"
```
