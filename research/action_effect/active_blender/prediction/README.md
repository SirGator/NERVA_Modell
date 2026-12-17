# Native Vorhersage signierter Wirkungen einer Blender-Kamera

Der chronologisch lernende Graph reproduzierte bei bekannten Posen **12/12** signierte Ausgabemengen für Translation und **12/12** für Drehung am festen Kamerazentrum. Beide Bedingungen bestanden mit **3/3** vollständigen Netzstarts. Vor Erwerb, mit eingefrorenen Gewichten und bei zeitversetztem Erwerb lagen die exakten Treffer jeweils bei **0/24**. Keine der isolierten Proben mit unterbrochener Aktionskopie, nur Tonus oder nur Motor enthielt einen Ausgabespike. Der mittlere, vom Erwerb ausgeschlossene Kamerastand erfüllte das Transferkriterium in **0/3** Starts je Bedingung.

| Chronologischer Erwerb | Bekannte Posen | Unbekannte Zwischenpose | Tiefentauschszene |
| --- | ---: | ---: | ---: |
| Translation | 12/12 exakt | 0/6 exakt, mittlerer Jaccard 0,363 | 0/18 exakt, mittlerer Jaccard 0,611 |
| Drehung am festen Zentrum | 12/12 exakt | 0/6 exakt, mittlerer Jaccard 0,294 | 12/18 exakt, mittlerer Jaccard 0,765 |

Die zwölf exakten Abrufe nach dem Tiefentausch bei Drehung entstanden an den beiden trainierten Ausgangsposen. In diesen Vergleichen waren Tonus und die tatsächlichen signierten Ausgabeträger zwischen den Szenen gleich. Am neuen Mittelpunkt lag der beste einzelne Jaccard-Wert bei 0,632. Bei Translation nach links und bei beiden Drehungen gab der Graph in jedem der drei Starts genau 15 der 51 erwarteten Adressen aus. Die Auswertung weist die Überlappung mit beiden Richtungsreferenzen aus. [Vorabplan](PLAN.md) · [Native Rohdaten](results/observations.json.gz) · [Auswertung](results/summary.json)

## Gleiche Ausgangsdaten, verschiedene Folgen

Die mittlere Ansicht der beiden Translationsszenen hatte dieselben RGB-Bytes und dieselbe vollständige signierte Tonusfolge. Die späteren Trägersätze unterschieden sich bei beiden Richtungen. Bei den 18 gepaarten Vergleichen über alle Kontrollarme und Netzstarts erzeugte der gleiche geklonte Vorzustand mit derselben Aktionskopie jeweils die gleiche native Antwort. Eine isolierte Momentaufnahme enthält für diese beiden Übergänge keine unterscheidbare Information über die spätere Folge. Bei reiner Drehung stimmten stattdessen alle sechs szenenübergreifend verglichenen Wirkungsträgermengen überein. Zwei Fälle unterschieden sich im vollständigen Zeitraster der Rezeptorimpulse. Der exakte Rang der binären Trägermatrizen betrug für Translation 5 beim Tonus und 10 bei den Wirkungen. Bei Drehung waren es 3 und 6. Die Rangwerte betreffen die endlich erfassten Eingänge der gewählten Transduktion. [Physischer Eingangsdatensatz](https://github.com/SirGator/NERVA_Modell/blob/3a618a1e2070c746aa72c6c97366ea3007194288/research/action_effect/active_blender/results/receptor_transitions.json) · [Rang- und Kollisionsprüfung](diagnose.py)

## Native Probe

Die Schaltung mit 3.076 Zellen und 594.434 Kontakten verwendet unverändert die lokale Regel aus dem früheren signierten Vorhersageversuch. Der hinzugefügte Host erweitert die Anzahl lesender Probe-Forks. Alle 216 sensorischen Referenzen bewahrten ihre vollständige vorzeichenbehaftete Trägermenge. Die Vorhersageausgaben entstanden bei 23.100 µs, vor der frühesten möglichen sensorischen Ankunft aus der tatsächlich gemessenen Folge bei 25.250 µs. Die prüfende Auslese gleicht Adressmengen ab. Die zeitliche Rekonstruktion des Rasters oder metrische Tiefenschätzung waren keine Zielgrößen.

## Reproduktion

Aus `research` dieses Forschungsbranches den Pfad zur veröffentlichten Blender-Impulstabelle im Hauptcheckout angeben. Der Host prüft die Prüfsumme gegenüber der ursprünglichen Messung.

```bash
CARGO_TARGET_DIR="$PWD/target" cargo build --offline --locked --release --manifest-path action_effect/active_blender/prediction/Cargo.toml
python3 -B -m unittest action_effect.active_blender.prediction.test_study
capture=/pfad/zum/hauptcheckout/research/action_effect/active_blender/results/receptor_transitions.json
python3 -B -m action_effect.active_blender.prediction.study verify --capture "$capture"
python3 -B -m action_effect.active_blender.prediction.study replay --capture "$capture"
python3 -B -m action_effect.active_blender.prediction.diagnose --capture "$capture" --archive action_effect/active_blender/prediction/results/observations.json.gz
```
