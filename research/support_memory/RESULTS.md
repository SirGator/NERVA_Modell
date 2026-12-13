# Was schützt altes Wissen beim Lernen aus Rezensionen?

**Der alte Leser bleibt nützlich, auch wenn derselbe Leser nach
zusätzlichem Unterricht viel vergisst.** Mit zwei getrennt erhaltenen
Gewichtssätzen und einer gelernten Auswahl blieben sämtliche 2.389
bisherigen exakten Ersttreffer auf lösbaren Sachfragen erhalten.
Auf lösbaren Rezensionsfragen stiegen die Treffer von 19 auf 406.
Bei gleicher Speicherkapazität erzielte eine zufällige Verteilung
derselben Anzahl von Wechseln 2.171 und 78 Treffer.

Das Ergebnis betrifft zwei gut trennbare Textsorten. Es kostet
zusätzlichen Speicher und Unterricht über die Herkunft der Texte.
Die nachfolgende Ausgabeprüfung kann richtige Antworten verwerfen.
Deshalb werten wir Speicherwahl, Freigabe und tatsächliche Ausgabe
getrennt aus. [Bedienung](README.md) · [Wiederholung](REPRODUCE.md)

## 1. Was bleibt nach dem Weiterlernen erhalten?

Für diesen [Vergleich](REGIONS.md) antwortet jeder Leser auf jede
Frage mit seiner ersten Textstelle. Wir zählen nur Fragen mit einer
Lösung. Ein exakter Treffer verlangt Übereinstimmung nach der
[Normalisierung](../revision_memory/assessment.py) mit mindestens
einer Referenz. Wort-F1 bewertet zusätzlich teilweise Übereinstimmung.

| Erste Wahl | Sachfragen von 5.928 | Wort-F1 | Rezensionen von 1.491 | Wort-F1 |
|---|---:|---:|---:|---:|
| Ursprünglicher Leser | 2.389 | 0,4872 | 19 | 0,1241 |
| Nur weitertrainierter Leser | 1.239 | 0,3459 | 406 | 0,4373 |
| Beide, Auswahl nach gelernter Textsorte | 2.389 | 0,4872 | 406 | 0,4372 |
| Nur neuer Leser mit Start bei null | 56 | 0,1355 | 440 | 0,4554 |
| Ursprünglicher und neuer Leser mit Start bei null, gleiche Auswahl | 2.389 | 0,4872 | 440 | 0,4553 |

Für die zweite Zeile wurden die gemittelten ursprünglichen Gewichte
übernommen. Die beiden neuen Leser sahen zweimal dieselben 4.274
genau abbildbaren Stellen aus 4.292 lösbaren Trainingsfragen.
Beide haben 262.144 Eingangsadressen und drei Ausgänge. Die Mittelung
beginnt beim neuen Unterricht von vorn. Die Variante mit Start bei null
war auf Rezensionen besser. In der Anwendung bleibt der vorab gewählte
weitertrainierte Leser aktiv.

Beim Weiterlernen allein gingen 1.360 frühere Treffer verloren und
210 kamen dazu. Auf Rezensionen gab es 399 neue Treffer und 12
Verluste. Mit beiden Speichern und Textsortenwahl änderten sich bei
den lösbaren Sachfragen zwei erste Vorschläge, ohne einen genauen
Treffer zu verändern. Der Wort-F1-Gewinn auf Rezensionen gegenüber
dem alten Leser beträgt 0,3132 mit einem 95-%-Intervall von 0,2909
bis 0,3348. Bei den 1.251 lösbaren Rezensionsfragen ohne wortgleiche
Trainingsfrage nach Vereinheitlichung von Großschreibung und Leerraum
stiegen die Treffer von 18 auf 315.

**Woran erkennt der Schalter den passenden Speicher?** Im Unterricht
waren je 7.422 Beispiele beider Quellen markiert. Im Test sieht
[der Schalter](regions.py) nur Merkmale der Frage und des Texts,
einschließlich Wörtern und Satzzeichen. In 4 von 11.873 Sachfragen
und 2.361 von 2.362 Rezensionsfragen wählte er die Fortsetzung.
Eine Vertauschung innerhalb der jeweiligen Textsorte ändert daran
wenig. Eine gemeinsame zufällige Verteilung der 2.365 Wechsel
über beide Bestände ergab die eingangs genannten 2.171 und 78 Treffer,
ein Münzwurf pro Frage 1.780 und 225. Das sind einzelne Kontrollläufe.

### Lernen aus den Antwortfehlern

Bei [gleicher Eingabe und gleichem Umfang](FEEDBACK.md) lernt der
Schalter nachträglich, welcher Leser auf zurückgehaltenen Beispielen
besser abschnitt. Er erhält dafür keine expliziten Herkunftsmarken.
Die beiden Arten von Aufsicht unterscheiden sich auch bei Gleichstand.

| Aufsicht | Exakte Sachantworten | Wort-F1 | Exakte Rezensionsantworten | Wort-F1 |
|---|---:|---:|---:|---:|
| Textsorte | 2.389 | 0,4872 | 406 | 0,4372 |
| Exakter Treffer | 2.240 | 0,4700 | 384 | 0,4186 |
| Höherer Wort-F1 | 2.140 | 0,4595 | 401 | 0,4334 |

Bei der letzten Variante stehen auf Sachfragen 49 Verbesserungen
298 Schäden gegenüber. Die Auswahl nach Textsorte schützt den
bisherigen Leser hier besser. Für eine ideale Auswahl mit Kenntnis der
Lösungen wären 2.599 und 418 exakte Treffer möglich. Es fehlen 222.

### Welche Grenze beweist Lean?

In NERVA_Math, LR-0065, zeigt `best_information` für eine endliche
Prüfmenge, wann ein deterministischer Schalter immer den besseren
Leser wählen kann. Genau dann dürfen keine zwei gleichen Eingabecodes
entgegengesetzte strikte Entscheidungen verlangen. Bei einer solchen
Kollision kann zusätzliche Kapazität hinter dem Code den Konflikt
nicht beseitigen. Die Rückrichtung ist ein Existenzbeweis mit Zugang
zu den Lösungen.

Die Nachrechnung findet unter den 14.235 Entscheidungen 14.224
verschiedene Prüfsummen der Eingabemuster und keinen solchen
Konflikt. Die beobachteten Kollisionen erklären den Rückstand also
nicht. Ob ein bestimmter Schalter die Wahl für neue Eingaben lernen
kann, bleibt offen. Ebenso offen ist der Wissenserhalt bei eng
verwandten Aufgaben, die dieselben Wörter und Stile verwenden.

## 2. Bessere Freigabe bei identischen Vorschlägen

Der [Vorabplan](PLAN.md) hält die Vorschläge der
[zweiten Wahl](../revision_memory/RESULTS.md) fest. Wir variieren nur,
welche Antworten erscheinen. Die Gesamtwertung zählt exakte
Antworten sowie richtige Enthaltungen bei fehlender Lösung. Eine
unbelegte Ausgabe betrifft eine Frage ohne annotierte Lösung.
Andere falsche Ausgaben betreffen Fragen mit Lösung. Beides kostet
den Treffer.

| Bestand und Freigabe | Ausgaben | Richtig | Unbelegt | Richtige Enthaltungen | Gesamt |
|---|---:|---:|---:|---:|---:|
| Sachtexte, bisheriger Standard | 7.251 | 1.892 | 2.926 | 3.019 | 4.911 |
| Sachtexte, neuer Prüfer | 7.251 | 2.154 | 2.845 | 3.100 | 5.254 |
| Sachtexte, bisherige vorsichtige Regel | 1.523 | 749 | 455 | 5.490 | 6.239 |
| Sachtexte, neuer Prüfer | 1.523 | 853 | 396 | 5.549 | 6.402 |
| Rezensionen, bisheriger Standard | 1.823 | 19 | 626 | 245 | 264 |
| Rezensionen, übertragener Prüfer | 1.823 | 17 | 626 | 245 | 262 |
| Rezensionen, auf Rezensionen trainierter Prüfer | 1.823 | 19 | 538 | 333 | 352 |

Bei 7.251 Sachantworten gibt es 1.226 Verbesserungen und 883 Schäden,
zusammen +343 oder +2,89 Prozentpunkte. Das gepaarte 95-%-Intervall
reicht von +1,46 bis +4,42 Punkten. Eine vollständige Enthaltung
ergäbe 5.945 richtige Entscheidungen. Bei 2.968 und 5.936 Ausgaben
kommt der neue Prüfer auf 6.353 bzw. 5.699 richtige Entscheidungen.
Ein fester Einzelgrenzwert mit 10.404 Ausgaben unter 15.655
Kalibrierfragen erzeugt auf den Prüfdaten 7.153 Ausgaben und 5.287
Treffer. Bei festen Anzahlen wird über die gesamte Liste sortiert.

**Anteil der gewählten Stelle.** Bei 7.251 Ausgaben erreichen die
Frage allein 4.715, interne Werte allein 4.957 und Text mit Frage
5.114 richtige Entscheidungen. Separater Unterricht mit der ersten
Stelle ergibt 5.216. Ersetzt man erst beim Abruf die Stelle im
Prüfer durch den ersten Vorschlag, bleiben 5.249. Die fünf Fälle
Differenz entsprechen +0,04 Punkten mit Intervall −0,24 bis +0,34.
Die 343 zusätzlichen Treffer lassen sich daher nicht allein dem
Zugriff auf die gewählte Stelle zuschreiben.

**Grenze der Freigabe.** Bei Rezensionen ändert die Übertragung
die Wertung um −0,08 Punkte mit Intervall −1,22 bis +1,06.
Der feste Sachleser trifft selbst bei Ausgabe aller Vorschläge nur
22 von 1.491 Lösungen. Eine Freigabe kann fehlende Vorschläge nicht
erzeugen. Im bereinigten Unterricht sind es 49 von 4.292. Die
früher protokollierten 51 stammen aus der Fassung vor der
[Datenkorrektur](AUDIT.md).

### Lernregel und Nachrechnung

Die beiden Ausgänge lernen mit vier gemischten Durchgängen auf
131.072 Adressen. Jeder aktive Kontakt erhält die Abweichung seines
Ausgangs vom Ziel in Richtung des Ziels, geteilt durch viermal die
Zahl aktiver Kontakte. Die Gewichte werden über die Aktualisierungen
gemittelt. Die Lehre des Sachprüfers verwendet drei nach Artikeln
getrennte Teilmengen von insgesamt 38.622 Fragen. Die jeweils
ausgelassenen Artikel liefern 8.591 richtige Vorschläge, 13.986 Fälle
ohne Lösung und 16.045 verfehlte Lösungen.

In exakter rationaler Rechnung bleiben direkt nach einem Schritt
am selben Muster 9/16 des quadratischen Fehlers. Für die Freigabe
bei fester Zahl ist die Wahl der höchsten Differenzen aus
Trefferwert und Wert einer fehlenden Lösung optimal, sofern die
Werte den Nutzen korrekt beschreiben. Bei Fehlern bis ε pro Differenz
bleibt eine Wahl für alle solchen Störungen genau dann optimal,
wenn ihr Grenzabstand mindestens 2ε beträgt. Die Daten liefern
keine solche Fehlergarantie gegenüber der Wahrheit.

Der Lean-Prüfer liest für 20.400 Fälle die beiden Potenziale ein,
sortiert für vier Ausgabezahlen neu und prüft Masken und Bilanzen.
Die 14.235 Speicherwahlen sind eine separate Rechnung auf zwei der
drei Bestände. Eine manipulierte Ausgabemaske und eine manipulierte
Speicherwahl scheiterten getrennt. Das prüft die Entscheidungslogik.
Textbewertung, Merkmalsgewinnung und der gesamte Rust-Lernverlauf
bleiben außerhalb des Beweises.

## 3. Was zeigt die gekoppelte Anwendung tatsächlich?

Der [gekoppelte Leser](JOINT.md) verwendet die Textsortenwahl, auf
Sachtexten die zweite Wahl und auf Rezensionen die weitertrainierte
erste Wahl. Ein eigener Prüfer lernt dort aus Vorschlägen auf jeweils
ausgelassenen Rezensionen. Die Voreinstellung zeigt eine Antwort
genau bei positiver Differenz. Der Vergleich wurde nach Einsicht in
die ersten Ergebnisse ergänzt.

| Prüfung | Fragen | Ausgaben | Richtig | Unbelegt | Richtige Enthaltungen | Gesamt | Wort-F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Sachtexte | 11.873 | 3.262 | 1.416 | 1.054 | 4.891 | 6.307 | 0,5439 |
| Rezensionen, mindestens eine Antwort | 2.362 | 529 | 246 | 52 | 819 | 1.065 | 0,4905 |
| Rezensionen, strikte Mehrheit | 2.362 | 529 | 170 | 245 | 1.500 | 1.670 | 0,7291 |

Auf Sachtexten sind das 362 richtige Entscheidungen mehr als bei
vollständiger Enthaltung. Bei Rezensionen mit mindestens einer Antwort
sind es 194 mehr. Die strengere Lesart reduziert die Zahl lösbarer
Fragen von 1.491 auf 617. Damit liegt die unveränderte Anwendung
75 Treffer unter vollständiger Enthaltung. Wie man unterschiedliche
menschliche Urteile behandelt, bestimmt hier die Schlussfolgerung mit.

## 4. Lokaler Modellvergleich

Die Aufgabe verlangt ein zusammenhängendes englisches Textstück
oder eine Enthaltung. Geprüft wurde ein einzelnes lokal verfügbares
Modell, Qwen2.5-Coder 7B. NERVA hatte aufgabenspezifischen Unterricht.
Qwen erhielt zuerst nur eine Anweisung, im zweiten Vergleich
zusätzlich eine Variante mit drei kurzen Beispielen aus dem jeweiligen
Bereich. Das ist kein Vergleich bei gleichem Unterricht oder Rechenaufwand.

| Stichprobe | System | Ausgaben | Richtige Antworten | Richtige Enthaltungen | Gesamt | Wort-F1 |
|---|---|---:|---:|---:|---:|---:|
| 192 Sachfragen | NERVA | 52 | 23 | 81 | 104 | 0,5615 |
| 192 Sachfragen | Qwen | 80 | 58 | 90 | 148 | 0,8129 |
| 120 Rezensionen A | NERVA | 33 | 13 | 35 | 48 | 0,4583 |
| 120 Rezensionen A | Qwen | 34 | 2 | 35 | 37 | 0,3660 |
| 120 Rezensionen B | NERVA | 27 | 15 | 31 | 46 | 0,4025 |
| 120 Rezensionen B | Qwen | 31 | 3 | 32 | 35 | 0,3562 |
| 120 Rezensionen B | Qwen mit Beispielen | 41 | 8 | 32 | 40 | 0,4025 |

Bei jeweils gleicher Ausgabezahl wie die Referenz erhält NERVA
97, 49, 49 und 52 Gesamtpunkte in der Reihenfolge der vier
Referenzzeilen. Die separate Sortierung setzt die Ausgabezahl der
Referenz voraus. Sie ist kein Einzelabruf.

Auf B liegen mit Beispielen 16 Fälle allein bei NERVA und zehn
allein bei Qwen richtig. Der zweiseitige exakte Binomialtest der
abweichenden Entscheidungen ergibt p = 0,327. Beide Wort-F1-Werte
sind fast gleich. 19 der 41 Qwen-Ausgaben stehen nicht wörtlich
im Text. Das exakte Maß reagiert empfindlich auf die Einhaltung des
Formats. Ohne Beispiele ergeben sich auf A 16 gegen fünf und auf B
18 gegen sieben Fälle, p = 0,027 bzw. 0,043. Das sind explorative
Vergleiche ohne Korrektur für Mehrfachtests.

Für A und B wurden je 20 Rezensionen aus jedem der sechs Bereiche
nach festen Prüfsummen ausgewählt. Alle 240 Texte sind verschieden.
B enthält kürzere Eingaben und schließt Fragen aus, die schon im
Unterricht oder in A vorkamen. Die [Kontrolle](CONTROL.md) verwendet
unveränderte NERVA-Vorschläge aus dem zuvor ausgewerteten Gesamtbestand.
Die Stichproben sind daher keine neuen Blindtests. Ein Vorteil auf
dem engeren Rezensionsmaß lässt keine allgemeine Rangfolge zu.

## 5. Übertragung auf die Suche nach einem Belegsatz

[WikiQA](https://aclanthology.org/D15-1237/) bewertet ganze Sätze.
Von 633 Suchanfragen haben 243 mindestens einen Beleg. Für diese 243
vergleichen wir den ersten Treffer, die mittlere durchschnittliche
Präzision (MAP) und den mittleren Kehrwert des ersten richtigen Rangs
(MRR). Insgesamt liegen 6.165 Sätze mit 293 positiven Urteilen vor.

| Auswahl | Erster Satz richtig | MAP | MRR |
|---|---:|---:|---:|
| Vorgegebene Satzreihenfolge | 112 | 0,6421 | 0,6427 |
| Gewichtete Wortüberlappung | 124 | 0,6649 | 0,6725 |
| Bisheriger Sachprüfer | 96 | 0,5695 | 0,5837 |
| Neuer Sachprüfer ohne Anpassung | 95 | 0,5526 | 0,5633 |
| Auf Satzurteilen weiter untersuchte Lernregel | 120 | 0,6441 | 0,6558 |

Das Training auf 19.286 Satzurteilen hilft. Die einfache Wortüberlappung
liegt weiterhin vorn. Ausgeschlossen wurden zuvor 1.074 Trainingszeilen
mit einer Frage oder einem Dokumenttitel aus der Prüfung.

## 6. Daten, Unsicherheit und Geltungsbereich

Die Trennung von Antwortsuche und Enthaltung knüpft an Arbeiten über
[unbeantwortbare Fragen](https://aclanthology.org/K19-1070/) und
[selektive Ausgabe bei Verteilungswechsel](https://aclanthology.org/2020.acl-main.503/)
an. Die konkreten Lernregeln und Messungen sind eigene Versuche.

* [SQuAD 2.0](https://aclanthology.org/P18-2124/) wurde bereits im
  vorigen Versuch benutzt. Die 130.319 Trainingsfragen sind nach
  Artikeln in 255 für die erste Wahl, 130 für die zweite Wahl und
  57 zur Kalibrierung aufgeteilt. Die 35 Artikel der
  [offiziellen Entwicklungsmenge](https://rajpurkar.github.io/SQuAD-explorer/)
  dienen hier der Folgeanalyse.
* [SubjQA](https://aclanthology.org/2020.emnlp-main.442/) enthält
  Fragen zu Rezensionen. 4.753 Testurteile ergeben 2.362 verschiedene
  Paare aus Frage und Text, verteilt auf 2.281 Texte. 62 Eingaben
  wurden auf 1.024 Tokens gekürzt. Nach Ausschluss von 241
  Trainingspaaren mit bereits im Test vorkommenden Texten bleiben
  7.422 Trainingspaare. Eine Stimme ohne normalisierten Antworttext
  zählt als leer.
* Die technische Zeichenfolge `ANSWERNOTFOUND` war vor der
  [Korrektur](AUDIT.md) in 2.300 Eingaben sichtbar. Sie konnte die
  Herkunft verraten. Wir entfernten sie aus Texten und Annotationen
  und wiederholten die betroffenen Rechnungen. Die ersten Messwerte
  waren bereits bekannt. Auch bereinigte Daten können typische
  Eigenschaften ihrer Quelle tragen.
* Für gepaarte 95-%-Intervalle ziehen wir dieselben ganzen Artikel,
  Rezensionen oder Anfragen in beiden Varianten 4.000-mal mit
  Zurücklegen. Das misst die Streuung über diese Gruppen. Es umfasst
  weder neue Trainingsläufe mit anderen Startwerten noch die Auswahl
  der Hypothesen nach Einsicht in die Daten.

Als nächste Prüfung eignen sich zwei sich widersprechende Aufgaben
innerhalb derselben Textsorte, mit zurückgehaltenen Texten und
getrennter Messung alter Schäden und neuer Treffer. Der Vergleich
hier belegt eine gesteuerte Arbeitsteilung zwischen zwei Textsorten.
Selbständige Spezialisierung und ein Gewinn durch größere rekurrente
Netze bleiben offen.
