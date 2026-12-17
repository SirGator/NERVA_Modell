# LR-0090-I · Vier native Motorgruppen bedienen den Debian-Leseraum

**In keinem der vier neuen Netzstarts erreichte die lokale Regel mehr
Ansichten als beide Hauptkontrollen.** Das vorab festgelegte
[Erkundungskriterium](PLAN.md) wurde verfehlt. Gegenüber dem
eingefrorenen Vergleich bewirkte der Lernarm zwar 13 zusätzliche
sichtbare Änderungen. Er besuchte jedoch 13 Ansichten weniger zum
ersten Mal.

| Arm | Sichtbare Änderungen von 256 | Bestätigt ohne Wirkung | Warten | Ansichten | Dateien | Seiten |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Lokale Regel | 158 | 80 | 18 | 34 | 9 | 13 |
| Eingefroren | 145 | 85 | 26 | 47 | 12 | 19 |
| Kopie unterbrochen | 145 | 85 | 26 | 47 | 12 | 19 |
| Zufall aus vier Tasten | 161 | 95 | 0 | 43 | 7 | 13 |

Die [Summen](results/totals.csv) für Ansichten, Dateien und Seiten
zählen jede unterschiedliche Beobachtung innerhalb eines Verlaufs
einmal. Die Startansicht ist eingeschlossen. Der Leseraum umfasst
insgesamt 21 Ansichten. Die 256 Gelegenheiten je Arm sind
wiederholte Entscheidungen in vier gepaarten Starts.

| Start | Ansichten lokal | Eingefroren | Zufall | Sichtbar lokal | Eingefroren | Zufall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 94811 | 13 | 13 | 11 | 39 | 36 | 41 |
| 94812 | 5 | 10 | 9 | 29 | 34 | 44 |
| 94813 | 6 | 15 | 10 | 42 | 35 | 34 |
| 94814 | 10 | 9 | 13 | 48 | 40 | 42 |

Die [paarweise Differenz](results/gate.json) der Ansichten betrug
im Median −2,5 gegen eingefroren und −3,5 gegen Zufall. Besonders
deutlich ist der Unterschied zwischen Wirkung und Vielfalt bei
94813. Von 42 Änderungen im lokalen Arm führten 37 zu bereits
bekannten Bildern. Eingefroren waren es 21 von 35. Über alle
[Verläufe](results/runs.csv) zerfallen die sichtbaren Änderungen
in 30 neue und 128 bereits bekannte Ansichten beim Lernen,
gegenüber 43 neuen und 102 bereits bekannten Ansichten ohne Lernen.
Ein erneuter Besuch kann für eine Aufgabe sinnvoll sein. Die
Messung trifft keine Aussage über Absicht oder Leseverständnis.

## Welche Informationen die Motorwahl bestimmen

Die vier isolierten Gäste wurden jeweils frisch von der
schreibgeschützten Live-ISO ohne Netz gestartet. Die [GTK-Anwendung](../affordance_lab/README.md)
öffnet echte lokale Textdateien. In jedem Gast erhielt jeder native
Arm ein eigenes, neu initialisiertes Gewebe mit 43 913 Zellen und
155 552 Kontakten. Vor jedem Verlauf stellten vier feste
Tastendrücke die gleiche erste Ordnerauswahl her. Ein unverändertes
Wartebild prüfte den Start. Innerhalb der 64 Entscheidungen eines
Verlaufs liefen sowohl der Desktop als auch der neuronale Zustand
ohne Rückstellung weiter.

Die [native Anbindung](capture.py) verwendet vor der Wahl das
vollständige aktuelle RGB-Bild und die tonischen Rezeptorimpulse.
Das früheste Quorum von sechs verschiedenen Motorzellen mit
mindestens 390 µs Vorsprung entscheidet über Hoch, Runter, Eingabe
oder Escape. Andernfalls wartet der Organismus. Der Gast quittiert
die empfangene Taste und ihren Hardwarecode. Nur der bestätigte
Ausgang oder Warten und die phasischen Differenzimpulse aus dem
frischen Bildpaar gelangen in den Rückweg. Der Live-Ablauf
entnimmt keine Ausgaben, Bildfolgen oder Wirkungswerte aus der
archivierten Tabelle. Besuchszahlen und Dateizuordnungen entstehen
in der [externen Auswertung](analysis.py).

Die getrennte Erweiterung `motor(..., protection=...)` erlaubt für
künftige Experimente einen kompatiblen Zusatzhost. In sämtlichen
Verläufen hier bleibt diese Option aus. Die Messung bindet die
exakte Binärdatei des viergruppigen Referenzhosts ein.

## Was die technischen Prüfungen zeigen

Im unabhängigen [Technikvorlauf](results/calibration.json.gz) stimmten
16 physische Entscheidungen auf dem bereits bekannten Start 94601
exakt mit dem früheren [Tabellen-Replay](../affordance_policy/README.md)
überein. Alle [1 024 Hauptgelegenheiten](results/trials.csv.gz)
haben eine lückenlose Bildfolge und eine bestätigte Taste oder
überprüftes Warten. Die Übergänge und Rezeptorimpulse stimmen mit
der gemessenen Umgebung überein. Das [Messarchiv](results/observations.json.gz)
enthält Entscheidungsdaten, Motor-Spikes, Bildprüfsummen, Impulsfolgen
und Quittungen. Die Rohbilder bleiben außerhalb des Repositorys.

Der [native Replay](replay.py) mit den privaten RGB-Daten reproduzierte
16 Vorschläge und Rückmeldungen der Kalibrierung und 768 native
Modellentscheidungen mit ihren jeweiligen Rückmeldungen aus der
Hauptmessung exakt. Die übrigen 256 Entscheidungen der Hauptmessung
gehören zur Zufallskontrolle. Eine unabhängige Ausführung des
bisherigen Tabellenverfahrens auf den vier neuen Starts bestätigte
zusätzlich die 16 vollständigen Hauptverläufe einschließlich der
Zufallskontrollen. Alle vier automatisierten Prüffälle bestanden.

Die historische Auswertung und die neue Live-Serie verwenden verschiedene
Netzstarts. Gegenüber eingefroren fiel die Gesamtzahl sichtbarer
Wirkungen im früheren Versuch geringer und hier höher aus. Dieser
Wechsel ist kein isolierter Beleg für einen Unterschied zwischen
Live-Betrieb und Tabellenwiedergabe. Die je Start gepaarten Replays
prüfen genau diesen möglichen technischen Unterschied.

### Nachträgliche Diagnose

Im lernenden Arm wurde jede der 158 sichtbaren Wirkungen neuronal
beobachtet. Keine der übrigen 98 Gelegenheiten löste diese
Beobachterentladung aus. Die [Analyse der Motorwege](results/routes.csv)
zählt für jede besuchte Ansicht alle vier möglichen Tasten. Von
600 in ihrer jeweiligen Ansicht physisch wirksamen Motorwegen
erhielten 144 eine Hemmentladung. Bei wirkungslosen Tasten waren es
181 von 424. In 20 der 256 Gelegenheiten waren alle wirksamen Wege
betroffen. Alle diese 20 Fälle stammen aus demselben Start 94812.
Ein Hemmspike ist keine erzwungene Blockade. Auch bei Start 94813
mit dem größten Verlust an Ansichten trat keine gleichzeitige
Hemmung aller wirksamen Tasten auf. Die Beobachtung allein erklärt
den Erkundungsverlust daher nicht. Eine gezielte Unterbrechung auf
identischen Kopien desselben Zustands kann den Einfluss der Hemmung
auf den nächsten Vorschlag prüfen.

## Reproduktion

Ab `NERVA_Modell/research` rekonstruiert der folgende Test aus dem
veröffentlichten Archiv die Tabellen und die technische Prüfung
jedes Eingangs und Ausgangs.

```bash
exp=action_effect/affordance_live
bash "$exp/verify.sh"
```

Der native Host liegt auf dem separaten Zweig
`research/adaptive-generic-motor` des Modellrepositorys, Revision
`9ae4d68c2b594908d900d609d3a02caa1f72fb3a`. In dessen separater
Arbeitskopie mit passender benachbarter NERVA-Quelle lässt sich
die Binärdatei unabhängig von älteren Versuchsbinaries bauen.

```bash
cargo build --offline --locked --release --manifest-path research/action_effect/debian_goal_choice/adaptive_motor/Cargo.toml --target-dir target-indexed -j 2
export INDEXED_MOTOR_BINARY="$PWD/target-indexed/release/nerva-contextual-motor"
```

Zurück im Hauptrepository ab `research` wiederholt der folgende
Befehl die nativen Verläufe aus den veröffentlichten Pulsen und
startet unabhängig davon die frühere Tabellensteuerung mit den
neuen Netzstarts. Es wird kein Gast gestartet.

```bash
bash "$exp/verify.sh" "$INDEXED_MOTOR_BINARY"
```

Bei vorliegenden privaten Aufnahmen kann zusätzlich der
vollständige RGB-Pfad geprüft werden. Benötigt werden die beiden
[Sensorprogramme des Leseraums](../affordance_lab/README.md).

```bash
bash "$exp/verify.sh" "$INDEXED_MOTOR_BINARY" ../../Messungen/LR-0090-I-affordance-live
```

Zur neuen physischen Messung braucht es eine separate Arbeitskopie
ohne bisherigen Ergebnisordner dieser Studie, ein frisches privates
Ziel, die ursprünglichen Binärprüfsummen und den eingerichteten
Debian-Laborhost. Der Vorlauf ist Bestandteil des technischen Tests.

```bash
mod=action_effect.affordance_live
root=../../Messungen/LR-0090-I-affordance-live-repeat
python3 -B -m "$mod.capture" calibrate --binary "$INDEXED_MOTOR_BINARY" --private "$root"
python3 -B -m "$mod.capture" baseline --binary "$INDEXED_MOTOR_BINARY" --private "$root"
python3 -B -m "$mod.analysis" write
bash "$exp/verify.sh" "$INDEXED_MOTOR_BINARY" "$root"
```
