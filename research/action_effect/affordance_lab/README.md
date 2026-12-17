# LR-0090-I · Ein lokaler Leseraum mit vier physischen Tasten

Die [fortlaufende Textzeile](../debian_goal_choice/saturation_flow/README.md)
änderte sich bei nahezu jedem zufälligen Tastendruck. Im neuen
Leseraum veränderten **44 von 64** gleichverteilten Anschlägen
das Bild. Die feste Referenzfolge erreichte alle zwölf Leseseiten
und 64 sichtbare Änderungen. Diese [vorab geplante Prüfung](PLAN.md)
belegt den Spielraum der Umgebung. Beide Folgen waren extern
vorgegeben. Die Prüfung umfasst keine neuronale Handlungsauswahl.

## Physische Messungen

Zwei frisch gestartete Debian-Gäste ohne Netzwerkzugang nutzten eine
schreibgeschützte Live-ISO und denselben GTK-Start. Das [Gastprogramm](guest.py)
legte in jedem Gast drei temporäre Ordner mit je zwei lokalen
Textdateien an. Beim Öffnen liest es den Dateiinhalt neu ein. Der
Leseraum ist eine eigene GTK-Anwendung mit festen Inhalten. Die
Ergebnisse lassen keine Aussagen über beliebige Dateimanager oder
unbekannte Dokumente zu.

| [Verlauf](results/summary.csv) | Sichtbare Änderungen | Ansichten mit Start | Betretene Ordner | Geöffnete Dateien | Gesehene Seiten |
| --- | ---: | ---: | ---: | ---: | ---: |
| Zufall mit Start 94081 | 44/64 | 10/21 | 3/3 | 1/6 | 1/12 |
| Referenz | 64/64 | 21/21 | 3/3 | 6/6 | 12/12 |

Jeder Eintrag für Ordner, Dateien und Seiten zählt verschiedene
erreichte Objekte. Dass beide Folgen alle Ordner erreichten, verdeckt
den Unterschied beim Öffnen und Durchblättern. Änderungen allein
können auch durch Hin- und Herbewegen der Auswahl entstehen.

Nach dem 64er-Lauf des Referenzgasts prüften wir alle
[84 Kombinationen aus Ausgangslage und Taste](results/tests.csv).
Der Gast quittiert allein Hardwarecode und Taste. Der Beobachter
rekonstruierte unabhängig aus der Reihenfolge die erwartete Auswahl
und prüfte sie gegen das vollständige Bild. Die Wiederkehr zu einer
Auswahl ergab jedes Mal dasselbe Bild, auch über Gäste hinweg.

| Taste | QEMU-Code | GTK-Hardwarecode | Sichtbar | Wirkungslos |
| --- | --- | ---: | ---: | ---: |
| Hoch | `up` | 111 | 11 | 10 |
| Runter | `down` | 116 | 11 | 10 |
| Eingabe | `ret` | 36 | 9 | 12 |
| Escape | `esc` | 9 | 18 | 3 |

In jeder Ansicht wirken zwei oder drei der vier Tasten. Beispielsweise
öffnet Eingabe in der Dateiauswahl ein Dokument, auf der Leseseite
bleibt sie ohne Wirkung. Hoch wirkt auf der zweiten Seite und bleibt
auf der ersten Seite ohne Wirkung. Im [gesamten Archiv](results/observations.json.gz)
sind 812 korrekt quittierte Anschläge verzeichnet. Davon gehören 128
zu den beiden Hauptläufen, 84 zu den Einzelprüfungen und 600 zur
Navigation und Rückkehr zwischen Einzelprüfungen.

## Sensorische Übertragung und Grenze

Alle [21 Zustände](results/states.csv) ergaben am unveränderten
8×8-Rezeptorfeld verschiedene Vollbilder, verschiedene aktive
Adressmengen und verschiedene exakte tonische Impulsfolgen.
Die [kalibrierte vorzeichenbehaftete Differenzspur](../debian_goal_choice/saturation_detail/README.md)
reagierte in den Einzelprüfungen auf 49 von 49 geänderten Bildern
und auf keines der 35 unveränderten Bilder. Auch der alte
Differenzkanal erreichte bei diesen großflächigen Änderungen 49 von
49. Die Messung belegt hier keinen Vorteil der neuen Schwelle.
Die [beiden vorab festgelegten Kriterien](results/gate.json) sind
erfüllt. Unterscheidbarkeit am Rezeptor garantiert keine nutzbare
Trennung in einem späteren neuronalen Zustand.

## Zufall über die vollständige Tabelle

Als nachträgliche Diagnose zählt [expectation.py](expectation.py)
die Auswirkungen aller 4⁶⁴ gleichwahrscheinlichen Tastenfolgen
auf der gemessenen, als deterministisch angenommenen Tabelle. Die
Anzahl bisheriger Pfade wird bei jedem Schritt auf die vier Nachfolger
verteilt. Dazu gehören Selbstübergänge und mehrere Tasten mit identischem
Ziel. Für die Wahrscheinlichkeit, eine Ansicht jemals zu erreichen,
werden zusätzlich die Pfade gezählt, die diese Ansicht umgehen.
Jede Datei beginnt auf ihrer ersten Seite. Das Erreichen dieser
Seite ist damit gleichbedeutend mit mindestens einem Öffnen der Datei.

Die [ganzzahligen Summen](results/uniform_expectation.csv) geteilt
durch die Zahl der Folgen ergeben ab der ersten Ordnerauswahl im
Mittel 39,074 sichtbare Änderungen, 10,907 verschiedene Ansichten
einschließlich der Startansicht, 2,448 verschiedene Dateien und
4,122 verschiedene Seiten. Dies sind bedingte Modellwerte. Es gab
einen physischen Zufallslauf. Jede spätere Untersuchung muss
Warteentscheidungen, andere Startlagen oder veränderte Dateien in
ihrem eigenen Vergleich berücksichtigen.

## Datenpfad für spätere Versuche

Der [physische Adapter](lab.py) akzeptiert nur die vier QEMU-Tasten.
`guest(folder)` startet einen eigenen Gast auf dem unveränderten
Debian-Launcher. `measure(vm, frames, before, key)` prüft das
Vorbild, sendet einen Tastendruck mit Loslassen, kontrolliert die
GTK-Quittung und liefert das stabile Nachbild mit dem Messprotokoll.
Die Auswertung der Messung erfolgt [außerhalb des Gasts](analysis.py).
Die Impulsfolgen dieses Versuchs wurden erst nach dem Abschalten des
jeweiligen Gasts berechnet.

Für einen Replay stehen im Referenzgast `sessions[1]` des Archivs
alle Einträge mit `phase == "test"` zur Verfügung. Das erste
`before` des Gastprotokolls bezeichnet das Startbild. Jeder Schlüssel
`(before, action)` ergibt genau ein `after`. `tonic[before]` liefert
die vollständige tonische Liste. Der zugehörige Eintrag in `effects`
trägt `pair = [before, after]` und die kalibrierte Liste `pulse`.
Beide Impulslisten enthalten Paare aus Mikrosekunden und Rezeptoradresse.
`old` ist die frühere Differenzspur. Hashes dienen ausschließlich der
Verwaltung der Umgebung und des Archivs. Ein späteres Gewebe erhält
sensorische Impulse und gegebenenfalls den bestätigten eigenen
Motoranschluss. Die Zustandsnummern aus der externen Analyse und
die Referenzfolge sind dafür ungeeignet.

## Reproduktion

Fünf Kontrolltests und die öffentliche Rekonstruktion aus den
veröffentlichten Messungen bestanden. Das lokale Replay der privaten
RGB-Daten reproduzierte alle Impulsfolgen beider Gäste exakt. Es prüft
Journale und Sensoren. Ein erneuter physischer Versuch erfordert zwei
neue Gaststarts.

Ab `NERVA_Modell/research` genügt für die öffentliche Prüfung

```bash
exp=action_effect/affordance_lab
bash "$exp/verify.sh"
```

Die lokalen vollständigen RGB-Aufnahmen bleiben außerhalb der
Repositories. Mit Zugriff auf diese Messdaten prüft man zusätzlich
die unveränderten nativen Sensoren.

```bash
cargo build --offline --locked --release --example baby1_sensor -j 2
cargo build --offline --locked --release --manifest-path action_effect/debian_goal_choice/saturation_detail/Cargo.toml --target-dir target -j 2
bash "$exp/verify.sh" ../../Messungen/LR-0090-I-affordance-lab
```

Für eine neue physische Wiederholung im eingerichteten Debian-Labor
werden ein frisches privates Zielverzeichnis und eine separate
Arbeitskopie ohne den bisherigen Ergebnisordner dieser Studie benötigt.

```bash
python3 -B -m action_effect.affordance_lab.capture --private ../../Messungen/affordance-repeat
python3 -B -m action_effect.affordance_lab.analysis write
bash action_effect/affordance_lab/verify.sh ../../Messungen/affordance-repeat
```
