# Was hilft beim vollständigen Lesen einer Anfrage?

13. Dezember 2026 · [Aufbau und Anwendung](README.md) ·
[Wiederholung](REPRODUCE.md) · [Vorabplan](PLAN.md)

**Ergebnis.** Auf 2 974 deutschen Anfragen verbessert die Weitergabe
der geschätzten Absicht an die Rollenstufe das gemeinsame Ergebnis.
Die nachträgliche Kombination zweier NERVA-Leser erreicht 1 839
vollständige Treffer (61,84 %). Mit vergleichbarer Ausgaberegel
erreicht die auf Entwicklungsdaten gewählte GELECTRA-Referenz
1 861 (62,58 %). Das Intervall für die Differenz reicht von
−2,18 bis +0,74 Prozentpunkten. Es gab weder einen vorab bestimmten
Äquivalenzbereich noch eine unabhängige Bestätigung dieses Nachversuchs.

**Lernen nach Korrektur.** Eine gezielte Prüfung der früheren
Verwendung behebt in der kontrollierten Aufgabe alle 64 Konflikte
bei 97 Plätzen. Bei echten Anfragen schadet pauschale Übertragung
erheblich. Mit enger Bindung an Satz und Position gibt es auf
unbekannten Wortfolgen weder Verlust noch Zugewinn.

## 1 · Auswertung

[MASSIVE de-DE](https://aclanthology.org/2023.acl-long.235/) umfasst
hier 11 514 Lernanfragen mit 75 781 Wörtern, 2 033 zur Auswahl und
2 974 zur Prüfung. Die Absichtsergebnisse früherer Untersuchungen
waren bekannt. Die Rollen der Testanfragen wurden erst nach Sicherung
der ursprünglichen Vorhersagen ausgewertet. Für die strengere
Teilmenge bleiben 2 831 unterschiedliche normalisierte Wortfolgen,
die weder in Training noch Entwicklung vorkamen. Das schließt
ähnliche Fragen und mögliche Überschneidungen mit externem
Vortraining nicht aus.

* **Vollständig** erfordert die richtige Absicht und die genaue
  Menge der Textspannen einschließlich ihrer Rolle und Wortgrenzen.
  Auf 1 978 Anfragen ist mindestens eine der 2 824 Spannen markiert.
* **Rollen exakt** zählt die ganze Spannenmenge unabhängig von der
  Absicht. **Mikro-F1** ist zweimal die Anzahl exakt erkannter
  Spannen geteilt durch die Summe vorhergesagter und erwarteter
  Spannen. Auch teilweise richtige Anfragen können dazu beitragen.
* **Intervalle** sind die 2,5- und 97,5-Prozent-Quantile aus 4 000
  gemeinsamen Wiederziehungen der 2 955 Gruppen gleicher Wortfolgen
  mit Zurücklegen, Startwert 14001. Für F1 werden pro Ziehung die
  Zähler und Nenner neu summiert. Eine feste Trainingsrealisierung,
  keine Korrektur für Mehrfachvergleiche und keine Erfassung der
  Unsicherheit durch die Modellwahl. Die Zahlen sind interne
  Vergleiche unter derselben Wortzerlegung.

## 2 · Vor der Auswertung gewählte Rollenstufe

| Leser | Kontakte der Rollenstufe | Entwicklung vollständig | Test vollständig | Rollen exakt | Mikro-F1 in % |
| --- | ---: | ---: | ---: | ---: | ---: |
| Wort | 290 176 | 1 009 | 1 442 | 1 730 | 57,03 |
| Nachbarn | 618 651 | 1 209 | 1 723 | 2 052 | 70,34 |
| Dazu geschätzte Absicht | 563 324 | 1 254 | 1 775 | 2 084 | 72,01 |
| Gemeinsame Kanäle `joint` | 746 766 | **1 258** | **1 786** | 2 089 | 71,53 |
| Mit Übergängen `sequence` | 639 098 | 1 231 | 1 751 | 2 067 | 72,74 |
| GELECTRA, gleiche Lernrate | – | 1 045 | 1 523 | 1 769 | 52,99 |
| GELECTRA, höhere Rate am Ausgang | – | 1 273 | 1 848 | 2 104 | 71,42 |

Kontakte zählen belegte Eingangs-Ausgangs-Paare des jeweiligen
Rollenlesers. Die vorgeschaltete Absichtsstufe ist bei allen
NERVA-Zeilen gleich und trifft 2 424 Anfragen. Die beiden
unabhängig angepassten [GELECTRA-Läufe](REFERENCE.md) treffen
2 490 und 2 520 Absichten. Keiner liefert Signale an NERVA.

Im geplanten Hauptvergleich gewinnt `joint` gegenüber den Nachbarn
124 Anfragen und verliert 61. Die Differenz beträgt +2,12
Prozentpunkte [ +1,24 bis +3,02 ]. Mit strenger Trennung sind es
1 664 gegenüber 1 602. Schon das reine Hinzufügen der geschätzten
Absicht erreicht +1,75 Punkte [ +1,01 bis +2,53 ] bei **weniger**
belegten Kontakten als mit Nachbarn allein. Der Zusatznutzen der
gemeinsamen Kanäle darüber hinaus liegt bei +0,37 Punkten
[ −0,24 bis +0,94 ]. Die Zahl belegter Kontakte ergibt sich aus
dem Lernverlauf. Die Eingangsanzahl ist nicht konstant.

Im trainierten Sequenzleser sinkt die Zahl vollständiger Treffer
von 1 751 auf 1 607 bei gekappten Übergängen, auf 1 556 mit
lokaler Wahl ohne Grammatik und auf 1 375 bei Weitergabe der
Absicht einer anderen Anfrage an die Rollenstufe. Die zur
Bewertung verwendete Absicht bleibt im letzten Versuch unverändert.
Trotzdem gewinnt die Sequenzstufe allein nicht gegen `joint`.
Die vorab ausgewählte NERVA-Stufe liegt 62 Treffer hinter der
stärkeren Referenz, −2,08 Punkte [ −3,49 bis −0,61 ].

## 3 · Wie viel bringt die gemeinsame Ausgaberegel?

Die [Mischung](INTEGRATION.md) entstand nach dem Hauptvergleich.
Die [zusätzliche Kontrolle](DECODER.md) für GELECTRA folgte nach
Kenntnis dieser Ergebnisse. Beide Nachversuche wählen die konkrete
Einstellung über die Entwicklung. Für künftige Bestätigung ist
frisches Material nötig.

| Ausgaberegel | Entwicklung | Test vollständig | Streng vollständig | Rollen exakt | Mikro-F1 in % |
| --- | ---: | ---: | ---: | ---: | ---: |
| `joint` mit Grammatik und Verschiebung | 1 277 | 1 811 | 1 688 | 2 115 | 73,63 |
| `sequence` mit Verschiebung | 1 253 | 1 791 | 1 667 | 2 091 | 72,82 |
| **NERVA kombiniert** | **1 294** | **1 839** | **1 714** | **2 150** | **74,91** |
| GELECTRA lokal | 1 273 | 1 848 | 1 725 | 2 104 | 71,42 |
| GELECTRA mit Grammatik | 1 294 | 1 869 | 1 746 | 2 130 | 73,26 |
| **GELECTRA nach Entwicklungswahl** | **1 310** | **1 861** | **1 739** | **2 129** | **73,45** |

Bei NERVA kommen 75 % der Wortwerte aus `joint` und 25 % aus
`sequence`, einschließlich anteiliger Übergänge. Vom Ausgang
ohne Rolle werden 0,125 abgezogen. Die Kombination benötigt
1 385 864 Kontaktpaare in beiden Rollenstufen. Gegen die ebenfalls
angepasste `joint`-Stufe gewinnt sie 44 und verliert 16 Fragen,
+0,94 Punkte [ +0,47 bis +1,45 ]. Der Zugewinn von 53 Treffern
gegenüber dem ursprünglichen `joint` enthält auch den Effekt
der neuen Ausgaberegel. Bei GELECTRA wählt die Entwicklung nur
den zweiten Lauf mit einer Verschiebung um +0,125 in normierten
Einheiten. Auf dem Test wäre die unverschobene Einstellung
acht Treffer besser. Sie wurde nicht nachträglich ausgewählt.

Die kombinierte NERVA-Variante gewinnt gegenüber der ausgewählten
Referenz 244 Fragen und verliert 266. NERVA erkennt 2 083 von 2 824
Spannen bei 2 737 Vorschlägen. GELECTRA erkennt 2 065 bei 2 799.
Der F1-Abstand von +1,47 Punkten [ +0,12 bis +2,83 ] schrumpft
in der strengen Menge auf +1,39 [ −0,02 bis +2,73 ].
Gegen die ursprüngliche lokale GELECTRA-Ausgabe lag der F1-Abstand
noch bei +3,49 Punkten [ +2,09 bis +4,94 ] und der Abstand für
ganze Anfragen bei −0,30 [ −1,75 bis +1,15 ].

### Wo gehen ganze Anfragen verloren?

| Korrekte Absicht | Fälle | NERVA vollständig | GELECTRA vollständig | Differenz |
| --- | ---: | ---: | ---: | ---: |
| Beide | 2 305 | 1 754 | 1 715 | +39 |
| Nur NERVA | 119 | 85 | 0 | +85 |
| Nur GELECTRA | 215 | 0 | 146 | −146 |
| Keine | 335 | 0 | 0 | 0 |
| Summe | 2 974 | 1 839 | 1 861 | −22 |

Bei übereinstimmend richtiger Absicht liegt NERVA vorn. Die übrigen
Gruppen ergeben zusammen −61. Das ist eine Zerlegung beobachteter
Ausgaben. Ein anderer Absichtsleser würde auch die folgenden
Rollenwerte ändern. Die Tabelle sagt seinen Effekt nicht voraus.

Bei Anfragen mit mindestens einer Angabe sind 1 131 gegenüber
1 130 vollständig. Auf 788 Spannen, deren Wortfolge im Lernen nie
als markierte Angabe vorkam, trifft NERVA nur 303, GELECTRA 367.
Bei 27 Vorkommen bisher ungesehener Kombinationen aus Absicht
und Rolle gelingen einschließlich richtiger Absicht 5
gegenüber 6. Die geringe Zahl lässt keine breite Aussage über
Rekombination zu.

## 4 · Mehr Plätze oder eine bessere Beobachtung?

Der [kontrollierte Versuch](UPDATE.md) verwendet 64 Wörter mit
unterschiedlichen beobachteten Rollen aus dem Lernmaterial.
Die Entwicklung ihrer Bedeutung ist konstruiert. Bei 32 soll
die frühere Rolle erhalten bleiben, bei 32 gilt die neue Rolle
künftig in beiden Kontexten. Jede der 32 Reihenfolgen wird mit
vertauschten Welten wiederholt. Bei wiederholter neuer Verwendung
sind die Lektionen der beiden Welten identisch. Bei Rückfrage
gibt es genau die richtige Information über die alte Verwendung.
Die beiden überprüften Kontexte sind vorgegeben.

64 Folgen × 6 Kapazitäten × 3 Speicherregeln × 4 Arten von
Beobachtung ergeben 4 608 Bedingungen. Die Grundvorhersage ist
hier abgeschaltet. Pro aktivem Platz gibt es drei Synapsen.
Eine Enthaltung bei einer der beiden geforderten Rollen ist ein
Fehler. Die Werte zählen im Mittel Wörter mit **beiden** richtigen
Antworten aus 64, unabhängig von der Zusatzfrage zum dritten Kontext.

| Plätze | Immer getrennt, alte Verwendung geprüft | Konflikt und Prüfung | Mittlere Ablehnungen bei Konflikt und Prüfung |
| ---: | ---: | ---: | ---: |
| 64 | 0 | 32 | 64 |
| 65 | 1 | 33 | 62,5 |
| 80 | 16 | 48 | 32,5 |
| 96 | 32 | 64 | 0,5 |
| 97 | 33 | 64 | 0 |
| 128 | 64 | 64 | 0 |

Beim vorgesehenen Vergleich mit 97 Plätzen erreicht gemeinsames
Überschreiben mit Prüfung 32, Trennung 33 und die Konfliktregel
64 von 64 in jeder Folge. Bei der Konfliktregel bleiben ohne
dritte Beobachtung oder bei Wiederholung der neuen Verwendung
null vollständig richtige Paare. Die frühere Antwort wird bei
offener Prüfung absichtlich zurückgehalten. Bei Prüfung der
früheren Verwendung für eine zufällige Hälfte sind es 26,80.
Im dritten Kontext trifft die Konfliktregel mit vollständiger
Prüfung alle 64 gesetzten Erwartungen. Die Erwartung einer
Enthaltung bei Mehrdeutigkeit ist hier Teil des Modells.

Die dritte Lektion wird im Prüfversuch auch bei abgewiesenem
Zweitplatz angeboten. Bei 96 Plätzen kann sie den richtigen
Endwert wiederherstellen, wenn zuletzt ein gemeinsamer Wechsel
auftritt. Für die garantierte **Aufnahme aller Zwischenzustände**
ist ein zusätzlicher Platz nötig. Am Ende sind 96 belegt,
die Spitze bei voller Aufnahme liegt je nach Folge bei 96 oder 97.

### Lean und seine Grenze

`Research.RoleMemory` enthält 25 geprüfte Sätze, KM-675 bis KM-699.
Im binären Modell bleibt die neue Verwendung in beiden Welten
gleich. Ohne weitere Hinweise kann kein deterministischer
Leser in beiden Fällen die alte Rolle sicher bestimmen.
Bei gleicher Gewichtung beider Welten und Kontexte sowie
identischer Verteilung der alten Antwort sind im Mittel höchstens
drei Viertel der **einzelnen** Entscheidungen richtig.
Die Paarmetrik oben ist eine andere Größe.

Eine verlässliche Beobachtung des alten Kontexts reicht im Modell
zur Trennung oder Freigabe. Nach Aufbau zweier getrennter Einträge
gilt das bestehende Kriterium G9 mit Abstand eins für alle
zugelassenen Folgen aus Pausen und Revisionen des zweiten Eintrags.
Bei nacheinander abgeschlossenen Konflikten entspricht der
zusätzliche Spitzenbedarf exakt den dauerhaft belegten Zusatzplätzen
vor der letzten Aufnahme plus eins. Das belegt weder die Zuverlässigkeit
einer Rückmeldung noch G9 für den vollständigen Sprachleser.

## 5 · Wo Korrekturen bei natürlichen Anfragen schaden

Die folgenden Eingriffe verwenden den ursprünglichen `joint`-Leser
mit 1 786 Treffern vor der Änderung. In der Entwicklung zählt der
erste Fehler pro Wort und geschätzter Absicht. Bei Konflikt dient
der erste verfügbare Entwicklungsbeleg zum früheren Kontext als
Rückmeldung. Das ist keine neue unabhängige Quelle. Für alle
drei Regeln ist der resultierende Unterricht identisch. Pro Lauf
stehen 256 Plätze zur Verfügung.

| Regel | Lektionen | Belegt | Abgewiesen | Geänderte Wortausgaben | Gewonnen | Verloren | Vollständig |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Gemeinsam | 944 | 256 | 539 | 4 380 | 2 | 1 327 | 461 |
| Getrennt | 944 | 256 | 677 | 554 | 6 | 280 | 1 512 |
| Konflikt und Prüfung | 944 | 256 | 657 | 3 233 | 6 | 1 152 | 640 |
| Gemeinsam, 128 Wörter | 245 | 128 | 0 | 2 746 | 3 | 1 049 | 740 |
| Getrennt, 128 Wörter | 245 | 211 | 0 | 485 | 6 | 241 | 1 551 |
| Konflikt und Prüfung, 128 Wörter | 245 | 194 | 0 | 899 | 6 | 441 | 1 351 |

In der begrenzten Variante passt der gesamte Unterricht und die
Leistung sinkt weiterhin. Zusätzliche freie Plätze allein lösen
den beobachteten Schaden nicht. Die Auswahl nur nach Fehlern
begünstigt Ausnahmen. Viele Kontexte eines Wortes erhalten
keine eigene Rückmeldung.

Im nachträglichen Adressvergleich ergeben Wort, vermutete
Absicht und bisheriger Rollenkanal zusammen 1 513 Treffer.
Mit mindestens zwei verschiedenen Entwicklungstexten und
einstimmigem Ziel bleiben nur sieben zugelassene Einträge.
Eine Frage wird gewonnen, vier gehen verloren. Die Bindung
an Wortfolge und Position nimmt 256 von 1 045 Lektionen an.
Sie verändert zwei Antworten, beide zum Guten, und lässt
alle 2 831 streng getrennten Anfragen unverändert.
Der Nutzen beschränkt sich in diesem Versuch auf Wiederholungen.

## 6 · Reichweite im kombinierten Werkzeug

Der [zusätzliche Anwendungsversuch](APPLICATION.md) überprüft
zuerst alle 2 974 gespeicherten Antworten des gemischten Lesers.
Beide Speicher bekommen dann dieselben 702 Korrekturen ohne
Fortsetzungen. Es gibt keine zusätzlichen Antworten auf Rückfragen.

| Adresse | Abgewiesen | Geänderte Anfragen | Gewonnen | Verloren | Vollständig | Streng vollständig |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Keine Korrektur | – | 0 | – | – | 1 839 | 1 714 |
| Satz und Position | 446 | 1 | 1 | 0 | 1 840 | 1 714 |
| Übertragbare Wortregel | 372 | 1 573 | 7 | 982 | 864 | 794 |

Die Wortregeln lösen 20 Rückfragen aus. 73 Testantworten enthalten
mindestens eine offene Verwendung. Dort zählt die vorläufige
Modellantwort. Auf unbekannten Wortfolgen gibt es sechs Gewinne
und 926 Verluste. Mit Satzbindung ändert sich dort keine einzige
Ausgabe. Beide Speicher sind zuletzt voll. Die unterschiedlichen
Ablehnungszahlen gehören zum Verhalten der jeweiligen Regel.
Deshalb setzt das [Werkzeug](README.md) die Übertragung nur auf
ausdrücklichen Wunsch ein. Ein Neustarttest prüft das Beantworten
einer offenen Rückfrage mit persönlichen Beispielen.

**Nächste prüfbare Frage.** Kann die Rollenstufe zwischen zwei
plausiblen Absichten unterscheiden, ohne bereits richtige Anfragen
zu beschädigen? Dazu die beiden Absichtsangebote und das
Kontaktbudget festhalten, das Rücksignal getrennt abstellen und
auf bisher unbenutzten Anfragen auch die neu entstandenen Fehler
zählen.
