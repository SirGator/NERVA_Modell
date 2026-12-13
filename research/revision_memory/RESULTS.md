# Zweite Wahl und Zurückhalten von Antworten

[Anwendung](README.md) · [Plan vor der Hauptmessung](PLAN.md) · [Nachbau](REPRODUCE.md)

**Die zweite Wahl verbessert die Antwortauswahl, kann aber bereits
richtige Antworten beschädigen.** Auf 5.928 beantwortbaren Absatzfragen
repariert sie 344 Antworten und verschlechtert 254. Eine hohe gemeinsame
Wechselschwelle verhindert diese Schäden nur um den Preis fast aller
Reparaturen. Ob im Text überhaupt eine Antwort steht, bleibt ein eigenes
und schwierigeres Problem.

## Voraussetzungen und Aufteilung

Die Aufteilung von Suche und Prüfung greift eine Idee aus
[RankQA](https://aclanthology.org/P19-1611/) und
[RECONSIDER](https://aclanthology.org/2021.naacl-main.100/) auf.
Wir verwenden eigene NERVA-Auslesen, kein vortrainiertes Sprachmodell
für Merkmale, Vorschläge oder Auswahl. Jeder Versuch lernt auf seinen
eigenen Trainingsdaten. Der Vergleich untersucht den Beitrag zusätzlicher
Verarbeitung bei festgehaltenen Vorschlägen. Er isoliert weder den Effekt
der Neuronenzahl noch den des zusätzlichen Unterrichts.

* [QA-SRL Bank](https://aclanthology.org/P18-1191/) und
  [QAMR](https://aclanthology.org/N18-2089/) verwenden die Aufbereitung
  und ersten Leser des [Satzversuchs](../event_memory/RESULTS.md).
  Die Entwicklungsmenge war an der ersten Auswahl beteiligt. Jetzt teilt
  ein Hash ganze Sätze in zusätzliche Lehre und Kalibrierung. Die früheren
  Testergebnisse waren bekannt. [GS](https://aclanthology.org/2020.acl-main.626/)
  überschneidet sich mit der Bank-Prüfung. Die Zahlen werden getrennt berichtet.
* [SQuAD 2.0](https://aclanthology.org/P18-2124/) enthält auch zum Text
  passende Fragen ohne belegte Antwort. Wir nutzen eine neue Aufteilung
  der [offiziellen Daten](https://rajpurkar.github.io/SQuAD-explorer/).
  Die 130.319 Trainingsfragen werden nach Artikeln aufgeteilt. Die erste
  Stufe lernt auf 255 Artikeln mit 76.042 Fragen. Von 51.435 belegten
  Antworten sind 51.261 auf die festen Wortgrenzen abbildbar.
  Der zweite Leser und die Kalibrierung bekommen getrennte Artikel.
  Alle 11.873 Fragen der offiziellen Entwicklungsmenge bleiben für die
  Hauptprüfung zurückgehalten. Sie umfassen 35 Artikel und 1.204 Absätze.
  Wir haben keinen Zugriff auf die versteckten Testantworten.

| Aufgabe | Unterricht der zweiten Stufe | Davon richtige Stelle angeboten | Kalibrierung | Test mit Lösung |
|---|---:|---:|---:|---:|
| QA-SRL Bank | 25.485 | 23.846 | 6.417 | 37.792 |
| QAMR | 5.424 | 4.210 | 1.315 | 7.762 |
| SQuAD | 38.622 in 130 Artikeln | 16.176 von 24.636 belegten | 15.655 in 57 Artikeln | 5.928 |

Hinzu kommen 5.945 unbeantwortbare SQuAD-Prüffragen. Die Rangfolge lernt
nur aus Fällen mit einem erreichbaren Ziel. Das Netz zur Beantwortbarkeit
lernt aus allen 38.622 Fragen. Die Antwort wird nie in die Vorschlagsliste
eingesetzt. Im Test zählen auch fehlende Vorschläge. Artikelüberschriften,
Kennungen und plausible Falschantworten aus der Annotation sind keine Eingaben.

## Welches Signal hilft?

Im Satz zählt die genaue Position. Beim Absatz zählt hier der nach
SQuAD normalisierte Wortlaut auf den beantwortbaren Fragen, noch vor
Enthaltung. In jedem Feld der mittleren Zeilen steht die direkte Auswahl
links und die Auswahl mit kalibriertem Mindestvorsprung rechts.

| Prüfung | Bank | GS | QAMR | SQuAD |
|---|---:|---:|---:|---:|
| Fragezahl | 37.792 | 5.829 | 7.762 | 5.928 |
| Lösung in den bis zu acht Angeboten | 35.308 | 4.761 | 6.167 | 4.323 |
| Erste Wahl | 25.282 | 3.108 | 3.508 | 2.389 |
| Nur Rang und Abstände | 25.241 / 25.236 | 3.102 / 3.113 | 3.501 / 3.508 | 2.348 / 2.390 |
| Stellen und Umfeld | 14.550 / 25.290 | 1.770 / 3.110 | 1.567 / 3.494 | 1.520 / 2.389 |
| Mit Fragebezug | 23.210 / 25.606 | 2.744 / 3.149 | 3.398 / 3.656 | 2.207 / 2.440 |
| Mit Fragebezug und erster Bewertung | 25.603 / **25.746** | 3.140 / **3.179** | 3.651 / **3.680** | 2.447 / **2.479** |

Der erste Absatzleser verwendet 262.144 Eingangsadressen und zwei
Durchläufe. Die vier Prüfvarianten verwenden vier Durchläufe und
131.072 Adressen, beim reinen Rangvergleich 1.024. Die Kalibrierung
maximiert Treffer, bevorzugt dann weniger Wechsel und bei Gleichstand
die frühere Variante einschließlich der unveränderten ersten Wahl.
Sie wählt jeweils die letzte Zeile. Die Zuschläge sind gerundet 0,207959
für Bank und GS, 0,284797 für QAMR und 0,130173 für SQuAD.

| Test | Wechsel | Repariert | Beschädigt | Netto | Differenz in Prozentpunkten mit 95-%-Intervall | Wort-F1 vorher → nachher |
|---|---:|---:|---:|---:|---|---|
| Bank | 3.290 | 1.122 | 658 | +464 | +1,23 [1,00 bis 1,44] | 77,83 → 78,59 % |
| GS | 838 | 200 | 129 | +71 | +1,22 [0,55 bis 1,87] | 66,63 → 67,25 % |
| QAMR | 1.213 | 316 | 144 | +172 | +2,22 [1,58 bis 2,85] | 54,53 → 56,47 % |
| SQuAD mit Lösung | 1.780 | 344 | 254 | +90 | +1,52 [0,69 bis 2,35] | 48,72 → 49,96 % |

Bei der Bank ändern sich 1.510 falsche Antworten zu anderen Fehlern.
Bei SQuAD bleiben bei 104 Wechseln beide Stellen richtig, bei 1.078
beide falsch. Die Intervalle stammen aus 4.000 gepaarten Wiederziehungen
ganzer Sätze (10.052, 982 und 257) oder Artikel (35). Sie erfassen die
Streuung zwischen diesen Gruppen bei festen Gewichten. Erneutes Training
mit anderen Startwerten und die Auswahl mehrerer Methoden sind darin
nicht berücksichtigt.

Bei neuen Frageformen der Bank steigt die Trefferzahl von 180 auf
212 von 492, bei QAMR von 482 auf 552 von 1.735. Bei der Bank steigen
vollständig richtige Paare von 6.316 auf 6.550 von 13.689, Dreiergruppen
von 1.058 auf 1.139 von 4.036. Diese Gruppen stammen aus den bekannten
Sätzen und bilden keine unabhängigen neuen Stichproben.

### Was würde eine vollkommen schadensfreie Grenze leisten?

In LR-0064 zeigt Lean für feste Vorschläge und Werte, dass jede
schadensfreie gemeinsame Schwelle mindestens den größten Vorsprung
eines schädlichen Wechsels erreichen muss. Setzt man sie **nachträglich
mit Kenntnis aller richtigen Testantworten** genau dorthin, bleiben
höchstens 6 Reparaturen in Bank, 4 in GS, 16 in QAMR und 5 bei den
beantwortbaren SQuAD-Fragen. Die Schranke gilt für die eine feste
Rangfolge und einen gemeinsamen Zuschlag. Andere Merkmale und
individuelle Entscheidungen können sie umgehen.

## Wann antwortet NERVA trotz fehlender Grundlage?

Die [Arbeit zu selektivem Antworten bei Verteilungswechsel](https://aclanthology.org/2020.acl-main.503/)
motiviert die Trennung von Qualität und Abdeckung. Die vorab festgelegte
Ausgaberegel lässt bei der Kalibrierung mindestens drei Viertel der
beantwortbaren Fragen zu. Sie erreicht 8.063 von 10.750 und in der
Prüfung 4.325 von 5.928 (72,96 %). Die Quote ist keine Garantie für neue
Artikel. Der Anteil beantwortbarer Fragen ist von 68,7 auf 49,9 % gefallen.

| Verfahren | Ausgaben insgesamt | Exakte Antworten auf 5.928 | Echte korrekte Enthaltungen auf 5.945 | SQuAD exakt auf 11.873 | F1 |
|---|---:|---:|---:|---:|---:|
| Immer ausgeben nach Prüfung | 11.873 | 2.479 | 0 | 2.480 | 24,95 % |
| Nur Abstand der ersten beiden Angebote | 8.795 | 2.042 | 1.605 | 3.648 | 33,53 % |
| Beantwortbarkeit, Standard | 7.251 | 1.892 | 3.019 | 4.911 | 44,40 % |
| Immer schweigen | 0 | 0 | 5.945 | 5.945 | 50,07 % |
| Vorsichtig, nachträglich untersucht | 1.523 | 749 | 5.490 | 6.239 | 53,02 % |

Bei den ersten beiden Zeilen wird je eine tatsächliche Ausgabe auf
einer unbeantwortbaren Frage nach Entfernung englischer Artikel und
Satzzeichen leer. Sie zählt im normalisierten SQuAD-Ergebnis als Treffer.
Die Spalte echter Enthaltungen zählt nur eine bewusst zurückgehaltene
Antwort. Der Standard liegt mit 41,36 % exakten Wertungen unter ständigem
Schweigen. Bei 2.926 unbeantwortbaren Fragen gibt er eine Antwort aus.

Der [Zusatzversuch](SELECTIVE.md) trainiert auf 8.419 richtigen ersten
Antworten und allen 13.986 unbeantwortbaren Fragen der zweiten Lehre.
Die Kalibrierung bevorzugt dieses Signal allein und gewichtet die
beiden Fragetypen gleich. Nur 1.068 der 5.928 beantwortbaren Fragen
erhalten noch eine Ausgabe. 749 von insgesamt 1.523 Ausgaben sind
exakt (49,18 %). Die höhere Gesamtwertung kommt durch mehr richtige
Enthaltungen zustande. Der Zusatzversuch entstand nach Kenntnis der
Hauptmessung und braucht einen neuen unabhängigen Test.

## Vergleich mit einem vorhandenen Modell

Die [Referenz](reference.py) verarbeitet 192 vorab per Hash ausgewählte
Fragen aus 192 verschiedenen Absätzen. Qwen2.5-Coder 7B erhält jeweils
denselben Absatz und die Frage mit der Anweisung, einen kurzen
zusammenhängenden Ausschnitt oder `NO_ANSWER` zu liefern. Keine Beispiele,
keine Nachfragen, keine abgeschnittenen Ausgaben. Die SQuAD-Normalisierung
ist für beide Seiten gleich.

| Verfahren | Ausgaben | Richtige Antworten von 94 | Richtige Enthaltungen von 98 | Gesamt von 192 |
|---|---:|---:|---:|---:|
| NERVA immer nach Prüfung | 192 | 43 | 0 | 43 |
| NERVA Standard | 121 | 39 | 48 | 87 |
| NERVA vorsichtig, explorativ | 23 | 11 | 92 | 103 |
| Immer schweigen | 0 | 0 | 98 | 98 |
| Qwen2.5-Coder 7B | 80 | 58 | 90 | 148 |

Auf 14 Fragen liegt allein der NERVA-Standard richtig und auf 75 allein
die Referenz. Die Referenz liefert zugleich mehr richtige Antworten und
mehr richtige Enthaltungen. Der Vergleich betrifft ein Modell, eine
Instruktion und diese Stichprobe. Vorwissen über öffentlich verfügbare
Aufgaben ist bei der Referenz unbekannt. Rechenaufwand, Trainingsdaten
und Modellgröße sind nicht angeglichen.

## Zusatzprüfung mehrerer Fragen

Der [nachträgliche Versuch](JOINT.md) nutzt alle Fragen desselben Satzes
zusammen. Ein Wechsel darf zwei früher verschiedene Stellen in der
geprüften Gruppe nicht zusammenlegen. Bei Bank sinkt die Zahl solcher
neuen Gleichheiten von 337 auf null. 355 Wechsel werden gesperrt,
97 Fragen dadurch richtig und 45 falsch. Die Bilanz steigt auf 25.798
richtige Antworten und 6.585 vollständige Paare. Bei GS sind es 3.185
richtige Antworten (+6). Bei QAMR verschwinden 934 solche Gleichheiten,
aber die Zahl richtiger Antworten sinkt auf 3.594 (59 Gewinne, 145
Verluste). Verschiedene Fragen können dieselbe richtige Antwort haben.

Die Ergebnisse sprechen für einen gezielten nächsten Test. Bei
unveränderter Vorschlagsliste und identischer Ausgaberate sollte eine
eigene Prüfung des Zusammenhangs zwischen Frage und Behauptung gegen
die jetzige Beantwortbarkeit antreten. Dafür müssen vor jeder Anpassung
neue Artikel zurückgelegt werden. Der Anteil unbelegter Antworten und die
Zahl exakt beantworteter Fragen sind getrennt zu messen.
