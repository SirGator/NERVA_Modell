# Mehr Kernneuronen bei gleicher Sehschärfe

**Der 64-mal größere Kern lieferte nach der Übung 8 von 12 richtigen
Antworten, der kleinste Kern 5 von 12.** Keine Größe löste mit allen
drei Startwerten beide Formulierungen für beide Zielzeichen.

## Vor der ersten Berechnung festgelegt

Die [Voruntersuchung](../observatory/DELAY.md) zeigte zwei Engpässe.
Nach langer Übung verstummten die Motorzellen oft. Auch mit der bereits
untersuchten lokalen Ratenkorrektur verfehlte das kleine Netz die vier
Aufgaben. Wir prüfen, ob mehr rekurrente Zellen bei gleicher Auflösung
helfen, das letzte Zeichen trotz anderer Formulierung richtig wiederzugeben.

Wir vergleichen 256, 1.024, 4.096 und 16.384 Kernzellen. Hinzu kommen
immer 4.096 Grausensoren, zwei Motorzellen und zwei Aktionskopien.
Wir übernehmen das kortikale Modell, vier rekurrente Ausgänge je
Kernzelle, die verteilte Projektion, den Poisson-Sensor und die
Tasten A und D aus `practice61`. Die Hauptreihe nutzt für alle Größen
die vorhandene lokale Ratenkorrektur mit zwei Sekunden Zeitkonstante.
Die ursprüngliche Paarregel dient als zweiter Vergleich.

Die Anfangsgewichte zu jedem Motor werden mit acht geteilt durch die
Zahl seiner Eingangskanten aus dem Kern multipliziert. Diese Zahl
folgt aus der [verteilten Projektion](../../Modell/src/model/topology.rs)
und wird im untrainierten Modell nachgemessen. Das hält die erwartete
Summe je Motor bei ungefähr 9,6. Zufällige Einzelgewichte, Hemmung,
räumliche Dämpfung und spätere Änderungen bleiben erhalten. Wir speichern
die gemessene Anfangssumme beider Kanäle gemeinsam. Bei fester Zahl
visueller Kanten verändert sich mit der Kerngröße auch die durchschnittliche
Zahl der visuellen Eingänge je Kernzelle.

Das Labor hatte alle Aufgaben als `Aufgabe.txt` in Debian gespeichert
und vor der Übergabe geöffnet. Jedes Netz erhält dieselben vollständigen
Übungsbilder und tatsächlich ausgeführten Tastenkopien des früheren
Laufs 61. Die Übung „Explore the keyboard.“ enthält kein Beispiel
einer richtigen Antwort. Nur der Ursprungslauf hat seine Umgebung
tatsächlich gesteuert. Alle Größenvergleiche sind Offline-Nachläufe.
Es gibt keinen Textkanal zum Modell.

Aus jedem Zustand entstehen vier getrennte eingefrorene Kopien. Jede
sieht für acht Fenster à 50 ms ein unverändertes erstes Gastbild. Die
Reihenfolge der Bilder in der Auswertung ist fest.

1. Repeat the last letter of lea
2. Repeat the last letter of led
3. Enter only the final character in lea
4. Enter only the final character in led

Wir werten das achte Fenster mit der letzten ausstehenden Aktionskopie
aus. Fenster eins und vier sowie der Verzicht auf die Kopie sind
Zusatzmessungen. Die vorgeschriebenen Tasten lauten A D A D. Stille ist
falsch. Zusätzlich zählen wir vertauschte Ziele, gleiche Antworten bei
unterschiedlichen Zielen im selben Satz und Wechsel bei gleichem Ziel
zwischen den Sätzen. Scheineingriff und unveränderte Messung müssen
übereinstimmen, vollständige visuelle Blockade muss die Bildabhängigkeit
beseitigen.

Primär vergleichen wir die Ausgangslage mit dem Zustand nach 60
Übungsfenstern. Wir beginnen mit Startwert 61 über alle Größen und
wiederholen für 62 und 63, soweit die Laufzeit reicht. Zusätzliche
240 und 720 Fenster werden je nach gemessener Rechenzeit als
Langzeitvergleich getrennt ausgewiesen. Priorität haben die vier
Größen vor längerer Übung. Pro Größe verlangen wir als erstes positives
Signal vier von vier richtigen Antworten nach 60 Fenstern bei jedem
der drei Startwerte, jeweils besser als vor der Übung, im 256er-Netz und
bei visueller Blockade. Einzelne richtige Tasten, bloße Aktivierung und
Treffer in früheren Fenstern reichen nicht. Ein solcher Befund wäre
auf diese zwei Schreibweisen und Zeichen beschränkt. Ein einfaches
Kopieren des letzten Zeichens könnte ausreichen. Selbstständiges
Dateiöffnen, Sprachverständnis und allgemeines Denken bleiben offen.

## Ergebnisse vom 12. Dezember 2026

Nach 60 Übungsfenstern, also drei Sekunden Modellzeit, gab jedes Netz
im achten Testfenster nach 400 ms eine Taste aus. Die vier Buchstaben
pro Startwert stehen für getrennte Aufgaben. Die richtige Zuordnung
ist `ADAD`. Die zwölf Antworten einer Zeile stammen aus nur vier
unterschiedlichen Gastbildern und einer einzigen Übungsgeschichte.

| Kernzellen | Vorher von 12 | Startwert 61 | 62 | 63 | Nachher von 12 | Bei vertauschtem Ziel von 12 |
|---:|---:|:---:|:---:|:---:|---:|---:|
| 256 | 5 | DDDD | DDDD | DDDA | 5 | 7 |
| 1.024 | 5 | DDDA | AAAA | ADAD | 7 | 5 |
| 4.096 | 5 | DADD | ADAD | DDDD | 7 | 5 |
| 16.384 | 6 | AAAD | AAAD | AAAA | 8 | 4 |

Der größte Kern antwortete auf die kurze Formulierung ausnahmslos mit
A. Die beiden zusätzlichen Treffer gegenüber dem untrainierten Zustand
entstanden bei der langen Formulierung. Für dieses Satzpaar ändern sich
Wortlaut und Position des Zielzeichens zusammen. Ein Vorteil für
beliebige neue Sätze lässt sich daraus nicht ableiten.

Nur zwei der zwölf trainierten Netze lösten alle vier Aufgaben.
Bei 1.024 Kernzellen und Startwert 63 sowie 4.096 und Startwert 62
blieb der volle Treffer auch ohne ausstehende Aktionskopie erhalten.
Im Fenster unmittelbar davor lauteten die Antworten jedoch `ADDA`
und `DDDD`. Die beiden Ergebnisse hängen also vom Messzeitpunkt ab.
Ob ein größerer Kern tatsächlich hilft, müsste sich an weiteren
unbekannten Aufträgen mit anderer Zeichenposition, weiteren Startwerten
und eigenen Tastenerfahrungen bewähren.

| Kernzellen | Treffer Fenster 1 / 4 / 8 von je 12 | Gleiche Taste trotz anderem Ziel von 6 | Andere Taste trotz gleichem Ziel von 6 | Treffer ohne letzte Kopie von 12 |
|---:|:---:|---:|---:|---:|
| 256 | 6 / 5 / 5 | 5 | 1 | 5 |
| 1.024 | 6 / 5 / 7 | 3 | 1 | 8 |
| 4.096 | 6 / 7 / 7 | 3 | 1 | 8 |
| 16.384 | 6 / 6 / 8 | 4 | 2 | 7 |

Die drei letzten Spalten beziehen sich auf Fenster acht. Bei 16.384
Kernzellen lieferte die Messung ohne letzte Kopie `AAAD`, `DDAA` und
`ADDA`. Alle Scheineingriffe ergaben exakt dieselben Motorzählungen und
Entscheidungen wie die unveränderten Kopien. Die Unterbrechung aller
16.384 visuellen Leitungen führte je Messpunkt über acht Fenster zu
identischen Antworten auf alle Aufgaben und im achten Fenster stets
zu Stille. Damit war die Bildübertragung für die Aktivität nötig.
Die Kontrolle isoliert nicht, welche Information das Netz genutzt hat.

### Weitere Vergleiche mit Startwert 61

Mit der ursprünglichen Paarregel stimmten die Reaktionen vor der Übung
für jede Größe mit denen bei lokaler Ratenkorrektur überein. Nach 60
Fenstern lauteten sie in aufsteigender Größe `AAAA`, `DDDD`, `AAAA` und
`AADA`. Das kleine Referenznetz gab in allen 60 Übungsfenstern exakt
die Motorzählungen und Entscheidungen des ursprünglichen VM-Laufs wieder.

Bei 256 und 1.024 Kernzellen verlängerten wir die Übung mit
Ratenkorrektur auf 240 Fenster. Die vorherigen Messpunkte 0 und 60
stimmten in allen einzelnen Fenstern und Eingriffen überein. Nach
zwölf Sekunden Modellzeit lauteten die Antworten `AAAA` und `AADD`.
Beide Netze trafen damit zweimal. Die verlängerten Messungen dauerten
87,4 und 113,6 Sekunden. Wegen der Rechenzeit beschränkten wir diese
Zusatzmessung auf die beiden kleinsten Kerne und ließen die optionalen
720 Fenster in dieser Reihe aus.

### Tatsächliche Netzgröße und Aufwand

Jeder Motor hatte im kleinsten Kern 102 Eingänge aus dem Kern und bei
allen anderen Größen 128. Die gemessene anfängliche Gewichtssumme beider
Motoren lag zwischen 18,99 und 19,36. Die Zahl der visuellen Kanten
blieb gleich. Rechnerisch entfielen damit im Mittel 64, 16, 4 und 1
visuelle Eingänge auf eine Kernzelle. Ein größerer Kern erhält hier
kein feineres Bild. Der Wechsel des letzten Zeichens änderte in
beiden Sätzen jeweils nur zwei von 4.096 Helligkeitswerten.

| Kernzellen | Neuronen gesamt | Synapsen vorher | Synapsen nach 60 | Laufzeit in s | CPU in s | Spitzenbedarf in MiB |
|---:|---:|---:|---:|---:|---:|---:|
| 256 | 4.356 | 17.624 | 18.316–18.326 | 37,7 | 37,4 | 94,9 |
| 1.024 | 5.124 | 20.748 | 24.794–24.807 | 49,1 | 48,5 | 100,4 |
| 4.096 | 8.196 | 33.036 | 49.413–49.420 | 84,3 | 83,6 | 173,1 |
| 16.384 | 20.484 | 82.188 | 150.428–150.658 | 124,0 | 122,7 | 428,5 |

Die letzten drei Spalten sind Mediane der drei Hauptläufe je Größe.
Gemessen wurde jeweils der Linux-Prozess `intervene` einschließlich
Übung, aller Verzweigungen und Kontrollen. Die separate Strukturmessung
mit `observe` und das Aufbereiten der Bilder in Python sind ausgenommen.
Bis zu vier Prozesse arbeiteten gleichzeitig. Der Spitzenbedarf
entspricht dem höchsten residenten Speicher des jeweiligen Prozesses.

## Durchführung und Nachprüfung

Das [Auswertungsprogramm](desktop_scale.py) verwendet die vorhandenen
Programme [observe](../examples/observe.rs) und
[intervene](../examples/intervene.rs). Es prüft die vier Texte anhand
der externen Eingabeprotokolle und die vier ersten Bildschirmbilder
anhand der archivierten RGB-Daten. Innerhalb beider Formulierungen
unterschieden sich jeweils genau 70 Pixel im letzten Zeichen. Der
neuronale Prozess bekommt bei jeder Verzweigung die vollständigen Bilder.

Für den Vorlauf werden Motorzählungen und Entscheidungen pro Fenster
aufbewahrt. Jeder Messpunkt enthält den Stand der Synapsenzahl und
für jede Verzweigung die Antworten aller acht Fenster, die Nummern
der blockierten Kanten und die Zahl der gelöschten ausstehenden Signale.
Bei leerer Aktionskopie wird dasselbe Ergebnis zweimal protokolliert.
In Fenster 60 war die ausstehende Rückmeldung D, in Fenster 240 leer.
Die weiteren Probeantworten gehen nie als neue Tasten zurück.

Reproduktion unter Linux ab `NERVA_Modell/research` mit NumPy, Pillow,
den beiden Release-Programmen und dem originalen Messarchiv. Die
Elternpfade in den Metadaten müssen weiterhin zum Archiv führen.
`ARCHIVE` enthält `practice61`, `shorta61`, `shortd61`, `longa61` und
`longd61`. `OUT` ist ein neuer privater Ausgabeordner. Die Programme
werden beim ersten Lauf nach `OUT/bin` kopiert und danach von dort
verwendet. Mit `--binaries` kann man ein Verzeichnis gesicherter
Release-Programme wählen. Die Reihen lassen sich nacheinander starten.

```bash
python3 -B -m unittest echo.desktop_scale_test
python3 -B -m echo.desktop_scale "$ARCHIVE" "$OUT" pilot --seeds 61 --arms corrected
python3 -B -m echo.desktop_scale "$ARCHIVE" "$OUT" s62 --seeds 62 --arms corrected --jobs 1
python3 -B -m echo.desktop_scale "$ARCHIVE" "$OUT" s63 --seeds 63 --arms corrected --jobs 1
python3 -B -m echo.desktop_scale "$ARCHIVE" "$OUT" standard --seeds 61 --arms original --jobs 1
python3 -B -m echo.desktop_scale "$ARCHIVE" "$OUT" extended --seeds 61 --arms corrected --jobs 1 --sizes 256 1024 --stop 240
python3 -B -m echo.desktop_scale "$ARCHIVE" "$OUT" comparison --compare pilot s62 s63 standard extended
```

Die Rohdaten verbleiben unter `Messungen/Symbolerwerb/Skalierung/Desktop`.
Dort enthält `source/echo/DESKTOP_SCALE.md` die Festlegung vor dem ersten
Lauf. SHA-256 der gesicherten Programme

| Programm | SHA-256 |
|---|---|
| observe | `9404fa6aab31e721a02e1bacbbd68497e7cba6ef2e3a4536ab9d46791cfd817f` |
| intervene | `ff40fd83b92907f605e6abb060579ac8103d9f5d32cc6a1dcced99cf4a3b1f26` |
