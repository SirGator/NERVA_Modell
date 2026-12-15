# NDM-0 · Ein Entwicklungsverlauf für Wahrnehmung, Handlung und Gedächtnis

Der [Vorabplan](PLAN.md) trennt gemeinsame Erfolgskriterien und
Diagnostik. Jeder Lauf startet einen Prozess des [nativen Modells](../examples/ndm0.rs).
Vom ersten bis zum letzten Takt teilen sich Wahrnehmung, Handlungsantrieb,
lokales Lernen und Entwicklung dieselbe Uhr, die gleichen Zellen und
laufenden Spuren. Der Prozess erhält nur Netzseed, Umgebungsseed, Dauer
und Versuchsarm. Die nachgelagerte Python-Auswertung kann während einer
Sitzung keine Relevanz oder Zielwerte an das Gewebe zurückgeben.

**Kein Lauf erreichte das gemeinsame Kriterium.** In beiden Serien
verband das Gewebe bei 10 von 12 Starts die geforderte Aktivitätsstabilität
mit visueller Wiedererkennung und dem Erhalt früher motorischer
Zuordnungen. Nur bei drei bzw. zwei Starts kam in der zweiten Hälfte eine
weitere korrekte Zuordnung hinzu. In keiner Sitzung übertraf die Vielfalt
der Aktionsübergänge beide Vergleichswerte. Die sieben Funktionen waren
auch bei eingefrorenen Gewichten schon im ersten Viertel vollständig
ausprobiert.

## Was die Messungen bedeuten

Die [Laborwelt](../examples/ndm0/lab.rs) führt sieben Befehle auf einem
16 × 16 RGB-Raster aus. Jeder Befehl schaltet eine eigene 4 × 4-Kachel
zwischen hell und dunkel um. In der Kontrollbedingung `shuffle` wird die
geschaltete Kachel bei jedem Befehl neu gezogen. Die tatsächliche
Aktionskopie bleibt erhalten. Der Rücklauf ist jeweils erst einen Takt
nach der Auswahl sichtbar. Die zeitversetzte Zuordnung wird auch über
Sekundengrenzen geprüft. Übertragbarkeit auf reale Desktopaktionen ist
damit offen.

Die Aktionskopie wird als neuronaler Impuls gegeben. Die Körperanbindung
legt die sieben Möglichkeiten und die Auswahl der letzten Motorentladung
pro 100-ms-Takt fest. Gleichzeitige Konkurrenten heben sich dort auf.
Strukturelle Entwicklung fügt unter lokalen Bedingungen Synapsen hinzu.
Alle Zellorte bleiben fest. Der Spaltenwert `stable` zählt langsame
Gewichtsspuren oberhalb der Prüfschwelle. Bereits die Anfangsgewichte
einiger Nachbarn liegen über dieser Grenze. Selbst im stillen Arm sind
am Ende der zwei Serien 5.592 bzw. 5.370 solcher Kontakte zu sehen,
obwohl keine einzige Entladung registriert wurde. Aus dem Zähler lässt
sich daher kein Wissenserwerb ableiten.

An den fünf Prüfpunkten werden auf getrennten Kopien die Gewichte
eingefroren und spontane Antworten einer Kopie ohne Prüfimpuls abgezogen.
Die visuelle Probe vergleicht eine Kachel mit ihrem durch Auslassen von
vier Stellen veränderten Gegenstück. Die motorische Probe misst, ob
ein Impuls im Kanal der Aktionskopie 1,5 ms später diejenigen Zellen
voraktiviert, die auf die zugehörige Kachel fallen. Im aktiven Verlauf
trifft die sensorische Folge 2 ms nach der Kopie ein. Die Sperrprobe
entfernt die ausgehenden Wege dieser Kopie. Sie prüft die Abhängigkeit
von diesem Zugang. Die Anordnung der Eingänge, die Aktionskopie und
das Prüfzeitfenster sind vorgegeben.

## Zwei vorab festgelegte Serien

Jede Serie kreuzt vier Netzinitialisierungen mit drei Umgebungsbelegungen
in sechs Bedingungen. Die beiden Serien sind voneinander getrennt.
Die folgenden Ergebnisse stammen aus 144 vollständigen 60-s-Läufen.
Die 84 Möglichkeiten je Arm und Serie entsprechen zwölf Sitzungen mit
je sieben Kanälen. Für die Intervalle wurden die beiden Seedachsen
gemeinsam über alle gepaarten Bedingungen 4.000 Mal gezogen. Bei vier
Netzen und drei Umgebungen je Serie ist ihre Aussagekraft begrenzt.

| Bedingung | Stabil, je 12 | Sicht am Ende, je 84 | Früh erworben und bis zum Ende erhalten, je 84 | Motorisch am Ende, je 84 |
| --- | --- | --- | --- | --- |
| Gemeinsam | 12 / 12 | 57 / 68 | 72 / 81 | 75 / 83 |
| Eingefroren | 12 / 12 | 20 / 20 | 0 / 0 | 0 / 0 |
| Zufällige Rückwirkung | 10 / 12 | 73 / 72 | 1 / 1 | 2 / 3 |
| Ohne Gewichtsbudgets | 8 / 5 | 83 / 84 | 77 / 80 | 79 / 82 |
| Ohne neue Kontakte und Stabilisierung | 12 / 12 | 58 / 66 | 70 / 79 | 74 / 81 |
| Ohne spontanen Antrieb | 0 / 0 | 22 / 26 | 0 / 0 | 0 / 0 |

Jede Zelle der Tabelle nennt Serie I und II in dieser Reihenfolge.
„Stabil“ bezieht sich auf den Aktivitätsbereich des Plans. Ohne
Antrieb blieben beide Serien alle 7.200 Takte still. Im gemeinsamen
Arm waren unter jeweils 7.200 Takten weder völlig stille noch zu
mindestens 90 % rekrutierte Takte. Ohne beide Gewichtsbudgets waren
1.277 bzw. 1.819 Takte gesättigt. Die hohe Zahl gleichzeitiger visueller
Treffer in diesem Arm ist angesichts dieses Unterschieds allein kein
ausreichender Grund für einen Architekturwechsel.

### Visuelle Antworten

Gegenüber dem jeweiligen Beginn stieg die korrekte Unterscheidung im
gemeinsamen Arm von 22 auf 57 bzw. von 26 auf 68 unter 84 Prüfungen.
Bei festen Gewichten sank sie auf jeweils 20. Der Unterschied der
Veränderungen beträgt +44,0 Prozentpunkte [32,1 bis 60,7] und
+57,1 Punkte [39,3 bis 76,2]. Mit den vollständigen Antwortmustern der
Halbzeit als unveränderte Referenz ließen sich am Ende noch 53 bzw. 64
der 84 verdeckten Ansichten zuordnen. Als Vergleich gelangen ohne
Budgets mit diesen Referenzen 59 bzw. 65. Die entsprechenden Werte bei
gleichzeitig neu erhobenen Referenzen lagen dort bei 83 und 84.

Bei zufälliger Wirkung erreichte die visuelle Erkennung ebenfalls hohe
Werte. Allein eine brauchbare visuelle Trennung verlangt in dieser
Anordnung somit keine verlässliche Motorzuordnung. Das Verfahren misst
eine externe Zuordnung sensorischer Antwortmengen unter partieller
Verdeckung auf denselben Kacheln. Es prüft weder eine Benennung noch
einen Transfer auf unbekannte Bilder.

### Eigenbewegung und Erhalt

Vor der ersten Bewegung traf die motorische Probe keine Zuordnung.
Die gemeinsame Schaltung erreichte nach 15 s 59 bzw. 66 Treffer, nach
30 s 72 bzw. 81. Alle zu diesem Halbzeitpunkt erworbenen Identitäten
wurden auch bei 45 und 60 s korrekt zugeordnet. Neue Entladungen und
synaptische Veränderungen gingen dazwischen weiter. An keinem der
beiden Endpunkte blieb nach Unterbrechung der Kopiezweige ein motorischer
Treffer übrig. Eine Handlung auf Basis der voraktivierten Information
ist damit noch nicht gezeigt.

In der durchmischten Bedingung stimmten 1.047 bzw. 1.025 Rückmeldungen
zufällig mit der ursprünglichen Zuordnung überein. Das Gewebe entwickelt
sich bei dieser Änderung auch insgesamt anders. Die jeweiligen
Spikezahlen betrugen 588.749 und 569.223 gegenüber 328.611 und 335.295.
Die Kontrollen erfassen den Gesamteffekt. Sie gleichen die resultierende
Aktivität und die weiteren Erfahrungen nicht an. Beim Vergleich mit
dem Arm ohne neue Kontakte und Stabilisierung lagen die motorischen
Endwerte nah beieinander. Eine besondere Rolle der beiden zusätzlichen
Mechanismen wird dadurch nicht belegt.

## Nachträgliche Diagnose der ausbleibenden Exploration

Die folgenden Analysen erläutern das unveränderte [Hauptkriterium](results/gates.csv).
Sie wurden nach Sichtung erster Daten ergänzt. Die begrenzte Zahl
möglicher zusätzlicher Zuordnungen ist für die Interpretation entscheidend.

| Kumulatives Kriterium | Serie I, je 12 | Serie II, je 12 |
| --- | ---: | ---: |
| Aktivität im erlaubten Bereich | 12 | 12 |
| Dazu visuelle Erkennung | 10 | 10 |
| Dazu Erhalt mindestens zweier früher Zuordnungen | 10 | 10 |
| Dazu eine weitere Zuordnung nach der Halbzeit | 3 | 2 |
| Dazu mehr Aktionsvielfalt als beide Kontrollen | 0 | 0 |
| Gegenprüfung ohne Forderung nach einer weiteren Zuordnung, mit Vielfalt | 0 | 0 |

In drei bzw. neun Sitzungen waren bereits bis zur Halbzeit alle sieben
Zuordnungen abgerufen worden. Von zwölf bzw. drei bis dahin fehlenden
Identitäten über alle Sitzungen hinweg wurden vier bzw. drei später
nochmals ausgeführt. Davon gelangen drei bzw. zwei am Ende.
Der Nenner des Hauptkriteriums bleibt bei zwölf Sitzungen.
In allen 24 gepaarten Starts wurden alle Möglichkeiten schon vor
Sekunde 15 mindestens einmal ausprobiert. Jeder spätere Treffer
bei einer zuvor fehlenden Zuordnung kann deshalb auch ein verspäteter
Erwerb nach früherer Exposition sein.

### Ausprobieren und Wiederholen

| Verschiedene Befehle in den ersten k Ausgaben, Mittelwerte | k = 7 | k = 14 | k = 28 | k = 56 |
| --- | ---: | ---: | ---: | ---: |
| Gemeinsam I | 5,42 | 6,50 | 6,83 | 7 |
| Eingefroren I | 5,33 | 6,58 | 6,83 | 7 |
| Gemeinsam II | 4,42 | 6,00 | 6,75 | 7 |
| Eingefroren II | 4,42 | 6,00 | 6,92 | 7 |
| Unabhängig gleichverteilt, Erwartungswert | 4,62 | 6,19 | 6,91 | 6,999 |

Der letzte Wert der Zufallsreferenz folgt wie die anderen aus
`7 · (1 − (6/7)^k)`. Bis zur letzten neuen Funktion brauchte das
lernende Gewebe im Mittel 20,75 und 21,58 Befehle, das eingefrorene
17,33 und 17,92. Die gepaarten Differenzen lagen bei +3,42 [−1 bis
12,5] und +3,67 [0 bis 11] Befehlen. In allen Fällen war die Menge
spätestens nach Befehl 51 ausgeschöpft. Das Experiment liefert keinen
Beleg für eine schnellere Erschließung durch Lernen.

In der zweiten Hälfte entfielen 3.518/3.599 und 3.589/3.600 eingetroffene
Folgen auf wiederholte Befehle, für die die jeweils letzte Probe bereits
eine neu erworbene korrekte motorische Zuordnung gezeigt hatte.
Das ordnet die Häufigkeit vertrauter Handlungen ein. Die beobachteten
Entladungen müssen hierfür keine Information über den Erfolg des Abrufs
genutzt haben.

### Veränderung gegenüber festen Gewichten

In der zweiten Hälfte unterschieden sich die Motorbefehle der gepaarten
Läufe in 3.031 bzw. 3.018 von je 3.600 Takten. Eine kleine Abweichung
im Rücklauf kann alle weiteren Schritte verändern. Der Unterschied
alleine belegt keine gezielte Anpassung. In dieser Hälfte lag die Zahl
verschiedener Übergänge bei gleicher Zahl von Befehlen bei 38,67 und
45,83 von 49 gegenüber 39,67 und 46,58 im eingefrorenen Vergleich.

Der vorab gewählte Vielfaltswert über die gesamte Sitzung lag im
gemeinsamen Arm bei 0,9643 und 0,9507. Die Differenz zur eingefrorenen
Kontrolle war −0,00004 [−0,0030 bis +0,0021] und −0,00040 [−0,0066
bis +0,0102]. Die Differenz zur analytischen Zufallsreferenz von rund
0,9780 war −0,0137 [−0,0228 bis −0,0069] und −0,0273 [−0,0507 bis
−0,0066]. Die genaue Paarzahl berücksichtigt den einen Takt ohne Ausgabe
in Serie I. Ein höherer Wert würde bessere Streuung belegen. Ob eine
Streuung auf Neugier oder zielgerichtete Nutzung hindeutet, ist eine
eigene Frage. Gewöhnung ist hier nicht separat ausgeschaltet worden.

Aus der Diagnose ergeben sich zwei getrennte Folgeprüfungen. Erstens sollten
bisher unerreichbare Wirkungen erst nach einer Lernphase verfügbar
werden. Zweitens sollte eine größere Menge erreichbarer Wirkungen die
vollständige Abdeckung erschweren. Dabei zählen Zeit bis zur Entdeckung
und die Neuzuordnung bei einer unerwarteten Änderung getrennt.

## Technische Verlängerung

Nach technischen Vorversuchen mit veränderter Anregung und lokalen
Grenzen wurde die Hauptkonfiguration festgehalten. Der abschließende
Techniklauf 85000 × 8500 über 60 s erreichte alle sieben motorischen
Zuordnungen bereits zur Halbzeit und behielt sie bis zum Ende.
Er gehört zu keiner der beiden Hauptserien.

Für die folgenden Stufen wurde ein separater Start 85301 × 8531
zweimal frisch bis zur jeweiligen Laufzeitgrenze simuliert. Die ersten
600 Sekundenprotokolle des Stundenlaufs stimmen vollständig mit dem
kürzeren Lauf überein, einschließlich bewirkter und ausgegebener Aktionen
und der Hashes der Spikefolgen. Die Prüfungen liegen je nach Dauer an
anderen Zeitpunkten. Beide Laufzeiten teilen dieselbe Vorgeschichte.

| Simulierte Dauer | 600 s | 3.600 s |
| --- | ---: | ---: |
| Reale Laufzeit des Erstlaufs | 54,71 s | 330,87 s |
| Spitzen-RAM des nativen Prozesses | 25.988 KiB | 35.572 KiB |
| Entladungen | 292.161 | 1.760.287 |
| Gemeldete Gewichtsänderungen | 376.821 | 1.973.092 |
| Stille und gesättigte Takte | 0 von 6.000 | 0 von 36.000 |
| Zusätzliche Kontakte | 256 | 256 |
| Endprobe visuell | 4/7 | 5/7 |
| Endprobe motorisch | 6/7 | 6/7 |

Nach 17 simulierten Sekunden entstanden in diesem Start keine weiteren
Kontakte. Gewichtsänderungen liefen weiter. Im Stundenversuch blieben
an allen vier Zwischen- und Endproben dieselben sechs motorischen
Zuordnungen und fünf visuellen Treffer bestehen. Bei blockierter Kopie
gab es keine motorischen Treffer. Der fehlende Kanal mit Index 1 wurde
genau in den ersten fünf Takten ausgegeben, danach kein einziges Mal
mehr. Seine Zuordnung gelang bei keiner Probe. Das Kriterium für
nachträglichen Erwerb scheiterte daher an fehlender weiterer Exposition,
obwohl die übrigen Zuordnungen erhalten blieben. Die Wiederholungen
der übrigen sechs Wirkungen erlauben keine Aussage über Langzeiterhalt
ohne Auffrischung.

Die 24-Stunden-Stufe blieb außerhalb des Zeitbudgets. Bei gleichem
Durchsatz wie im Stundenversuch wären etwa 132 reale Minuten für einen
Lauf nötig. Das ist eine Laufzeitprojektion, keine Messung der weiteren
Entwicklung. Ein einzelner Start über eine Stunde erlaubt keine
Verallgemeinerung über andere Anfangsbedingungen.

## Nachvollziehen

Aus dem Verzeichnis `NERVA_Modell/research` mit Python, NumPy und für
native Wiederholungen Rust sowie den lokal verfügbaren gesperrten
Cargo-Abhängigkeiten.

```sh
python3 -m unittest ndm0.test_endpoints
python3 -m ndm0.audit
bash ndm0/verify.sh
LONG=1 WORKERS=8 bash ndm0/verify.sh
```

Der zweite Befehl stellt die vollständige Ausgabe jeder Sitzung aus
`results/probes.json.gz` und `results/seconds.csv.gz` wieder her und
prüft die daraus berechneten Tabellen einschließlich der Ergebnis-Hashes.
Das Skript führt die 60-s-Läufe neu aus, mit `LONG=1` auch die archivierten
Langstufen. Ein optionaler erster Parameter bestimmt einen eigenen leeren
Laborordner, sonst wird ein temporärer Ordner verwendet. Zeit- und
Speicherwerte dürfen abweichen.

`seconds.csv.gz` enthält pro Zeile zehn Aktions- und zehn Effektpositionen.
Ein Bindestrich bedeutet keine Ausgabe bzw. keine eingetroffene Folge.
`checkpoints.csv` enthält Treffer und Kollisionen pro Prüfzeitpunkt.
Die Kollisionen zählen überzählige Fälle relativ zur Anzahl verschiedener
Antwortmengen, einschließlich der leeren Menge. `trials.csv.gz` trennt
je Identität die Zahl ausgeführter Aktionen mit bereits fälliger Folge,
der erlebten Kacheländerungen und der Fälle gleicher Identität. In
`sessions.csv` bleibt pro Entwicklungsgeschichte ein Datensatz.
`pairs.csv` vergleicht die Aktionsvielfalt bei gleicher Zahl ausgegebener
Befehle. Die Intervalltabelle `effects.csv` gibt Differenzen zwischen
gemeinsamem Lauf und der jeweiligen Kontrolle an, getrennt nach Serien.
Anteile verwenden die Skala 0 bis 1. `visual_change` ist die Veränderung
vom Start bis zum Ende in Anteilen von sieben Proben. `visual_transfer`,
`learned`, `retained`, `fresh` und `end` zählen Identitäten unter sieben.
`costs.csv` enthält Prozesszeiten in Mikrosekunden und Spitzen-RAM in KiB.
Die Manifeste der Versuchsreihen sichern die Ausgangscommits und
Quellprüfsummen, einschließlich der damals noch unveröffentlichten Dateien.
Der vollständige Nachlauf reproduzierte alle 147 nativen Ergebnisse
exakt. Dazu gehören die 144 Hauptläufe, der technische Vorlauf sowie die
beiden längeren Stufen. Die Datei `replay.csv` enthält die Ergebnis-Hashes
des Nachlaufs und dessen eigene Ressourcenmessungen. Die Rohdaten der
Erst- und Wiederholungsversuche liegen im lokalen Labor unter
`DebianEntwicklung/NDM0-01`.

Die nachträgliche Diagnose in `ceiling.csv` und `cumulative.csv`
trennt frühe Vollständigkeit von fehlender späterer Exposition.
`reach.csv`, `halves.csv`, `quarters.csv` und `exploration.csv`
dokumentieren die ergänzenden Verhaltensvergleiche. Bei der Reichweite
zählt der Zeitpunkt der Ausgabe. In der Auswertung der vier Abschnitte
zählt der Eingang der Rückwirkung. `known_repeats` zählt eine
Wiederholung, wenn der Kanal bereits früher erprobt, vor der Entwicklung
erfolglos und beim jüngsten Prüfpunkt korrekt war.
