# Wie gut wählt der Leser seine Zitate?

**Auf 1 190 deutschen XQuAD-Fragen gewinnt die zeitlich gekoppelte
Variante gegenüber dem separat trainierten additiven Leser 1,74
Wort-F1-Punkte.** Das gepaarte 95-Prozent-Intervall beträgt
[0,94, 2,55]. Bei 41 Fragen ist neu eine Antwort exakt, bei
12 geht ein exakter Treffer verloren. Der ältere NERVA-Leser
liegt deutlich zurück. Das veröffentlichte deutsche
GELECTRA-Vergleichsmodell liegt klar vor beiden neuen Varianten.

Die [Festlegung](PLAN.md) ging dem ersten Training voraus.
Die [Vergleiche mit anderen Modellen](COMPARISONS.md) sind
zusätzliche Kontrollen. Ergebnisse zur Frage, **wann eine
Antwort unterbleiben sollte**, stehen [hier](CHOICE.md).

## Hauptmessung mit gegebenem Absatz

Die 1 190 Fragen stammen aus 240 Absätzen in 48 Artikeln von
[XQuAD](https://github.com/google-deepmind/xquad). Nach
Vereinheitlichung von Großschreibung und Leerraum war keine
Frage und kein vollständiger Absatz identisch mit einer Frage
oder einem Absatz der GermanQuAD-Trainingsdatei. Das schließt
Ähnlichkeiten oder eine Vorbegegnung im Sprachvortraining nicht aus.

| Bedingung | Wort-F1 | Exakt¹ | Wörtlich | Exakt¹ als Anzahl |
| --- | ---: | ---: | ---: | ---: |
| Zeitlich gekoppelt | 62,16 | 39,50 | 38,57 | 470 |
| Getrennt trainierte Addition | 60,42 | 37,06 | 36,22 | 441 |
| Zeitlich trainiert, Verbindung ausgeschaltet | 59,49 | 36,22 | 35,46 | 431 |
| Zeitlich trainiert, Abfall ausgeschaltet | 59,01 | 35,97 | 35,21 | 428 |
| Bisheriger [gemeinsamer Leser](../context_memory/RESULTS.md) | 46,85 | 24,37 | 23,45 | 290 |
| [Veröffentlichtes GELECTRA-GermanQuAD](https://huggingface.co/deepset/gelectra-base-germanquad) | 69,18 | 46,55 | 46,05 | 554 |

¹ Das [Projektmaß](../passage_memory/measure.py) verwendet pro
Frage die beste Referenz, Kleinbuchstaben, Entfernen von
ASCII-Satzzeichen und der englischen Artikel a, an und the
sowie Vereinheitlichung von Leerraum. Exakt heißt hier
Gleichheit nach dieser Normierung. Wörtlich verlangt identische
Zeichen. Wort-F1 misst die Überlappung der Wörter unter
Berücksichtigung mehrfacher Vorkommen. Alle drei Maße sind mit
100 multipliziert. Es handelt sich um lokale Messungen mit
derselben Auswertung für alle Leser.

Bei **147** von 1 190 Fragen änderte sich das Zitat zwischen den
beiden ersten Trainings. Der Wort-F1-Wert stieg bei 80 und sank
bei 49. Die übrigen Änderungen behielten denselben Wert.
Die Differenz der exakten Treffer beträgt +2,44 Prozentpunkte
[1,27, 3,60]. Das Entfernen der Verbindung im zeitlich
trainierten Modell kostet 2,67 Punkte Wort-F1 [1,84, 3,55],
das Festhalten der Potenziale 3,15 [2,19, 4,13].
Der Abstand zum früheren Leser beträgt +15,31 [13,32, 17,26].
Darin stecken zugleich Änderungen am Encoder, der Zerlegung des
Textes und am Lernverfahren. Gegenüber dem veröffentlichten
Vergleich beträgt die Differenz −7,02 [−8,99, −5,09].

[Vertauscht man die Frage](SOURCE.md) zyklisch im selben Absatz,
ändert der zeitliche Leser in 1 149 von 1 187 vergleichbaren Fällen
sein Zitat. Gegen die ursprünglichen Belege sinkt der mittlere
Wort-F1-Wert von 62,26 auf 3,85. Das spricht dafür, dass die
Fragestellung tatsächlich in die Auswahl eingeht.

## Bekannte Aufgaben und Bildseiten

| Eingabe | n | Zeitlich | Additiv | Differenz [95-Prozent-Intervall] | Vorher | Exakte Treffer zeitlich / additiv |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [GermanQuAD](https://aclanthology.org/2021.mrqa-1.4/), Text | 2 204 | 74,92 | 74,25 | +0,67 [−0,12, 1,50] | 60,59 | 1 302 / 1 252 |
| [MLQA](https://aclanthology.org/2020.acl-main.653/), Deutsch | 4 517 | 55,92 | 54,65 | +1,27 [0,85, 1,70] | 45,87 | 1 492 / 1 397 |
| Bild, richtige Seite | 2 204 | 73,06 | 72,26 | +0,80 [0,01, 1,62] | 58,55 | 1 214 / 1 151 |
| Bild, gesuchte Seite | 2 204 | 69,15 | 68,47 | +0,68 [−0,05, 1,43] | 55,64 | 1 147 / 1 086 |

Die Bildbedingungen verwenden dieselben erkannten Abschriften
wie der [Seitenversuch](../visual_reader/RESULTS.md). Die Bilder
sind gesetzte GermanQuAD-Seiten in Adwaita Sans. Für die Suche
wurden die eingefrorenen Entscheidungen des früheren Lesers
unter 474 Seiten beibehalten. 2 054 Seiten waren richtig.
Wenn zusätzlich die Quelle stimmen muss, bleiben 1 146 exakte
Treffer für die zeitliche Variante, 1 085 für die Addition und
697 für den früheren Leser. Eine Seite mit falscher Herkunft
kann zufällig das richtige Zitat enthalten. Die 233 GermanQuAD-
Artikelgruppen sind aus früheren Untersuchungen bekannt. 204
kommen auch in der Lernmenge und 19 in der Entwicklungsmenge vor.
Die deutsche MLQA-Menge umfasst 2 525 Artikel.

## Kleine Stichproben mit einem generativen Modell

Das lokale Qwen2.5-Coder 7B erhielt dieselbe Frage und denselben
Text. Auf Bildseiten war dies die erkannte Abschrift. Die
[beiden Stichproben](COMPARISONS.md) haben unterschiedliche
Quellen und werden getrennt berichtet. Alle Antworten des
Vergleichs endeten regulär. Keine wurde gekürzt.

| Eingabe | n | Zeitlich | Qwen | Differenz Wort-F1 [95-Prozent-Intervall] | Exakt zeitlich / Qwen |
| --- | ---: | ---: | ---: | ---: | ---: |
| XQuAD, zwei Fragen pro Artikel | 96 | 62,14 | 64,24 | −2,09 [−9,89, 5,91] | 40 / 42 |
| Adwaita-Abschriften | 48 | 74,58 | 76,63 | −2,04 [−14,91, 9,96] | 27 / 20 |

Die Intervalle enthalten deutliche Unterschiede in beiden
Richtungen. Eine Gleichwertigkeit lässt sich daraus ebenso wenig
ableiten wie eine Aussage über freies Schreiben, Dialog,
Programmierung oder den Vergleich mit anderen aktuellen Modellen.

## Kontrolle der Messung

* Beide Hauptbedingungen verwenden dieselbe Initialisierung,
  10 541 Lernfragen, 977 Entwicklungsfragen und je 1 395
  Optimierungsschritte. Beim Lernen entstehen 11 151 Fenster,
  davon 95 ohne vollständiges Lernziel. Der Tokenisierer
  umschließt angeschnittene Unterwörter. Die 1 019
  Entwicklungsfenster bestimmen die Epoche. Die Testantworten
  bleiben bis zur Auswertung getrennt.
* Für die Addition bleiben die 32 zusätzlichen Ausgänge des
  Antwortkopfs ungenutzt. Alle Varianten speichern 109 363 234
  Parameter. Bei der Addition sind 24 608 der Parameter des
  Antwortkopfs ohne Einfluss auf das Lernziel.
  Das [dritte Training](HELD.md) kontrolliert diesen Unterschied.
* Die Intervalle verwenden je 2 000 gepaarte Ziehungen ganzer
  Artikel mit Zurücklegen und Startwert 11311. Große Artikel
  liefern dabei mehr Fragen. Mit gleichem Gewicht für jeden
  Artikel beträgt der XQuAD-Vorsprung gegenüber der Addition
  +1,41 Punkte. Nach Entfernen je eines Artikels bleibt er
  zwischen +1,53 und +1,85. Eine [zusätzliche Wortzählung](robustness.py)
  mit NFC, vollständiger Kleinschreibung per `casefold` und
  Unicode-Satzzeichen als Trenner ohne Artikelfilter ergibt
  +1,79. Beide Nachprüfungen erfolgten nach der Hauptmessung.
* Die Intervalle bilden die Variation über Artikel ab. Es gab
  nur einen Trainingsstart je Bedingung, keine Korrektur für
  die vielen Zusatzvergleiche und keine unabhängige Ziehung
  neuer Schriften für die Bildmessungen. Die Hauptprüfung ist
  der Wort-F1-Vergleich mit der Addition auf XQuAD.
* Der [Rust-Prozess](../examples/binding_read.rs) prüft
  Randwerte, behält die beiden besten Kandidaten und wertet
  ein Paar nur dann mit den Zellen aus, wenn eine obere Grenze
  den zweiten Platz noch erreichen kann. In 16 722 Fenstern
  des zeitlich trainierten Lesers blieben 1 761 140 von
  1 273 872 752 Paaren für die Zellauswertung. Identische
  Bildfragen mit derselben gewählten Quelle werden nur einmal
  gezählt. Der [Nachlauf](audit.py) spielte alle Ströme erneut
  ab, prüfte die Zitate, rechnete alle Paare in doppelter
  Genauigkeit und die engen Spitzenplätze zusätzlich in
  Ganzzahlen nach. Kein Gewinner wich ab. Das ist eine
  Übereinstimmung auf diesen Daten. Die [Lean-Rechnung](../../../NERVA_Math/research/investigations/BindingReader.md)
  beweist die lokale Schranke für ganzzahlige Ströme und die
  Darstellungsgrenzen, ohne die gesamte Implementierung oder
  die Sprachverarbeitung zu verifizieren.
* Bei 66 von 1 190 Fragen unterschied sich der gewählte Anfang
  vom stärksten alleinigen Anfangsstrom für dasselbe Ende.
  In 65 Fällen kehrte sich die Rangfolge für ein anderes Ende
  strikt um. Der Median der aus vier Wertungen abgeleiteten
  unteren Grenze für den gleichmäßigen Fehler einer additiven
  Annäherung war 0,17674. [Festlegung und Definition](INTERACTION.md)
  beziehen sich auf dieselbe Frage und dasselbe Fenster.

## Gleich viele aktive Gewichte

Nach Kenntnis der ersten Ergebnisse folgte das [dritte Training](HELD.md).
Auch hier werden 16 Anfangsströme und 16 Endgewichte gelernt.
Sie werden ohne Abfall multipliziert. Die Startwerte, die aktive
Parameterzahl und die Lernreihenfolge stimmen mit dem zeitlichen
Training überein. Alle drei Trainings erreichten ihre beste
Entwicklungsleistung im dritten Durchgang.

| Training | Entwicklung 1 | Entwicklung 2 | Entwicklung 3 | Exakt¹ im dritten Durchgang |
| --- | ---: | ---: | ---: | ---: |
| Zeitlich | 60,15 | 66,07 | 67,57 | 44,32 |
| Addition | 61,98 | 66,77 | 67,56 | 43,09 |
| Konstant | 61,00 | 66,11 | 68,01 | 44,01 |

Wir lesen die unveränderten Gewichte beider gekoppelter Trainings
jeweils mit und ohne Abfall aus. Die vier mittleren Spalten zeigen
Wort-F1. Die Differenz rechts bezieht sich auf die zwei zur
jeweiligen Auslese passend trainierten Modelle.

| Satz | Zeitlich gelernt und gelesen | Zeitlich gelernt, konstant gelesen | Konstant gelernt, zeitlich gelesen | Konstant gelernt und gelesen | Zeitlich minus konstant [95-Prozent-Intervall] |
| --- | ---: | ---: | ---: | ---: | ---: |
| XQuAD | 62,16 | 59,01 | 61,93 | 60,73 | +1,43 [0,55, 2,32] |
| GermanQuAD | 74,92 | 73,67 | 74,99 | 74,81 | +0,11 [−0,72, 0,95] |
| MLQA | 55,92 | 53,90 | 55,73 | 54,71 | +1,21 [0,72, 1,70] |

**Der zeitabhängige Faktor hilft hier vor allem beim Auslesen.**
Selbst mit konstant gelernten Gewichten bringt der nachträgliche
Abfall auf XQuAD +1,20 Punkte [0,60, 1,89] und auf MLQA +1,02
[0,70, 1,36]. Bei identischer zeitlicher Auslese liegt der
Unterschied der Trainings auf XQuAD bei +0,23 [−0,54, 1,03],
auf GermanQuAD bei −0,07 [−0,68, 0,56] und auf MLQA bei +0,19
[−0,21, 0,57]. Ein eigener Nutzen des zeitlichen Faktors
**während des Lernens** ist damit nicht gesichert.

Jeder Vergleich in diesem Abschnitt ist nachträglich und hat nur
einen Trainingsstart. Die Ergebnisse können unter anderem mit der
Länge typischer Antworten zusammenhängen. Eine andere Realisierung
derselben Abstandsgewichtung könnte dieselbe Rangfolge erzeugen.
Die Versuche begründen keine biologische Notwendigkeit eines
bestimmten Zelltyps und keine Überlegenheit in anderen Aufgaben.

## Reicht eine Präferenz für die Länge?

Eine [nachträgliche Kontrolle](LENGTH.md) ersetzt für jede
Länge in jedem Fenster den zeitabhängigen Zusatzwert durch
den Mittelwert aller gleich langen Paare. Grundströme und
leere Alternative bleiben gleich. Die [analytische Rechnung](length.py)
stimmte vor der Mittelung in jedem Fenster mit dem Gewinner der
Zellrechnung überein. Beide Trainings werden hier mit zeitlichem
Abfall **ausgelesen**.

| Lernbedingung | Satz | Einzelne Paare | Nur Mittelwert je Länge | Vorsprung der Paarung [95-Prozent-Intervall] |
| --- | --- | ---: | ---: | ---: |
| Zeitlich | XQuAD | 62,16 | 59,93 | +2,23 [1,45, 3,10] |
| Zeitlich | MLQA | 55,92 | 54,49 | +1,43 [1,00, 1,86] |
| Zeitlich | GermanQuAD | 74,92 | 74,45 | +0,47 [−0,17, 1,14] |
| Konstant | XQuAD | 61,93 | 61,20 | +0,73 [0,32, 1,16] |
| Konstant | MLQA | 55,73 | 55,13 | +0,60 [0,36, 0,84] |
| Konstant | GermanQuAD | 74,99 | 75,05 | −0,06 [−0,51, 0,37] |

Auf XQuAD trägt der reine Mittelwert beim zeitlichen Training
gegenüber der vollständigen Abschaltung der Kopplung +0,44
Punkte [0,14, 0,75] bei. Die konkrete Paarung verbessert das
Ergebnis um weitere 2,23 Punkte. Bei beiden Trainings reicht
die hier verwendete Längenpräferenz auf XQuAD und MLQA nicht
aus, um den gesamten Vorsprung zu erklären. Andere von der
Länge abhängige Regeln sind damit nicht ausgeschlossen.
