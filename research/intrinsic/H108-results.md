# H108 · Mehr verschiedene Tasten, weiterhin kein gelöster Auftrag

[Plan](H108.md) · [Gastvorbereitung](long_desk.py) · [Bau](long_build.py) ·
[Versuch](long_study.py) · [Unabhängige Prüfung](long_audit.py) ·
[Lean](https://github.com/SirGator/NERVA_Math/blob/8306fd8f5bcf9b1bc4a735e2ac437de2ed223e17/research/validation/CheckTerminalHistory.lean)

**Kein vollständiger Befehl in 96 Übungen und keine Lösung in
60 separaten Prüfungen.** In den ersten 120 eigenen Übungsfenstern
sendete die plastische Variante mit neuer Anbindung 22 verschiedene
Tasten, die alte 14. Bei festen Gewichten stieg die Zahl von 13 auf
21. Eine größere Tastenvielfalt lässt sich hier bereits durch die
Anbindung erreichen. Sie genügt nicht zum Nachahmen von Befehlen.

## Was selbstständig geschah

NERVA lief auf dem Host. Im isolierten Debian-13-Gast waren
`~/Desktop/Aufgabe.txt` in Mousepad und ein aktives Terminal bereits
offen. Das Labor schrieb und speicherte zwei weitere Sätze über die
Gasttastatur. Die Übung umfasste je sechs Beobachtungsfenster mit
extern vorgeführtem `ls` oder `pwd`, jeweils einschließlich Eingabe.
Anschließend stellte das Labor dieselbe Aufgabe mit leerer
Terminalzeile wieder her. NERVA hatte zehn eigene Fenster. Ein
externer Decoder wählte höchstens eine Taste aus den Motorimpulsen.
Weder ein Gesprächspartner noch eine Ergebniswertung gab dem Netz
Hinweise. Die eigene Tastenkopie erfasste nur ausgeführte eigene
Tasten. Die Übung prüft weder Navigation noch selbstständiges Öffnen.

In jeder der vier Bedingungen lief ein zusammenhängendes Netz mit
einer Million Kernzellen, acht Regionen, vier rekurrenten Eingängen
je Kernzelle, 256 Helligkeitskanälen, 29 Motor- und 29 Kopiezellen.
Die [neue Anbindung](H107-results.md) verwendet je Motor 256
Kernquellen mit je einem Kontakt pro Bildkanal und möglichst ähnlicher
Verstärkung. Die rekurrente Nachbarschaft der gewählten Quellen änderte
sich ebenfalls. Keine Gewichtsänderung zur Vorgabe einer Zuordnung.

Die ursprünglichen Varianten setzten die ersten zwölf Übungen aus
[H105](H105-results.md) fort. Alle vier erreichten 24 Vorführungen,
122,88 Sekunden Modellzeit, davon 76,8 Sekunden für die eigenen
Handlungen. Pro Fenster ein Bild für 32 Schritte zu 10 ms. Der
Zustand lief über die Wiederherstellung des Gastbildes und die
Sicherungen nach jeder sechsten Übung hinweg weiter. Die Übungen
verwenden dieselben beiden Aufgaben. Die drei späteren Formulierungspaare
waren während der Übung nicht enthalten.

## Tastenwahl im Gast

Jede Zeile enthält 120 freie Fenster. Die fünf häufigsten Tasten sind
pro Zeile neu bestimmt. Bit bezeichnet die Shannon-Entropie unter
gesendeten Tasten. Die beiden Streuungen sind die
Populationsstandardabweichungen über 29 Anschlüsse, jeweils geteilt
durch ihren Mittelwert. Die letzte Spalte zählt die gesendeten
Entscheidungen, bei denen Impulszahl und frühester Impuls noch keine
eindeutige Wahl ergaben und erst die Ankunftszahl entschied.

| Anbindung | Gewichte | Übungen | Tastenarten | Top 5 / gesendet | Bit | Ankünfte CV | Impulse CV | Letzter Vergleich |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Alt | plastisch | 1–12 | 14 | 87 / 119 | 3,277 | 4,98 % | 14,22 % | 45 |
| Alt | plastisch | 13–24 | 18 | 91 / 119 | 3,368 | 4,95 % | 13,99 % | 38 |
| Alt | fest | 1–12 | 13 | 90 / 119 | 3,191 | 4,99 % | 14,34 % | 31 |
| Alt | fest | 13–24 | 14 | 92 / 120 | 3,214 | 4,98 % | 14,22 % | 37 |
| Neu | plastisch | 1–12 | 22 | 84 / 117 | 3,504 | 1,34 % | 3,32 % | 73 |
| Neu | plastisch | 13–24 | 20 | 69 / 117 | 3,787 | 1,35 % | 3,03 % | 69 |
| Neu | fest | 1–12 | 21 | 70 / 117 | 3,808 | 1,33 % | 3,18 % | 61 |
| Neu | fest | 13–24 | 23 | 62 / 116 | 3,926 | 1,35 % | 2,90 % | 65 |

Mit der neuen plastischen Anbindung gewann in der ersten Hälfte
Z 26-mal und W 24-mal. P gewann zweimal, D einmal. In der zweiten
Hälfte gewann Z noch 25-mal, W zwölfmal und weder P noch D gewannen.
In der zweiten Hälfte waren es bei der neuen festen Anbindung
neun Tastenarten mehr als bei der alten festen Anbindung.

In der Übung begann die alte plastische Variante zweimal mit dem
passenden Buchstaben, die alte feste einmal. Das längste passende
Anfangsstück hatte genau einen Buchstaben. Beide neuen Varianten
begannen in keiner Übung mit dem passenden Buchstaben. Die
Sichtprüfung aller 55 eigenen Eingabetasten in den neu aufgenommenen
Übungen ergab 50 Fehlermeldungen und fünf leere Zeilen. Die früheren
24 Übungen sind bei H105 erfasst.

## Sechs Prüfungen ab jedem von zehn Zuständen

Die Zustände wurden für jeden Auftrag getrennt wiederhergestellt.
Alle Gewichte waren zum Testzeitpunkt fest. Je acht eigene Fenster,
ohne Demonstration. 474 Tastendrücke, sechs Pausen, acht Rücktasten.
Die Datei enthielt weder die Zeichenfolge noch eine Lösung. Die
Tabelle gibt pro Auftragspaar die erste unterschiedliche Entscheidung
**ab eins** an. Eine Pause zählt als Entscheidung.

| Ausgangspunkt | Übung | H106-Paar | Fragepaar | Nur ein Wort | Eingabetasten |
|---|---:|---:|---:|---:|---:|
| Alt | 0 | 3 | 3 | 3 | 4 |
| Neu | 0 | 3 | 2 | 4 | 3 |
| Alt, plastisch | 12 | 2 | 5 | 2 | 0 |
| Alt, fest | 12 | 6 | 2 | 2 | 0 |
| Neu, plastisch | 12 | 2 | 2 | 2 | 8 |
| Neu, fest | 12 | 2 | 2 | 3 | 8 |
| Alt, plastisch | 24 | gleich | 2 | 8 | 3 |
| Alt, fest | 24 | 2 | 2 | 5 | 1 |
| Neu, plastisch | 24 | 2 | 6 | 4 | 3 |
| Neu, fest | 24 | 2 | 2 | 3 | 1 |

29 von 30 Paaren erzeugten verschiedene Tastenfolgen. Keiner der
60 Versuche begann mit dem passenden ersten Buchstaben. Die
Permutation der Tastenbezeichnungen hat in allen 96 Übungen und
60 Tests eine exakte Treffererwartung von null. Schon die Länge
oder die Wiederholungsstruktur schließt die exakte Zielfolge aus.
Das ist eine schwache Kontrolle. Sie belegt keine Überlegenheit
gegenüber zufälligen Handlungen.

Sichtprüfung der 31 abgeschickten Zeilen in den Tests ergibt 13
Leerzeilen, 16 Fehlermeldungen und zweimal den gültigen Befehl
`w` im **ungeübten** neuen Netz. Er zeigte Benutzerinformationen.
Gefragt waren Ordnerinhalt bzw. Pfad. Die letzte Zeile `foz` nach
der zweiten Benutzeranzeige führte zu einer Fehlermeldung. Damit
ergab auch die Kontrolle möglicher anderer Lösungswege keinen Erfolg.

## Hat das Wort oder die Uhrzeit die Wahl verändert?

Die neuen Sätze „Display the contents of this folder.“ und „Display
the location of this folder.“ unterscheiden sich nur in einem Wort.
An den betreffenden Stellen weichen 2 032 Bildpunkte voneinander ab,
nach Abschwächung der Farbwerte noch 2 000. Bis einschließlich der
ersten anderen Taste unterschieden sich bei neun der zehn Zustände
alle anderen Sensorpixel überhaupt nicht.

Bei der ungeübten neuen Variante kam in beiden Fällen W, Eingabe, Z.
In den letzten beiden Bildern vor und einschließlich der vierten
Taste enthielt die Ausgabe von `w` je 156 weitere abweichende Pixel,
davon 151 nach Abschwächung. Die angezeigten Uhrzeiten waren verschieden.
Deshalb haben wir [nachträglich](long_screen.py) die vier möglichen
Kombinationen aus Aufgabenwort und übrigem Bild bis zur vierten
Entscheidung getrennt vom Gast aus demselben Speicherstand wiederholt.

| Wort | Übriges Bild aus dem Versuch mit | Erste vier eigene Tasten |
|---|---|---|
| contents | contents | W, Eingabe, Z, W |
| contents | location | W, Eingabe, Z, W |
| location | contents | W, Eingabe, Z, Rücktaste |
| location | location | W, Eingabe, Z, Rücktaste |

Die aufgezeichneten neuronalen Messwerte stimmten in allen vier
Fenstern jeweils mit dem Original des eingesetzten Wortes überein,
abgesehen von Laufzeiten. Dieses Paar isoliert einen visuellen
Einfluss der Schrift schon vor dem Unterricht. Es belegt keine
Wortbedeutung. Nach 24 Übungen tippte die neue plastische Variante
`wnznrlzq` bzw. `wnzlbrv` und im zweiten Fall zusätzlich die
Rücktaste. Es gibt keinen Beleg für eine beabsichtigte Korrektur.

## Messungen, Eingriffe und Reproduktion

Die [passive Vorhersage](long_history.py) auf den ursprünglichen
Eingaben reproduzierte in beiden Varianten die erste andere
ausgeführte Taste der neuen Anbindung. Fenster 6 ab null war das
erste freigegebene Fenster. Dort kam P anstelle von J. Ab Fenster 7
änderten sich sowohl das Sensorbild als auch die eigene Tastenkopie.
Ab Fenster 10 wich die Vorhersage erstmals vom Verlauf im Gast ab.
Über die 119 weiteren eigenen Entscheidungen gab es 68 Abweichungen
mit Plastizität und 72 bei festen Gewichten. Die Lean-Prüfung begründet
die Vorhersage nur bis zur ersten anderen eigenen Handlung bei
identischen Eingaben.

| 24 Übungen je Zustand | Kernimpulse | Zwischen Regionen | Lokale Erhöhungen | Lokale Senkungen |
|---|---:|---:|---:|---:|
| Alt, plastisch | 1 185 105 922 | 2 047 793 786 | 2 075 304 220 | 1 949 068 891 |
| Alt, fest | 1 176 707 007 | 2 033 281 281 | 0 | 0 |
| Neu, plastisch | 1 185 462 586 | 2 048 400 478 | 2 076 828 013 | 1 950 481 186 |
| Neu, fest | 1 177 072 148 | 2 033 905 801 | 0 | 0 |

Zwischen Regionen sind einzelne Übertragungen gezählt. Ein Impuls
kann mehrere Ziele haben. Gewichtsereignisse sind einzelne Änderungen,
auch wenn derselbe Kontakt viele Male beteiligt ist. Die Topologie
blieb fest. Alle 29 × 29 Kombinationen aus eigener Handlungskopie und
Tastenanschluss sind im [Graphen](long_weights.py) erreichbar. Die
mittlere kürzeste Distanz in rekurrenten Schritten für die gleiche
gegenüber anderen Tasten lag bei 3,828 gegenüber 3,759 im alten
und 3,448 gegenüber 3,344 im neuen Netz. Im rein erregenden
Teilgraphen betrugen die Mittelwerte 4,793 gegenüber 4,760 sowie
4,724 gegenüber 4,393. Auf den kürzesten Pfaden zur eigenen Taste
veränderten sich bis zum Ende netto 149 von 247 bzw. 113 von 175
verschiedenen Kanten. Bei festen Gewichten blieb jede unverändert.
Strukturelle Erreichbarkeit sagt nichts über die funktionale Nutzung
dieser Pfade aus.

* Vor jeder Modellinstanz Prüfung des tatsächlichen Layouts,
  bisheriger Speicherspitze und verfügbaren Haupt- und Plattenspeichers.
  Reserve je Start 1 119 741 824 Byte. Die maximale gemessene
  Prozessgröße bei der Aufnahme war 65 093 632 Byte RSS, ohne
  Debian-Gast und Auswertung. Der größte neue Speicherstand hatte
  44 382 181 Byte. Vor der ersten Eingabe bestätigte der Vergleich
  über 192 freie H105-Fenster die H107-Motorik und den unveränderten
  Kern unter den alten Handlungskopien.
* Alle 1 632 neuen Fenster (384, 768 und 480) mit 52 224 Takten
  wurden einschließlich der Messwerte außer Laufzeiten reproduziert.
  Alle 72 neuen Endstände stimmen bytegenau. Sämtliche zwölf
  Wiederholungen früherer H105-Prüfungen im Gast ergaben dieselben
  Sensorbilder, Tasten, Nachbilder und Endstände.
* Die vier Aufzeichnungen zu Vorbereitung, Fortsetzung, neuer Anbindung
  und Test umfassen 18 878 Kamerazeitschritte bei 10 Hz. Der lokale
  1080p-Vollfilm enthält alle neuen Aufnahmen in Reihenfolge.
  In markierten Ladepausen sind 294,7 Sekunden duplizierter Standbilder
  ausgespart. Die Originaldaten bleiben vollständig erhalten. Laufzeit
  26 min 33,1 s. Der Kurzfilm zeigt zwei ganze Übungen und zwei Tests
  in 42,4 Sekunden. Die beiden Ausgaben von `w` sind im Vollfilm
  bei 17 min 15,8 s und 17 min 26,8 s sichtbar.

Aus `NERVA_Modell/research` mit privatem Archiv I und abgetrennter
Kopie G des H105-Labors. Zum Einrichten ist die leere Ansicht
`sentenceReady` zu laden. Das Labor benötigt die sechs vorhandenen
Aufgaben-Snapshots von H105. G bezeichnet das isolierte Labor mit
lokalen QMP-Sockets. V ist ein neuer Ordner neben dem geprüften H105
und den vorbereiteten Daten aus H107. D ist ein leerer privater
Ausgabeordner. Der Aufruf von `long_desk` und die drei
Aufrufe von `long_study` benötigen den Gast. Die Prüfungen ab
`long_audit` lesen ausschließlich die Archive.

```bash
umask 077
V="$I/H108"
python3 -B -m intrinsic.long_desk "$G" "$V/setup"
python3 -B -m intrinsic.long_build "$V"
python3 -B -m intrinsic.long_history "$V" predict "$D"
for phase in classic balance tests; do
    python3 -B -m intrinsic.long_study "$G" "$V" "$phase"
    python3 -B -m intrinsic.long_audit "$V" "$phase" --quick
    python3 -B -m intrinsic.long_audit "$V" "$phase"
done
python3 -B -m intrinsic.long_history "$V" compare "$D"
python3 -B -m intrinsic.long_weights "$V" "$D/routes.json"
python3 -B -m intrinsic.long_screen "$V" "$D/word.json"
```

Der letzte Vergleich ist auf das in dieser Aufnahme beobachtete
Störbild zugeschnitten und verwirft andere Bildverläufe. Bei einer
neuen Aufnahme können Zeit und Ausgabe von `w` abweichen.

## Schlussfolgerung

Die neue Anbindung senkt die dauerhafte Ungleichheit der Eingänge.
Sie verlagert viele Entscheidungen auf den letzten externen Vergleich
der Ankunftszahlen. Doppelte Übungszeit und Zugang zu mehr Tasten
brachten unter den untersuchten Bedingungen keinen Aufgabenerfolg.
Ein Ausgangszustand und zwei Beispiele erlauben keine Aussage über
eine allgemeine Kapazitätsgrenze oder eine Intelligenzschwelle.
[H109](H109-results.md) und [H110](H110-results.md) verfolgen die
vorgeführten Zeichen bis zur nächsten eigenen Wahl.
[H111](H111.md), [H112](H112-results.md) und [H113](H113-results.md)
trennen die Information am Sensor von ihrer Nutzung im Netz.
