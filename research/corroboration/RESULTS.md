# Was eine Rückfrage ändert und wo Speicher fehlt

[Versuchsübersicht](README.md) · [Nachrechnung](REPRODUCE.md)

Das wichtigste Ergebnis verbindet zwei verschiedene Grenzen.
Zusätzliche Beobachtungen trennen zunächst ununterscheidbare
Lehrfehler und Ausnahmen. Anschließend entscheidet die Belegung der
späten Stufe mit darüber, wie viele neue Kombinationen dieselbe
Schaltung behalten kann. Beide Effekte sind an einer kleinen,
vorgegebenen Hierarchie gemessen.

## Berichtigungen nach weiterem Unterricht

[Versuchsplan](PRESSURE.md) · [Simulation](pressure.py) ·
[Vergleich mit der Ausgangsschaltung](WRITEBACK.md)

In jeder der 32 zufälligen Aufgaben gibt es zwei Welten mit
demselben ersten Unterricht und entgegengesetzter Gültigkeit
der 16 strittigen Reize. Nach der Berichtigung erhält jede Welt
128 weitere, bisher ungeübte Kombinationen. Genau 64 weichen
zufällig von der früheren Regel ab. Die beiden Welten eines Loses
haben identische neue Ziele. Alle neuen Ablesungen beider Seiten
wurden auf Gleichheit geprüft. Für die Zählung neuer Fälle genügt
deshalb eine Seite je Los. Es gibt 4 096 solche Fälle.

| Zellen der späten Stufe | Davon verfügbar | Kontakte der Hierarchie | Nach 64 neuen Lektionen auf diesen 64 | Auf den übrigen 64 | Nach allen 128 auf den neuen Fällen |
|---:|---:|---:|---:|---:|---:|
| 128 | 128 | 5 248 | 69,82 % | 49,02 % | 2 686 / 4 096 |
| 192 | 192 | 7 552 | 100 % | 49,02 % | 3 487 / 4 096 |
| 256 | 128 | 9 856 | 69,82 % | 49,02 % | 2 686 / 4 096 |
| 256 | 256 | 9 856 | 100 % | 49,02 % | 4 096 / 4 096 |

Bei 256 Zellen und gleicher physischer Vernetzung steigt der
Abruf durch Freigabe der restlichen Plätze um **34,42 Prozentpunkte**.
Das gepaarte 95-Prozent-Intervall über die 32 Lose reicht von 33,01
bis 35,96 Punkten. Die Richtung ist in allen 32 Losen gleich.
Der kleine und der gesperrte Zweig stimmen in den abgelesenen
Zuständen beider Zeitpunkte vollständig überein. Alle Varianten
behalten nach den 128 Darbietungen alle 8 192 alten Entscheidungen
beider Welten. 8 133 davon sind richtig. Die 59 alten Fehler
bleiben ebenfalls bestehen.

Die ursprüngliche Fassung der Kontrolle scheiterte an der
Gleichheit der Zelladressen. Bei freier Wahl benutzte die größere
Stufe zuerst die zusätzlichen Plätze mit höherem Rang. Wir haben
deren Priorität hinter die ursprünglichen Adressen gelegt und neu
gerechnet. Die Tests verlangen vorab dieselben inneren Gewichte,
aktiven Zellen und sechs Ausgangspotenziale pro Reiz im ersten und
zweiten Lernabschnitt sowie nach der Berichtigung.

Alle Eingänge der späten Stufe haben dieselbe Breite. Die offene
Variante kann für jede Kombination einen eigenen Platz belegen.
Das erklärt den Vorteil beim späteren Abruf. Auf den noch ungeübten
Kombinationen mit zufälligen Ausnahmen ist kein Vorteil erkennbar.
Bei einer vollständig belegten Stufe, weiterem Aufgabenwechsel
oder einer anderen Kodierung bleibt das Verhalten offen.

## Wie viele Fehler erzwingt die additive Darstellung?

[Vierergruppen](RECTANGLES.md) · [Vollständige Suche](CEILING.md) ·
[Gegenrechnung](verify_ceiling.py)

Ohne passende späte Zelle soll die frühe Auswertung aus der
Summe zweier Beiträge entscheiden. Bei vier abwechselnden Zielen
muss eine solche Ablesung mit positiver Marge mindestens einmal
scheitern. Die Lean-Sätze KM-626 bis KM-629 behandeln diesen Fall
und die Summe über mehrere Gruppen. Die Messdaten enthalten 564
disjunkte Vierergruppen. Die größte Abweichung vom additiven
Viererkontrast ist 2,69 × 10⁻⁷ oder kleiner. Erlaubt ist eine
Abweichung unter dem Vierfachen der Schwelle von rund 10⁻⁵.
Keine dieser Gruppen wurde im kleinen Zweig vollständig gelöst,
bei voller Belegung aller 256 Zellen dagegen alle.

Für eine engere Schranke wurden nachträglich mit Kenntnis der
Ziele sämtliche 40 320 Zeilenordnungen in jedem der 64 Blöcke
mit 8 × 8 Fällen durchsucht. Eine unabhängige Rechnung zählt
Fehler auf geschachtelten Spaltenmengen. Der Zusammenhang mit
der Änderung eines bipartiten Graphen zu einem Kettengraphen
ist in [Drange et al.](https://sites.cs.ucsb.edu/~daniello/papers/thresholdEdit.pdf)
beschrieben. Beide Verfahren stimmen blockweise überein.
Die Abweichung von einer aus erster Zeile und Spalte rekonstruierten
additiven Matrix bleibt unter 2,54 × 10⁻⁷. Jede richtige frühe
Entscheidung hat auch in dieser Matrix das richtige Vorzeichen.

| Verfügbare Plätze | Gemessene Fehler | Mindestens erforderliche Fehler | Abstand zum rechnerischen Optimum |
|---:|---:|---:|---:|
| 128 | 1 410 | 692 | 718 |
| 192 | 609 | 161 | 448 |
| 256 | 0 | 0 | 0 |

Für die Zusatzstufe werden alle von ihr abgedeckten Fälle in
der Rechnung als richtig angesetzt. Die Schranke gilt bei der
jeweils beobachteten Verteilung dieser Plätze. Ohne Zusatzbeitrag
ist **3 404 / 4 096** das Optimum frei wählbarer additiver
Zeilen- und Spaltenwerte. Ob die benutzte zeitliche Lernregel
es erreichen kann, ist offen. Die 718 weiteren Fehler dürfen
daher keiner einzelnen Ursache zugeschrieben werden. Lean beweist
die Vierergrenze. Das weitergehende Optimum ist ein Ergebnis
zweier vollständiger numerischer Rechnungen.

## Woher die Berichtigungen kommen

[Erster Versuchsplan](CIRCUIT.md) · [Eingriffe](active.py) ·
[Veränderung der alten Antworten](writeback.py)

Die Basis hat 182 Zellen, 5 248 Kontakte und eine nachgeschaltete
Hemmung mit sieben Zellen. Acht zusätzliche Beobachter geben
zunächst bei 64 bestätigten Ereignissen ihre Meldungen ab.
Die Zuverlässigkeiten sind vom Versuchsleiter vorgegeben und den
Eingängen je Los neu zugeordnet. Die Auswahl lernt aus diesen
Beispielen. Die erste Reihe verwendet 32 Lose ab 12451.

| Ablesung bei strittigen Fällen | Richtige Antworten |
|---|---:|
| Keine zusätzliche Information | 50,00 % |
| Kopien des ersten Unterrichts | 50,00 % |
| Gleiche Anzahl zufällig ausgewählter Fälle | 52,64 % |
| Zufällige Quellen an erkannten Konflikten | 76,76 % |
| Zwei gelernte Quellen an Konflikten | 91,41 % |
| Ursprüngliche Paarregel zur Quellenbewertung | 88,09 % |
| Stärkste Quelle zweimal | 92,29 % |
| Alle acht Quellen | 91,60 % |
| Beide ausgewählten Meldungen umgekehrt | 8,59 % |

Die zwei gelernten Quellen verbessern den Ausgangswert um
41,41 Prozentpunkte, Intervall 38,77 bis 43,65. Die stärkste
einzelne Quelle genügt hier oft. Bei zwei unabhängigen
symmetrischen Kanälen und gleichen Ausgangshäufigkeiten ist die
optimale binäre Entscheidung schon mit dem stärkeren Kanal möglich
(KM-619). Eine doppelte Meldung am identischen Eingang erzeugt im
gleichen Fenster nur einen wirksamen Impuls.

Unter 513 ausgelösten Abfragen je einfacher Zählung der
Weltenpaare liegen 469 der 512 strittigen Paare. Nur dort ändern
sich die Meldungen zwischen den Welten. Aus KM-610 folgt die
Obergrenze 512 + 469 = 981 Treffer für die zwei Welten zusammen.
Die Auswertung erreichte 936 von 1 024. Auch ein größerer
deterministischer Leser könnte bei identischen Beobachtungen
die übrigen Paare nicht zuverlässig trennen.

### Abruf ohne weitere Hilfe

Auf 32 neuen Losen ab 12601 lösten die frühen und späten
Spannungen bei 1 004 von 16 384 Präsentationen eine Rückfrage
aus. Zuerst wurden zwei Beobachter befragt, bei Widerspruch
ein dritter. Insgesamt 2 128 Meldungen. Bei 471 Abweichungen
von der bisherigen Motorwahl gab es einen neuen Lehrimpuls.
Die Entscheidung verwendet keine Referenzantwort des Testfalls.
Die Umgebung stellt die Meldungen bereit und führt den
Unterricht aus. Es gibt keine globale Belohnungsfunktion.

Nach mindestens einer simulierten Sekunde Ruhe und ohne Beobachter
stimmten beim gezielten Nachlernen alle 16 384 Motorentscheidungen
mit der zuvor durch Beobachter gestützten Wahl überein. Dazu
gehören auch uneindeutige Entscheidungen.

* 462 der 512 Lehrfehler wurden berichtigt.
* 503 der 512 gültigen Ausnahmen blieben richtig. Neun gingen verloren.
* Die 7 168 gewöhnlichen unterrichteten Zuordnungen blieben richtig.
* Auf 1 024 strittigen Fällen stieg der Abruf von 512 auf 965
  Treffer. Differenz 44,24 Prozentpunkte, Intervall 42,38 bis
  45,90. Alle 32 Lose verbesserten sich.

Nur die späten Ausgänge zu unterrichten bewahrte die bisherige
Übertragung auf ungeübte Kombinationen bei 97,92 Prozent. Einmaliger
Unterricht an allen Ausgängen erzielte dort 98,90 Prozent,
dreimaliger 97,75 Prozent. Die erste Annahme, die inneren Gewichte
blieben bei gezielter Berichtigung unverändert, war falsch.
Die erneute sensorische Anregung verstärkt innere Kontakte.
Aktive Mengen und übrige Ausgangspotenziale blieben in der
gezielten Variante gleich. Dies prüft auch ein eigener Rust-Test.

### Deutsche Formulierung

Der [Satzversuch](utterances.py) verbindet je zwei Netze für
Name und Jahr. Er verwendet die 1 024 zuvor erzeugten Satzpfade
des [Lernlabors](../capability_lab/RESULTS.md). Die Auswahl ist
keine freie Antworterzeugung. Bei den 8 192 konstruierten Abfragen
stimmen beide Werte vor der Berichtigung in 7 529 Fällen, nach
gezieltem Nachlernen in 7 967 und nach breitem Unterricht in 8 044.
Kopierte Meldungen ergeben wieder 7 529. Je 36 Fälle bleiben
ohne eindeutige Ausgabe. Die unbearbeiteten Sätze haben null
exakte Wortfolgetreffer bei Beachtung der Großschreibung. Erst
die bereits im Satzversuch ermittelte Korrektur von „Von“ im
Satzinneren führt zu den genannten exakten Treffern. Der lokale
Einstieg erzeugt die gewählte Formulierung erneut.

## Wie schnell sich Quellengewichte ändern

[Quellenwechsel](DRIFT.md) · [Gegenläufige Wiederholung](REPLAY.md)

Eine weitere Reihe kehrt bei zwei der vier Quellen nach 128
Ereignissen die Zuordnung für 128 Ereignisse um. Jede Prognose
liegt zeitlich vor ihrer Bestätigung. In den ersten 32 Ereignissen
nach dem Wechsel ergeben sich für die geänderten Einzelkanäle
folgende Werte über 32 Lose.

| Regel | Alle bestätigt | Jedes vierte bestätigt |
|---|---:|---:|
| Unbegrenzte lokale Zählung | 7,42 % | 7,42 % |
| Halbierung ab 16 lokalen Vorschlägen | 44,82 % | 7,42 % |
| Rücksetzung bei drei entgegenstehenden Vorschlägen | 74,41 % | 30,27 % |
| Gewöhnliche Paarregel | 74,66 % | 29,88 % |

Die Zählregeln starten jeweils bei 0,5. Nach den 128 vorherigen
Ereignissen können ihre Zustände bereits verschieden sein. Für die
Rücksetzung gegenüber der gewöhnlichen Paarregel reicht das
Intervall bei vollständiger Bestätigung von −0,59 bis +0,05 Punkten.
Die Rücksetzung bietet hier keinen belegten Vorteil. Ein Eingang
führt eine Folge lokaler Vorschläge. Der Mechanismus kann weder
Abhängigkeit noch die Richtigkeit von Bestätigungen feststellen.
Drei gleiche Kopien in getrennten Lernfenstern können ihn täuschen.

In **weiteren** 32 Losen betrachten wir die gemeinsame Entscheidung
aller Kanäle. Die normale Paarregel erreicht im frühen Abschnitt
80,37 Prozent, mit einer identischen zweiten Darbietung 82,37 und
mit invertiertem Eingang und Ziel 88,67 Prozent. Die Kombination
aus Rücksetzung und invertierter Wiederholung kommt auf 87,60 Prozent,
ein Gewinn von 7,23 Punkten gegenüber einer einfachen Darbietung
mit gewöhnlicher Paarregel, Intervall 5,62 bis 8,84. Die zusätzliche
Symmetrieannahme ist entscheidend. Im Gegenbeispiel mit
asymmetrischen Meldungen sinkt die Trefferzahl von neun auf acht
unter zehn Fällen (KM-618). Invertierte Wiederholung ist eine
vorgegebene Datenumformung. Die tatsächliche Erfahrung verdoppelt
sich dadurch nicht.

## Archivierte Urteile zu echten Texten und Bildern

[Trennung und Hauptvergleich](FIELD.md) · [Auswertung](MEASURES.md) ·
[Zweite Aufgabe](TRANSFER.md) · [Anlaufkosten](COST.md) ·
[Wenig Unterricht](COLD.md)

Für die [RTE-Paare](https://github.com/copenlu/aggregating-crowd-annotations-ood/tree/main/data/RTE)
mit [Urteilen von Snow et al.](https://aclanthology.org/D08-1027/)
sind 8 000 Meldungen von 164 Personen archiviert. Es gab keinen
neuen Kontakt mit Personen. Die 800 Textpaare bilden 695 durch
Textgleichheit verbundene Gruppen, verteilt auf fünf Teilmengen
mit 127, 184, 170, 162 und 157 Fällen. Jede Gruppe wird einmal
zur Prüfung zurückgehalten. Dieselbe Person kann in mehreren
Teilmengen vorkommen. Für die Auswahl neuer Stimmen müssen
Identitäten und Verfügbarkeit vorab bekannt sein.

| Verfahren auf menschlichen Meldungen | Treffer von 800 | Gelesene Testurteile |
|---|---:|---:|
| Mehrheit, Gleichstand ergibt Nein | 735 | 8 000 |
| Lokale Zählung mit jeweils neun anderen als Lehrer | 710 | 8 000 |
| Ursprüngliche Paarregel mit den neun anderen | 713 | 8 000 |
| Lokale Zählung mit bestätigten Lernzielen | 734 | 8 000 |
| Statistisches Modell nach Dawid und Skene | 739 | 8 000 |
| Erstplatzierte Stimme allein | 695 | 800 |
| Zwei gelernte Stimmen, dritte bei Uneinigkeit | 736 | 1 751 |
| Gleiche Regel mit zufälliger Reihenfolge | 639 | 1 911 |
| Ein Parameter pro Person und bedingte dritte Stimme | 731 | 1 749 |

Der vorab festgelegte Hauptvergleich fällt **negativ** aus.
Die lokale Zählung mit den übrigen Stimmen als Lehrer verbessert
17 Mehrheitsfehler und verschlechtert 42 richtige Antworten.
Differenz −3,13 Punkte, Intervall −5,04 bis −1,34. Die 65
Gleichstände der Mehrheit helfen bei der festen Entscheidung
Nein. Halbe Wertung entspräche 717,5 Treffern. Der statistische
Vergleich beruht auf einer geglätteten Anpassung nach
[Dawid und Skene](https://doi.org/10.2307/2346806).

Beim gezielten Abruf von zwei oder drei Stimmen liegen die
736 Treffer nahe bei der vollständigen Mehrheit. Die Differenz
von +0,13 Punkten hat ein Intervall von −1,49 bis +1,72 Punkten.
Es wurde weder Überlegenheit noch Gleichwertigkeit nachgewiesen.
Gegenüber dem ersten Kanal allein werden 63 Fehler korrigiert
und 22 eingeführt. Die Zahl der gelesenen Testmeldungen sinkt
gegenüber der Mehrheit um 78,11 Prozent. Zum Einüben einer
Schaltung kamen im Mittel 6 400 Meldungen hinzu. Bei konstanten
Verhältnissen würde sich diese Investition in der Anzahl der
Meldungen ab rund 820 weiteren Aufgaben auszahlen. Dies ist
keine Laufzeit- oder Kostenmessung in Geld.

Bei nur vier Lernfällen ergaben die zuerst gezogenen Teilmengen
338 Treffer. Zwölf weitere Ziehungen ergaben 495 bis 571, im
Mittel 523,17. Eine Schutzregel greift bei zu wenig belegten
Kanälen auf die volle Mehrheit zurück. Nach vier Lernfällen
werden alle Stimmen gelesen. Nach 64 Lernfällen kommen im Mittel
604,83 Treffer gegenüber 692,33 ohne Schutz zustande. Das
Einfordern einer Mindesthäufigkeit kann gute, seltene Quellen
ausschließen. Die Regel eignet sich in dieser Form nicht als
allgemeine Verbesserung.

Die [Bluebird-Daten](https://github.com/welinder/cubam/tree/public/demo/bluebirds)
von [Welinder et al.](https://papers.nips.cc/paper_files/paper/2010/hash/0f9cafd014db7a619ddb4276af0d692c-Abstract.html)
liefern 108 weitere Fälle mit je 39 Urteilen. Die Schaltung sah
ausschließlich die Urteile zu den Bildern. Gezielte Abfrage erreicht
83 Treffer mit 244 Berichten, zufällige Reihenfolge 76 mit 255,
vollständige Mehrheit 82 mit 4 212. Der Vergleich mit zufälliger
Reihenfolge bleibt unsicher, Intervall −3,70 bis +15,74 Punkte.
Die durchschnittlich 3 369,6 Meldungen zum Einüben entsprechen
rund 92 weiteren Aufgaben bis zur rechnerischen Ersparnis.

Die nachträgliche Übertragung der invertierten Wiederholung auf
alle Meldungen verbessert die Zählregel bei Texturteilen von
710 auf 738, bei Bildurteilen von 61 auf 81. Wiederholung der
identischen Beobachtung ergibt 712 bzw. 62. Das sind zusätzliche
Auswertungen derselben Daten.

## Was die Sprachmodelle beitragen

[Festgelegte Merkmale](TEXT.md) · [Nachträgliche Diagnosen](DIALOGUE.md) ·
[Deutscher Vergleich](GERMAN.md)

Bei der Textprüfung erhält die erste Gruppe von Verfahren
ausschließlich den Text und die Behauptung des Prüffalls.
Menschliche Stimmen dürfen die lokalen Kontakte nur bei
Lernfällen verändern. Der Leser ist ein eingefrorenes
[mehrsprachiges mDeBERTa](https://huggingface.co/MoritzLaurer/mDeBERTa-v3-base-mnli-xnli/tree/8adb042d524ecd5c26d3e3ba0e3fbcf7e2d0864c).
Qwen2.5-Coder 7B ist eine einzelne lokal laufende Referenz.
Beide können Vorwissen aus externem Training mitbringen.
Eine mögliche Überschneidung ihrer Trainingsdaten mit RTE
lässt sich hier nicht ausschließen.

| Eingabe zur Prüfzeit | Treffer von 800 | Zusätzliche Testurteile |
|---|---:|---:|
| Wortüberlappung, Zahlen und Negation mit lokalen Kontakten | 431 | 0 |
| Direkter vortrainierter Leser | 609 | 0 |
| Derselbe Leser mit lokal kalibrierten Kontakten | 596 | 0 |
| Addition der kalibrierten Textsignale und Wortmerkmale | 476 | 0 |
| Qwen mit festem englischem Auftrag | 698 | 0 |
| Textsignale, Wortmerkmale und lokale Personenbeiträge | 693 | 8 000 |

Die vorgesehene Addition der Textsignale ist gegenüber dem Leser
allein um 16,63 Punkte schlechter, Intervall −19,95 bis −13,41.
Sie gibt 706-mal Ja aus. Die Lernstimmen enthalten je Aufteilung
zwischen 56,6 und 57,8 Prozent Ja. Im Zusatzversuch lernt ein
weiterer Eingang diese Grundrate und die Ablesung zieht ihren
mehrfach gezählten Anteil ab. Das verbessert 148 und verschlechtert
41 Antworten. Die resultierenden 583 Treffer liegen weiterhin
unter den 609 des Lesers. Auch das Hinzufügen von zehn menschlichen
Meldungen ist in dieser direkten Addition schlechter als die
einfache Mehrheit.

Die Abstände der beiden Ausgangssignale erlauben eine nachträgliche
Reihung. Bei den 200, 400, 600 und 800 größten Abständen erzielte
der direkte Leser 175, 333, 482 und 609 Treffer. Für die
ursprüngliche Textkombination waren es 144, 289, 403 und 476.
Für die Zählung allein aus menschlichen Meldungen waren es 198,
393, 576 und 710. Die Rangfolge setzt die ganze Testmenge voraus.

### Gezielt ergänzte Textentscheidungen

Im Zusatzversuch ersetzt das Signal eines Textlesers die erste
Stimme. Eine früher bewertete Person wird immer, die zweite
nur bei Widerspruch abgerufen. Der direkte Leser erreicht so
722 Treffer mit 1 024 Personenurteilen, der kalibrierte 722 mit
1 031 und Qwen 738 mit 957. Bei Qwen wurden 57 Fehler korrigiert
und 17 eingeführt. Gegenüber Qwen allein sind dies +5,00 Punkte,
Intervall +2,99 bis +7,07. Gegenüber der bedingten Abfrage nur
von Personen sind es +0,25 Punkte, Intervall −1,50 bis +1,99.
Der Zugriff auf externe Urteile und die Einübung der Gewichte
gehören zur Leistung dieser Kombination.

### Deutsche Absätze

Die englischen Gewichte wurden unverändert auf 188 Referenzsätze
aus [GermanRAG](https://huggingface.co/datasets/DiscoResearch/germanrag)
mit zugeordneten Absätzen und 188 Kontrollen mit anderen Artikeln
übertragen. Der direkte Leser wertete 141 zugeordnete und zwei
fremde Absätze als stützend, die kalibrierte Variante 143 und zwei.
Die Zuordnung eines Absatzes garantiert keine logische Folgerung.
Die Fremdtexte sind meist leicht zu unterscheiden.

Bei den zuvor gespeicherten Ausgaben des Satzschreibers galten
139 von 188, bei Qwen 137 von 188 als gestützt. Über alle vier
Varianten wurden 87 Absätze um den bekannten Kurzbeleg gekürzt.
Eine leere Ausgabe zählte als ungestützt. Bei 32 früher verdeckt
bewerteten Antwortpaaren akzeptierte die kalibrierte Prüfung je
26. Davon waren nach der damaligen Einzelbeurteilung fünf eigene
und 18 Qwen-Antworten zugleich vollständig formuliert und inhaltlich
passend. Die Textprüfung allein taugt damit nicht als Maß für
die Qualität einer Antwort.

## Aussagekraft und offene Fragen

Alle berichteten Intervalle sind gepaarte 95-Prozent-Perzentile
aus 4 000 Wiederziehungen ganzer Lose bzw. zusammengehöriger
Textgruppen oder Bildkennungen. Überlappende Lernmengen und
wiederkehrende Personen bleiben abhängig. Die Zusatzdiagnosen
sind explorativ. Die externen Urteile werden aus veröffentlichten
Tabellen abgerufen, keine neuen Personen befragt. Bestätigungen,
Herkunftskennungen und Berichtswege sind vorgegeben.
[Kopieren zwischen Quellen](https://www.vldb.org/pvldb/vol2/vldb09-335.pdf)
ist ein eigenes Problem. Eine gemeinsame Kennung erkennt nur
bekannte Duplikate.

Die lokale Änderbarkeit ist eine Alternative, die wir innerhalb
von NERVA messen. Ein anderer Forschungsansatz bewertet den Beitrag
einer Synapse zur Änderung einer globalen Verlustfunktion
([Zenke et al.](https://proceedings.mlr.press/v70/zenke17a/zenke17a.pdf)).
Eine direkte Reproduktion dieses Verfahrens wurde hier nicht
durchgeführt.

Der klarste nächste Test ist der Konflikt um bereits belegte
Plätze. Wenn neue Zuordnungen alte ersetzen müssen, zählt die
Summe aus verlorenem und neu erworbenem Wissen. Eine autonome
Wahl von Repräsentationen, freie sprachliche Schlussfolgerung
und Vergleichbarkeit mit heutigen allgemeinen Sprachmodellen
sind durch die vorliegenden Versuche nicht belegt.
