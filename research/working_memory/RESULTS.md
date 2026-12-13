# Wann lohnt sich ein zweiter Blick?

Stand vom 12. Dezember 2026. **In drei neuen Durchläufen
gelangen 1 046 von 1 080 Aufgaben mit gezielter Zweitaufnahme.**
Davon waren 686 von 720 Aufgaben mit verlangter Textausgabe
richtig. Eine gleich große Zahl zufällig gewählter Zweitaufnahmen
führte zu 943 von 1 080 Treffern. Eine einfache Schwelle für
unsichere Erkennungen erzielte ähnlich gute Ergebnisse wie die
aufwendigere Auswahl durch zwei Leser.

## 1. Was der Versuch misst

Der [Plan](PLAN.md) verlangt einen leeren Bildschirm zwischen
einer Buchstabenfolge und dem sichtbaren Auftrag. Ein Treffer
erfordert Stille bis einschließlich Hinweis und die vollständige
geforderte Ausgabe innerhalb der nächsten zehn Fenster ohne
weitere Zeichen. Bei der Anweisung zum Verwerfen ist nur
vollständige Stille richtig. Ein Leser, der immer schweigt,
erreicht ein Drittel. Mehrere Aufgaben laufen ohne externe
Rücksetzung hintereinander.

Die Verarbeitung umfasst einen real ausgeführten H100-Ring
in der CPU-Implementierung, eine unterrichtete Projektion,
acht abklingende Plätze und neue Freigabe- und Motorzellen.
H100 ist die Bezeichnung des Modellversuchs. Der Lauf erforderte
keine GPU. Die Projektion erhält die Impulse aller feuernden
Kernzellen, gruppiert nach 256 primären visuellen Anschlüssen.
Es gibt keine Rückführung der erzeugten Zeichen in den Kern.
Die Wirkung des lokalen STDP auf die Ergebnisse wurde hier
nicht isoliert.

Der erste Unterricht an 100 000 Zellen umfasst 1 224 beschriftete
Einzelbilder und 36 Demonstrationen mit je zwei Buchstaben.
Die [Wahl der Merkmale](READOUT.md) ergab 340 von 340 richtigen
Entwicklungsbildern für beide Eingänge. Verwendet wurden die
Schwelle bei 1/8 und Regularisierung 1 für den Kern, Quadratwurzel
und Regularisierung 100 für die Rezeptoren. Bei 54 kurzen
Entwicklungsaufgaben gelangen beiden Wegen 53 Treffer. Bei der
Demonstration bestätigten zwölf Beispiele die Löschung, zwölf
die umgekehrte und elf die ursprüngliche Reihenfolge im Kernleser.
Die bekannte Auftragszuordnung wird zur Erzeugung von Beispielen
und zur Wertung benutzt. Die Freigabe im laufenden Leser
verwendet die gelernten Verbindungen.

## 2. Verzögerte Ausgabe mit unveränderten Gewichten

| Messung | Vorwärts | Rückwärts | Still | Alle | Alle drei je Folge | Direkte Rezeptoren |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 Mio., bekannte Schrift | 56/60 | 55/60 | 60/60 | 171/180 | 52/60 | 179/180 |
| 1 Mio., fremde Schrift | 0/60 | 0/60 | 43/60 | 43/180 | 0/60 | 65/180 |
| 100 Mio., zwölf kurze Wörter | 12/12 | 12/12 | 12/12 | 36/36 | 12/12 | 36/36 |

Der große Ring verarbeitete alle 993 Bilder in 3 972 Takten
in rund 720 Sekunden. Der Spitzenwert des residenten Speichers
im Kindprozess lag bei 4 501 080 KiB. 55 323 566 der
100 Millionen Kernzellen feuerten mindestens einmal, insgesamt
wurden 7 921 194 065 Kernimpulse gezählt. Im letzten Leerfenster
vor jedem Hinweis waren sowohl die Rezeptoren als auch die
Kernimpulse still. Die Zusatzplätze blieben belegt.
Alle 110 verlangten Buchstaben kamen im vorgesehenen Fenster.
Einmal wurde beim Schreiben ein Buchstabe falsch erkannt, als
später Verwerfen gefordert war. Deshalb stehen 164 von 165
richtig erkannten Buchstaben neben 36 richtigen Aufträgen.

Die Vergleichsarme sehen dieselben Impulse. Werden die Plätze
beim leeren Bild gelöscht, bleiben im großen Lauf nur die zwölf
Stilleaufträge richtig. Auch beim Vertauschen der beiden
Richtungen bleiben zwölf Treffer. In der ersten Millionenmessung
ergeben sich 60 und 62 Treffer. Der betrachtete Zusatzspeicher
hat damit eine messbare Funktion. Die Rezeptorwerte in der
Tabelle sprechen gegen eine Überlegenheit des großen Rings in
diesem Versuch. Zwischen den Größen wechseln zudem Folgen und
Startwerte. Ein Skalierungseffekt lässt sich so nicht bestimmen.

## 3. Lernregulation bei neuer Schrift

Beim ersten Wechsel zur proportionalen Schrift wurden lediglich
422 von 990 Buchstaben und 120 von 180 Hinweisen korrekt erkannt.
Die Monospace-Schrift und die proportionale Schrift unterscheiden
sich auch in der gewählten Größe. Der [Zusatzversuch](ADAPT.md)
lernte mit 272 weiteren Einzelbildern, acht je sichtbarem Zeichen
und 40 leeren Bildern. Nur die Lehrphase weiß, welche Klassen
sie zeigt. Beide Spalten der folgenden Tabelle beruhen auf
denselben 60 neuen Folgen mit einer Million Zellen und je 180
Aufträgen. Der Vergleich mit den ursprünglichen Gewichten wurde
auf genau diesen neuen Impulsen nachgerechnet.

| Umgang mit dem ersten Lernzustand | Alte Schrift | Neue Schrift | Gesamt |
| --- | ---: | ---: | ---: |
| Unverändert | 173 | 43 | 216/360 |
| Gewichte und inverse Matrix weitergeführt | 175 | 146 | 321/360 |
| Gewichte behalten, inverse Matrix zurückgesetzt | 62 | 170 | 232/360 |
| Nur visuelle Beispiele der zweiten Schrift | 61 | 166 | 227/360 |
| Direkte Rezeptoren, beide Zustände weitergeführt | 179 | 167 | 346/360 |

Die erhaltene Matrix verbesserte die Gesamtquote gegenüber
dem Zurücksetzen um 24,72 Prozentpunkte. Das gepaarte
95-%-Intervall reicht von 21,39 bis 28,06 Punkten. In der neuen
Schrift kostete diese Wahl 24 richtige Aufgaben, in der alten
erhielt sie 113 zusätzliche. Die alte Schrift wurde gegenüber
dem ursprünglichen Leser um zwei Aufgaben besser, mit einem
Intervall von −1,11 bis +3,33 Prozentpunkten. Ein Verlust von
exakt null ist daraus nicht ableitbar.

Die neue Lernphase bekam keine alten Bilder. Sie nutzte eine
gemeinsame Matrix der Größe 257 × 257 für alle Ausgänge eines
Lesers. Die getrennte Gesamtrechnung über beide Lehrphasen
ergab eine maximale Abweichung von 3,27 × 10⁻¹⁵ oder weniger
vor der Rundung. Das ist eine Kontrolle der Rechenmethode.
Die beschriebene Form der Lernregulation ist algorithmisch und
benötigt Informationen über mehrere Eingänge gleichzeitig.

## 4. Spezialisten und aktive Kamera

Die [erste Messung mit Schriftwechsel](FOCUS.md) umfasst 360
Aufgaben. Die erste Kamera zeigte 10 260 Bilder. In 82 Fällen
widersprachen sich der gemeinsame und der über die Schriftwahl
aktivierte Leser. Der Schriftwähler traf bei 1 134 von 1 170
sichtbaren Zeichen der ersten und 1 066 von 1 170 der zweiten
Schrift die richtige Wahl. Die korrekte Schriftwahl allein
garantiert noch keine korrekte Zeichenerkennung.

| Variante | Alte Schrift | Neue Schrift | Alle |
| --- | ---: | ---: | ---: |
| Gemeinsamer Leser | 175 | 156 | 331 |
| Spezialisten ohne zweiten Blick | 168 | 150 | 318 |
| Widerspruch, neue Zentrierung | 177 | 170 | 347 |
| Gleiche Stellen, unveränderte Position | 176 | 171 | 347 |
| Zufällige Stellen, neue Zentrierung | 162 | 148 | 310 |
| Direkte Rezeptoren ohne zweiten Blick | 180 | 164 | 344 |

### Drei weitere Durchläufe

Die [Wiederholungen](REPLICATION.md) testen dieselben Gewichte an
180 weiteren verschiedenen Folgen. Die ersten 60 Folgen sind hier
ausgeschlossen. Es gab 30 780 Hauptbilder. Alle Ringe dieses
Teilversuchs haben je 100 000 Zellen. Die Zahl der Zusatzbilder
steht für die Nutzung der zweiten Kamera. Der zweite Ring erhält
ausschließlich diese Bilder und läuft in seiner eigenen Zeit.
Der Vergleich berücksichtigt keine Kosten der Ausführung von
mehreren Projektionen oder des Bereithaltens des zweiten Rings.

| Variante | Lauf 1 | Lauf 2 | Lauf 3 | Alle von 1 080 | Zusatzbilder | Differenz aktiv minus Variante in Prozentpunkten mit 95-%-Intervall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Widerspruch und Zentrierung | 349 | 348 | 349 | **1 046** | 271 | Bezugswert |
| Widerspruch ohne Zentrierung | 343 | 351 | 345 | 1 039 | 271 | +0,65 [−0,28 bis +1,57] |
| Zufall und Zentrierung | 319 | 308 | 316 | 943 | 271 | +9,54 [+8,06 bis +11,11] |
| Spezialisten ohne Nachschauen | 322 | 316 | 323 | 961 | 0 | +7,87 [+6,48 bis +9,45] |
| Gemeinsamer Leser | 320 | 325 | 329 | 974 | 0 | +6,67 [+5,00 bis +8,43] |
| Gemeinsamer Leser mit Abstandsschwelle | 339 | 342 | 351 | 1 032 | 263 | +1,30 [−0,19 bis +2,78] |
| Direkte Rezeptoren ohne Nachschauen | 332 | 349 | 341 | 1 022 | 0 | +2,22 [+0,37 bis +3,98] |
| Direkte Rezeptoren mit Abstandsschwelle | 340 | 349 | 349 | 1 038 | 247 | +0,74 [−1,11 bis +2,59] |

Beim aktiven Verfahren waren 346 von 360 Vorwärtsaufträgen,
340 von 360 Rückwärtsaufträgen und alle 360 Stilleaufträge
korrekt. In 150 von 180 Fällen stimmten alle sechs Antworten
zur selben Folge. Die direkte Rezeptorvariante mit einfacher
Schwelle erreichte ebenfalls 150. Gegenüber beiden einfachen Schwellen und
gegenüber der reinen Wiederholung umfassen die Intervalle null.

Für die gepaarten Bootstrap-Intervalle wurden 2 000 Mal ganze
Folgen mit allen zugehörigen Aufgaben gezogen, in den drei
Wiederholungen jeweils innerhalb eines Durchlaufs. Das erfasst
die Streuung über diese Folgen unter den vorliegenden Bedingungen.
Abhängigkeiten durch den fortlaufenden Zustand, andere
Lernstichproben und unbekannte Umgebungen können weitere
Streuung verursachen. Die Intervalle sind deskriptiv und
nicht für mehrere Vergleiche korrigiert.

**Entscheidung für die weitere Forschung.** Gezieltes
Nachschauen bei unsicherer Wahrnehmung hat sich in dieser
Aufgabe bewährt. Die aufwendige Aufteilung der Arbeit allein
verschlechterte die Quote. Die einfache Abstandsschwelle
sollte bei einem Transfer auf mehr als ein Zeichen pro
Bild als Vergleich erhalten bleiben. Die Kamera kann bisher
nur einen hellen Bereich vor schwarzem Hintergrund verschieben.
Weder ein frei gewählter Blickpunkt in einer Szene noch die
Erkennung von Wörtern in einer Textzeile wurde hier gezeigt.

## 5. Was sich formal und technisch prüfen ließ

Im Nachbarprojekt enthält
`research/lean/Research/Model/WorkingMemory.lean` 14 geprüfte
Aussagen. Acht fehlerfrei geschriebene Einträge lassen sich
bei korrekter Freigabe binnen acht Ausgabeschritten in beiden
Richtungen abrufen. Unbeschränkte fehlerfreie Wiedergabe aller
achtstelligen Folgen aus 26 Zeichen ohne weitere Information
würde mindestens 38 Bit zugänglichen Zustand benötigen. Die
gemessenen Aufgaben belegen keine vollständige Abdeckung aller
möglichen Wörter.

Ein Vorsprung von 129 ganzzahligen Einheiten gegen alle anderen
Buchstaben genügt im Modell für bis zu 32 Aktualisierungen mit
Faktor 63/64 und Rundung gegen null. Im ersten Millionentest
erfüllten alle 660 abgerufenen Plätze die Bedingung, im
Großversuch alle 110. In der zunächst unbekannten Schrift
erfüllten sie nur 400 von 450 abgerufenen Plätzen. Durch
fehlgedeutete Hinweise wurden manche Plätze bis zu 58
Fenster alt. Die getrennte Rechnung mit und ohne Zerfall
ergab in allen fünf Einkameramessungen identische
Entscheidungen. Diese Aufgabe erfordert folglich keine genaue
Wahl dieses Zerfallsfaktors. Ein falscher Sieger kann ebenfalls
stabil bleiben.

Die Bildprüfsummen, Zellenzahl, Zeitfenster und Impulssummen
wurden geprüft. Eine unabhängige Python-Auswertung reproduzierte
alle nativen Entscheidungen der Hauptläufe, einschließlich der
Anforderungen der zweiten Kamera. In einer Kontrolle über 34
Bilder an 100 000 Zellen blieben die ursprünglichen Messwerte
abgesehen von Zeitaufwand und die gespeicherten Kernzustände
identisch. Das Fortsetzen nach Prozesswechsel vor dem Hinweis
und mitten in der Ausgabe lieferte dieselben Ausgaben und
bytegleiche Endstände. Das gilt für die Einkameravariante.
Die Variante mit zwei Ringen unterstützt keinen Neustart aus
einem gespeicherten Zwischenstand.

Die [Demo](README.md) zeigt auch Fehler ohne nachträgliche
Wortkorrektur. Bei Startwert 985, 100 000 Zellen je Ring und
der vollständigen Auftragsfolge für ECHO in der zweiten Schrift
lautete die Rückwärtsantwort mit zweiter Kamera DHCE. Erwartet
war OHCE. Eine solche Abweichung kann die diskrete
Ordnungslogik allein nicht verhindern.

Die Messungen belegen ein begrenztes Zusammenspiel aus
Wahrnehmung, veränderlicher Lernbereitschaft, zeitweiliger
Speicherung, Auftragswahl und serieller Ausgabe. Die Regeln
für Reihenfolge und Kapazität sind konstruiert. Freie Sprache,
allgemeines Aufgabenverständnis und Konkurrenzfähigkeit mit
heutigen Sprachmodellen wurden hier nicht geprüft.
