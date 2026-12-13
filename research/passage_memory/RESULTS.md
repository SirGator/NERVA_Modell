# Deutsche Sachfragen · Messung vom 12. Dezember 2026

## Ein gegebener Text und eine freie Frage

Auf allen 2 204 offiziellen Testfragen von
[GermanQuAD](https://aclanthology.org/2021.mrqa-1.4/) erreicht der eigene
Leser 42,64 Wort-F1. Ein zusätzlicher eingefrorener
[MiniLM-Encoder](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2)
erhöht den Wert um 11,83 Punkte. Das paarweise 95-Prozent-Intervall
über 233 Artikelschlüssel reicht von 9,96 bis 13,65 Punkten. Es
erfasst die Streuung der Texte bei festem Training. Pro Verfahren
gab es einen Trainingslauf.

| Auswahl | Wort-F1 | Exakt normalisiert in % | Wortgetreu in % |
|---|---:|---:|---:|
| Erste sechs Einheiten | 2,41 | 0,00 | 0,00 |
| Satz nach Wortüberschneidung | 18,33 | 2,63 | 1,36 |
| Eigene Merkmale, nur ein Wort | 19,02 | 11,93 | 11,34 |
| Eigene Merkmale, ohne Fortsetzung | 40,35 | 23,46 | 21,05 |
| Eigene Merkmale, vollständig | 42,64 | 26,32 | 23,59 |
| Mit MiniLM, nur ein Wort | 25,36 | 15,70 | 14,93 |
| Mit MiniLM, ohne Fortsetzung | 51,94 | 35,07 | 30,76 |
| Mit MiniLM, vollständig | **54,46** | **37,21** | **33,48** |

Die Auswahl verwendet immer alle Fragen ohne Enthaltung.
Der Wort-F1 bewertet die Übereinstimmung der Antwortwörter auf
einer Skala von 0 bis 100. Pro Maß gilt die beste verfügbare
Referenz. Alle 6 536 Referenztexte waren an den angegebenen
Zeichenpositionen vorhanden. Die 474 Testpassagen enthielten keine
exakte Kopie einer Trainingspassage. Modellwahl auf 977 Fragen,
Training auf 10 541. Der eigene Leser hat 364 613 trainierte
Parameter und wurde nach Epoche 8 ausgewählt. Der zweite Leser hat
389 189 trainierte Parameter und wurde nach Epoche 6 ausgewählt.
Der externe Encoder kommt bei ihm hinzu. Sein Vorwissen ist unbekannt.

Als Größenordnung berichten [Möller et al., Tabelle 4](https://aclanthology.org/2021.mrqa-1.4.pdf#page=6)
für GELECTRA-base-GermanQuAD 78,2 und für GELECTRA-large-GermanQuAD
88,1 F1. Das sind veröffentlichte Vergleichswerte mit anderem
Training und möglicherweise abweichender Auswertungssoftware.
Die Lücke ist auch gegenüber diesen älteren Spezialmodellen groß.

### Wie wichtig ist die Frage?

Bei 2 148 Fällen ließ sich die Frage mit einer anderen aus derselben
Passage vertauschen. Mit eigenen Merkmalen fällt F1 von 42,64 auf
7,28, mit MiniLM von 54,29 auf 7,12. Beim zweiten Leser änderte
sich der Wortlaut 2 050 Mal. Dies zeigt, dass die Frage einen
starken Einfluss auf die Auswahl hat.

Der vorab auf den Entwicklungsartikeln festgelegte Median des Abstands
zur zweitbesten Stelle trennt unterschiedlich schwierige Fälle.

| Leser | Abstand ab | Fälle darüber oder gleich | F1 | Fälle darunter | F1 |
|---|---:|---:|---:|---:|---:|
| Eigene Merkmale | 0,502 | 1 097 | 49,37 | 1 107 | 35,97 |
| Mit MiniLM | 0,600 | 1 079 | 63,59 | 1 125 | 45,70 |

Die Schwellen sind für die Anzeige gerundet. Ein kleiner Abstand
kann schon durch einen optionalen Artikel entstehen. Der Abstand
ist keine Wahrscheinlichkeit für eine richtige Antwort.

### Direkte Gegenprobe mit demselben Text

Eine [vorher festgelegte Stichprobe](COMPARISON.md) enthält 48
Fragen aus 48 verschiedenen Artikeln. Die beiden Leser wurden
auf dem Trainingsanteil dieser Aufgabenart unterrichtet.
Qwen2.5-Coder 7B in Q4_K_M erhielt den gleichen Text mit einer
Kopieranweisung. Alle Antworten endeten regulär. Die Auswertung
übernahm die Antworten unverändert.

| Leser | F1 | Exakt normalisiert | Wortgetreu |
|---|---:|---:|---:|
| Eigene Merkmale | 36,48 | 8/48 | 6/48 |
| Mit MiniLM | 60,90 | 16/48 | 13/48 |
| Qwen2.5-Coder 7B | 74,80 | 20/48 | 15/48 |

Die Differenz mit MiniLM gegenüber Qwen beträgt −13,89 Punkte.
Das gepaarte 95-Prozent-Intervall reicht von −26,73 bis −1,44.
Die Stichprobe gewichtet Artikel anders als der vollständige Test.
Qwen diente nur zum Vergleich. Seine Antworten flossen in keinen
Lernschritt ein. Dieser kleine Test trägt keine Aussage über die
gesamte heutige Modellklasse.

## Fehlt ein Beleg und stammt die Ausgabe aus der richtigen Zeile?

In [Integreat QA](https://huggingface.co/datasets/digitalfabrik/integreat-qa)
haben 530 der 666 deutschen Fragen mindestens einen manuell
markierten Satz. Bei 136 gibt es keinen. Die modellgenerierten
Fragen und die dokumentierte menschliche Annotation beschreiben
[Kleinle, Prange und Friedrich](https://aclanthology.org/2024.konvens-main.25/).
Wir prüfen fünf getrennte Gruppen nach dem [Vorabplan](EVIDENCE.md).
Ein Fall trägt nur zu dem Test bei, in dessen Training weder seine
Seite noch derselbe Text oder dieselbe bereinigte Frage vorkommt.
Die folgenden Ergebnisse betreffen jeweils die nicht zum Training
verwendeten Gruppen. Die Demo lernt anschließend aus allen Fällen.

| Merkmale der Belegprüfung | Mit Beleg erkannt | Ohne Beleg erkannt | Mittel beider Raten in % | ROC-AUC |
|---|---:|---:|---:|---:|
| Immer ausgeben | 530 | 0 | 50,00 | 0,500 |
| Abstand der Stellen | 190 | 83 | 48,44 | 0,489 |
| Aktivierung und Abstand | 359 | 88 | 66,22 | 0,740 |
| Wortformen und Längen | 336 | 97 | 67,36 | 0,749 |
| Vektorähnlichkeit | 393 | 100 | 73,84 | 0,821 |
| Alle zusammen | 415 | 104 | **77,39** | **0,839** |

In der [Anschlussprüfung](LOCATION.md) mussten zusätzlich alle
berührten Zeilen der gewählten Stelle in der menschlichen Markierung
liegen. Das traf mit Belegprüfung auf 274 von 447 Ausgaben zu
(61,30 Prozent). Von diesen 447 Ausgaben gingen 75 über mehrere
Zeilen. 141 Ausgaben verfehlten die markierten Sätze trotz vorhandener
Belege, 32 hatten überhaupt keinen Beleg. 115 mögliche Antworten
wurden unterdrückt.

| Ausgang | Ohne Prüfung | Mit allen Merkmalen |
|---|---:|---:|
| Fundstelle vollständig in markierten Zeilen | 334 | 274 |
| Korrekte Enthaltung | 0 | 104 |
| Summe von 666 | 334 | 378 |

Die Prüfung kostet 60 belegte Fundstellen und vermeidet 104
unbelegte Ausgaben. Die Summe steigt von 50,15 auf 56,76 Prozent,
um 6,61 Punkte. Das gepaarte Intervall über 401 Seitengruppen
reicht von 2,63 bis 10,47 Punkten. Eine passende Zeile garantiert
weder genaue Antwortgrenzen noch eine vollständige Antwort.

## Was ist an der Berechnung gesichert?

In beiden Hauptläufen stimmten 4 408 von 4 408 Entscheidungen der
NERVA-Zellen mit der vollständigen Suche in doppelter Genauigkeit
überein. Einschließlich Kontrollen waren es 13 223 von 13 224.
In der Kontrolle ohne Fortsetzung mit MiniLM bei ID 36433 liegen
zwei Vorschläge rund 8,02 · 10⁻⁸ auseinander. In einfacher Genauigkeit
ergab sich ein Gleichstand, den der frühere Anfang gewann. Beide
Ergebnisse blieben unverändert im Bericht. Die 666 zusätzlichen
Entscheidungen stimmten alle mit der Kontrollrechnung überein.

Die erneute Ausführung mit separat gebautem Programm reproduzierte
alle 13 224 nativen Entscheidungen mit Wert und Abstand sowie 2 664
Belegwerte. Die 14 Lean-Sätze in `Research.Model.PassageMemory`
betreffen die rationale Auswahl unter gemeinsamen monotonen
Fortsetzungen. Unabhängig davon bleibt offen, wie gute Impulse der
gelernte Leser erzeugt. [Anleitung zur Wiederholung](REPRODUCE.md)
