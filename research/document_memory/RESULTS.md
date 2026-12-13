# Auswahl einer Quelle aus 3 254 Absätzen

Messung vom 12. Dezember 2026 · [Vorabplan](PLAN.md) ·
[Versuchsablauf](REPRODUCE.md)

**Die Quellenprüfung verbessert die Antwortauswahl.** Auf 1 190
deutschen XQuAD-Fragen gewinnt sie gegenüber der reinen Kombination
der vier Suchlisten 2,14 Wort-F1-Punkte. Gegenüber dem ersten Treffer
einer BM25-Wortsuche liegt der Gewinn bei 3,93 Punkten. In allen
drei Fällen liest derselbe trainierte Leser mit dem eingefrorenen
[MiniLM-Encoder](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2)
die ausgewählte Quelle. Der größte verbleibende Fehler liegt beim
Entnehmen einer passenden Antwort aus einem gegebenen Text.

### Welche Aufgabe wurde geprüft?

Die Fragen gehören zu [XQuAD](https://github.com/google-deepmind/xquad/tree/7d30520c717524000f0d9d2f9c10a069acd9d285)
und [GermanQuAD](https://aclanthology.org/2021.mrqa-1.4/).
Beide Datensätze liefern ursprünglich den passenden Text mit.
Für diesen Versuch liegen alle 2 540 deutschen Lern- und
Entwicklungsabsätze, alle 474 GermanQuAD-Testabsätze und 240
deutsche XQuAD-Absätze in derselben Sammlung. Eingabe zur Suche ist
allein die Frage. Es gibt keine Enthaltungen. Der Leser darf eine
beliebig lange zusammenhängende Stelle des geöffneten Absatzes
ausgeben. Die Verweise auf die ermittelte Quelle werden geprüft.

Der [frühere Leser](../passage_memory/RESULTS.md) und die Textvektoren
bleiben fest. 1 024 zufällig gewählte GermanQuAD-Lernfragen lieferten
je eine zugeordnete Quelle und sieben konkurrierende Quellen. Die
neue Prüfung verwendet 14 Messgrößen mit drei Schwellen pro Größe
sowie einen konstanten Eingang. Die 43 effektiven Gewichte entstehen
durch lokale Korrekturen an zwei NERVA-Ausgängen mit vorgegebener
Klassenzuordnung. Bei anderen Texten kann trotz negativer Zuordnung
eine richtige Antwort vorkommen.

Auf den 977 Entwicklungsfragen ergaben die acht vorab festgelegten
maximalen Abzüge in aufsteigender Reihenfolge 41,03, 41,69, 41,77,
41,96, 42,44, 42,52, 42,62 und 42,70 Wort-F1. Für beide Tests wurde
anschließend 4 096 als Obergrenze des Abzugs festgeschrieben.
Diese Auswahl am Rand des untersuchten Bereichs begründet kein
allgemeines Optimum.

## Antworten und Quellen

Alle Werte auf einer Skala von 0 bis 100. Wort-F1 misst die
Übereinstimmung der Antwortwörter mit der jeweils besten Referenz.
„Exakt“ verwendet die [Normalisierung](../passage_memory/measure.py)
des bisherigen Versuchs, „Wörtlich“ den unveränderten Text. „Quelle“
bezeichnet den Anteil der Fälle, in denen der gewählte Absatz exakt
der ursprünglichen Quelle entspricht. „Unter acht“ misst die
Verfügbarkeit dieser Quelle vor dem detaillierten Lesen.

### XQuAD Deutsch · 1 190 Fragen und 1 190 Referenzen

| Verfahren | Wort-F1 | Exakt | Wörtlich | Quelle | Unter acht |
|---|---:|---:|---:|---:|---:|
| BM25, Leser nur mit eigenen Merkmalen | 30,81 | 16,81 | 16,39 | 79,92 | 92,69 |
| BM25 | 37,93 | 22,52 | 21,43 | 79,92 | 92,69 |
| Zeichenfolgen | 38,46 | 22,35 | 21,34 | 83,03 | 96,72 |
| Mittlerer Textvektor | 27,59 | 16,05 | 15,13 | 58,32 | 82,27 |
| Bestes Vektorfenster | 29,82 | 17,06 | 16,13 | 61,76 | 85,13 |
| Kombinierte Ränge | 39,71 | 23,36 | 22,18 | 83,45 | 97,65 |
| **Mit Quellenprüfung** | **41,86** | **24,71** | **23,61** | **87,31** | 97,65 |
| Quelle vorgegeben | 46,70 | 27,73 | 26,55 | 100,00 | – |

### GermanQuAD · 2 204 Fragen und 6 536 Referenzen

| Verfahren | Wort-F1 | Exakt | Wörtlich | Quelle | Unter acht |
|---|---:|---:|---:|---:|---:|
| BM25, Leser nur mit eigenen Merkmalen | 31,51 | 18,42 | 16,74 | 66,24 | 89,66 |
| BM25 | 39,27 | 25,82 | 23,37 | 66,24 | 89,66 |
| Zeichenfolgen | 33,01 | 21,10 | 18,87 | 54,54 | 91,38 |
| Mittlerer Textvektor | 32,31 | 20,05 | 18,19 | 54,81 | 86,07 |
| Bestes Vektorfenster | 36,83 | 23,59 | 21,46 | 63,16 | 90,25 |
| Kombinierte Ränge | 43,09 | 28,18 | 25,45 | 75,09 | 97,64 |
| **Mit Quellenprüfung** | **46,66** | **31,08** | **28,09** | **81,90** | 97,64 |
| Quelle vorgegeben | 54,46 | 37,21 | 33,48 | 100,00 | – |

Die vorgegebene Quelle dient der Einordnung des Lesers. Sie ist
keine mathematische Obergrenze. Ein anderer Absatz kann ebenfalls
eine richtige oder kürzere Antwort liefern. Die 3 394 Fragen
enthalten innerhalb der jeweiligen Teile einige Wiederholungen.
Nach Groß- und Kleinschreibung und Leerraum vereinheitlicht, gibt
es 1 181 unterschiedliche XQuAD-Fragen und 2 203 unterschiedliche
GermanQuAD-Testfragen. Über die vier Datenteile hinweg fanden sich
keine identischen Absätze und keine identischen so vereinheitlichten
Fragen. Inhaltliche Überschneidungen und das Vorwissen des externen
Sprachencoders sind weiterhin möglich.

### Wie stabil sind die Differenzen?

Paarweise Differenzen mit 2 000 Ziehungen ganzer Artikel mit
Zurücklegen. Die Tabelle gibt die Perzentile 2,5 und 97,5 an.
XQuAD hat 48 Artikelschlüssel, GermanQuAD 233. Die Intervalle
beschreiben die Streuung bei unverändertem Modell und Index.
Die Leser wurden je einmal trainiert. Die Differenzen beruhen
auf den ungerundeten Messwerten.

| Datensatz und Vergleich | F1-Gewinn | 95-Prozent-Intervall | Besser | Schlechter |
|---|---:|---:|---:|---:|
| XQuAD gegen BM25 | +3,93 | 2,39 bis 5,55 | 97 | 28 |
| XQuAD gegen kombinierte Ränge | +2,14 | 1,18 bis 3,18 | 43 | 16 |
| GermanQuAD gegen BM25 | +7,39 | 5,89 bis 8,87 | 354 | 126 |
| GermanQuAD gegen kombinierte Ränge | +3,57 | 2,63 bis 4,44 | 153 | 49 |

Vertauscht man die Fragen innerhalb derselben ursprünglichen
Quelle und bewertet weiterhin an der alten Antwort, sinkt der
Wort-F1 bei 1 187 XQuAD-Fragen von 41,94 auf 4,91 und bei 2 148
GermanQuAD-Fragen von 46,43 auf 5,92. Die restlichen Fragen
hatten keine verschiedene Partnerfrage zu derselben Passage.
Der Test belegt eine starke Abhängigkeit von der Frage.

## Wie oft muss der Leser aktiv werden?

| Größe | XQuAD | GermanQuAD |
|---|---:|---:|
| Vollständig gelesene Absätze bei frühem Stopp | 3 476 | 5 880 |
| Absätze im Kontrolllauf mit jeweils acht Kandidaten | 9 520 | 17 632 |
| Gelesen je Frage | 2,92 | 2,67 |
| Ersparnis gegenüber acht Lesevorgängen | 63,49 % | 66,65 % |
| Entscheidung nach einem gelesenen Absatz | 701 | 1 299 |
| Modellwahl über alle 3 254 Quellen abgesichert | 958 | 1 886 |
| Abbruch nur wegen der Lesegrenze | 232 | 318 |
| Wort-F1 bei abgesicherter Modellwahl | 44,80 | 49,28 |
| Wort-F1 bei Abbruch wegen der Grenze | 29,70 | 31,12 |

Der Vergleichslauf öffnete alle acht Kandidaten erneut. Bei allen
3 394 Fragen stimmten jede tatsächlich gelesene Antwort mit ihren
Potenzialen, der früheste zulässige Stopp innerhalb des Limits und
der gewählte Sieger überein. Das spart 65,54 Prozent der detaillierten
Lesevorgänge gegenüber acht festen Lesevorgängen. Die reine BM25-Suche
liest dagegen nur einen vollständigen Text. Erschließung, Index,
Suchlauf über alle Absätze, Merkmalsvergleiche und Kontrollläufe
sind in dieser Einsparung nicht eingerechnet. Eine entsprechende
Reduktion der gesamten Laufzeit ist damit nicht belegt.

Die Fälle, in denen die Schranke schon reicht, sind tendenziell
leichter. Auch unter ihnen bleibt die Zahl falscher Antworten
erheblich. Der Unterschied der beiden letzten Zeilen ist deshalb
kein Nachweis, dass ein früherer Stopp bessere Antworten verursacht.

## Zusatzversuch nach Sichtung der Ergebnisse

Für 550 Fragen blieb die Modellwahl über die ganze Sammlung offen.
Die [Fortsetzung](FOLLOWUP.md) verwendet dieselben Gewichte und
denselben Index. Sie berechnet auch für schwächere Kandidaten
eine günstige Schätzung aus bereits erkennbaren Wortmerkmalen.

| Zusätzliche Arbeit ab Rang neun | XQuAD | GermanQuAD |
|---|---:|---:|
| Auf Wortmerkmale geprüfte weitere Absätze | 338 823 | 381 729 |
| Davon vollständig gelesen | 1 | 24 |
| Zusätzliche Kontrollen ausgelassener Absätze | 232 | 318 |
| Andere Quelle und andere Antwort | 0 | 5 |
| Besserer Wort-F1 | 0 | 1 |
| Schlechterer Wort-F1 | 0 | 0 |
| Wort-F1 nach Fortsetzung | 41,86 | 46,70 |

Bei GermanQuAD stammten die neuen Antworten aus den Suchrängen
9, 11, 9, 17 und 12. Der mittlere Gewinn beträgt 0,037 Punkte,
mit einem deskriptiven Intervall von 0 bis 0,115. Fünf neue
Sieger und nur ein messbarer Gewinn rechtfertigen im Standardbetrieb
keine 720 552 zusätzlichen Merkmalsprüfungen. Für überprüfbare
Einzelfälle bleibt die Fortsetzung mit `--vollstaendig` verfügbar.

### Überprüfung der Schranken

Der [native Prüfer](../examples/fast_memory/evidence.rs) vergleicht
die Potenzialdifferenz mit der Summe der beteiligten Gewichte.
Ab einer Abweichung größer als 0,0001 bricht die Messung ab.
Die [Schätzung](extend.py) rundet jeden Beitrag in Einheiten von
2⁻²⁰ nach oben und berücksichtigt 128 dieser Einheiten als
Spielraum. Die unbekannten Beiträge erhalten jeweils den höchsten
Wert, den ihre drei geordneten Schwellen gemeinsam liefern können.
Keine Überschreitung der so bestimmten Grenze trat bei den 27 152
Kontrollwerten, den 25 zusätzlich vollständig gelesenen Absätzen oder
den 550 gezielten Kontrollen ausgelassener Absätze auf.

Als weitere [Gegenprobe](audit.py) wurden alle fünf geänderten
Entscheidungen und die beiden Fragen mit dem jeweils größten
verbleibenden Wertabstand separat geprüft. Der Leser bewertete zu
jeder dieser sieben Fragen alle 3 254 Texte in der Reihenfolge
der Textprüfsummen. Bei 22 778 vollständigen Lesevorgängen stimmten
alle sieben ausgewählten Quellen, Zitate und Werte mit der Fortsetzung
überein. Das ist eine gezielte Prüfung besonders interessanter
Fälle. Sie ist keine Zufallsstichprobe.

Im Schwesterprojekt NERVA_Math formalisiert das Modul
`Research.Model.DocumentMemory` die sichere Stoppschwelle, die
Grenze fester Lesezahlen und die Prüfung einzelner Kandidaten.
16 Sätze sind in Lean geprüft. Das Modell setzt feststehende
Bewertungen und für die Zusatzprüfung einen eingehaltenen
Fehlerspielraum voraus. Die formalen Aussagen und die empirischen
Kontrollen der Gleitkommarechnung haben unterschiedliche Reichweiten.

## Direkter Vergleich mit einem lokalen Sprachmodell

Für den [ergänzenden Vergleich](COMPARISON.md) erhielten beide
Leser denselben von NERVA gefundenen Text. Die 48 Fragen stammen
aus 48 unterschiedlichen GermanQuAD-Artikeln und wurden bereits
beim [ersten Versuch](../passage_memory/COMPARISON.md) festgelegt.
Sie werden anders gewichtet als die 2 204 Fragen im Hauptversuch.
Als Gegenüber dient das vorhandene lokale
[Qwen2.5-Coder 7B](https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct)
in der Quantisierung Q4_K_M unter Ollama 0.40.21.

| Quelle | Leser | Wort-F1 | Exakt | Wörtlich wie Referenz | Wörtlich im Text |
|---|---|---:|---:|---:|---:|
| Von NERVA gewählt | NERVA mit MiniLM | 55,70 | 31,25 | 25,00 | 48 von 48 |
| Von NERVA gewählt | Qwen2.5-Coder 7B | 67,96 | 35,42 | 25,00 | 28 von 48 |
| Ursprünglich vorgegeben | NERVA mit MiniLM | 60,90 | 33,33 | 27,08 | 48 von 48 |
| Ursprünglich vorgegeben | Qwen2.5-Coder 7B | 74,80 | 41,67 | 31,25 | 30 von 48 |

Die beiden letzten Reihen stammen aus dem
[früheren Messlauf](../passage_memory/RESULTS.md). Auf den
gewählten Texten lag der NERVA-Leser bei 14 Fragen vorn, bei
20 dahinter und bei 14 gleichauf. Sein mittlerer Rückstand
betrug 12,27 Punkte. Das Intervall der Differenz NERVA minus
Qwen aus 2 000 Ziehungen reicht von −24,79 bis +0,39. Diese
Stichprobe belegt weder Gleichwertigkeit noch einen sicheren
Leistungsabstand für neue Artikel.

„Wörtlich wie Referenz“ verlangt Übereinstimmung mit einer
vorgegebenen Lösung. „Wörtlich im Text“ verlangt lediglich,
dass die vollständige Ausgabe eine unveränderte zusammenhängende
Stelle der aktuellen Quelle ist. NERVA erfüllt dies durch die
Art der Ausgabe. Bei Qwen verfehlten 20 vollständige Antworten
dieses Ausgabeformat trotz ausdrücklicher Anweisung.
Eine andere Formulierung kann inhaltlich richtig sein. Umgekehrt
kann ein exaktes Zitat die Frage verfehlen.

## Schluss für die nächste Untersuchung

Mit der vorgegebenen Quelle verbessert sich der gemessene Wort-F1
um 4,84 beziehungsweise 7,80 Punkte gegenüber der aktiven Suche.
Auch dann bleibt er bei 46,70 beziehungsweise 54,46. Für weitere
Fortschritte ist die Entnahme der Antwort aus einem bekannten Text
ein besonders gut messbarer Ansatzpunkt. Die Aufgabe erfordert
weder frei formulierte Erklärungen noch das Zusammenführen mehrerer
Quellen. Aussagen über allgemeine KI-Fähigkeiten oder die
Leistungsfähigkeit des großen NERVA-Netzes lassen sich aus diesen
Werten nicht ableiten.
