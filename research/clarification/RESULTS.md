# NERVA · Was eine zweite Formulierung ändert

**Mit einer zweiten Beschreibung für ein Fünftel der Fälle stieg
die Trefferquote von 78,88 auf 82,77 Prozent.** Das gelang mit
dem Abstand zwischen den zwei stärksten Ausgängen. Der erwartete
Vorteil einer zusätzlich gelernten Nutzenschätzung blieb aus.
Bei mehrdeutigen Eingaben hängt der Wert des Hinweises auch
davon ab, ob der Speicher die neuen Unterscheidungen halten kann.

[Anwendung](README.md) · [Versuchsplan](PLAN.md) ·
[Wiederholung und Dateien](REPRODUCE.md) · [Quellkontrolle](ORIGIN.md)

## 1 · Zusätzliche Information kostet Speicher

Die deutsche MASSIVE-Lernmenge enthält 31 Zeilen in 14 Gruppen
mit identischer normalisierter Wortfolge und verschiedenen
Zielkategorien. Eine feste Antwort pro Gruppe kann höchstens
17 dieser 31 Fälle richtig zuordnen. In 13 Gruppen gibt es zu
insgesamt 27 Zeilen je eine eindeutig zuordenbare zweite deutsche
Fassung der englischen Quelle. Alle 27 erfüllen auch die
strengere Quellkontrolle in Abschnitt 2. Hier ist die MASSIVE-Fassung
der erste Text. Die Reihenfolge ist gegenüber Abschnitt 2
umgekehrt. Bei der Auswahl der Konflikte waren die Ziele bekannt.

Der [Größenvergleich](CAPACITY.md) setzt den Grundausgang
stumm. Alle 27 Fälle werden unterrichtet und aus dem Speicher
abgefragt. Die Tabelle zeigt Treffer im Mittel über dieselben
32 Lernreihenfolgen, jeweils mit dem theoretisch besten Wert
bei dieser Größe. Die Verteilung der Zielklassen ist nur der
Obergrenze und dem Unterricht zugänglich. Die Abfragen enthalten
keine Zielwerte.

| Plätze | Erster Text | Grenze | Mit Hinweis | Grenze |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 0 | 0 | 0 | 0 |
| 4 | 5,16 | 7 | 4,63 | 5 |
| 8 | 9,91 | 11 | 8,91 | 9 |
| 12 | 14,19 | 15 | 13,00 | 13 |
| 13 | 15,19 | 16 | 14,00 | 14 |
| 14 | 15,19 | 16 | 15,00 | 15 |
| 16 | 15,19 | 16 | 17,00 | 17 |
| 20 | 15,19 | 16 | 21,00 | 21 |
| 24 | 15,19 | 16 | 25,00 | 25 |
| 256 | 15,19 | 16 | 25,00 | 25 |

Es gab 18 Größen und je 34 Reihenfolgen einschließlich
Originalfolge und Umkehrung. Eine Kopie des ersten Texts auf
der zweiten Rolle änderte in keinem Lauf Trefferzahl, Abdeckung
oder Verdrängungen. Ab 13 Plätzen sind alle 13 ersten Codes
belegbar. Die lokale Regel erreicht dann je nach Reihenfolge
14 bis 16 Treffer in den 32 Permutationen. In Originalfolge
sind es 15 und in umgekehrter Folge 16.

Die zweite Fassung erhöht die Zahl verschiedener Schlüssel
auf 24. Bei acht Plätzen bleiben bei ihr im Mittel 18,09 der
27 Fälle ohne richtigen Abruf. Zwei fehlen wegen weiterhin
mehrdeutiger Schlüssel, 16 wegen des Platzlimits und 0,09
wegen der Belegung. Mit 24 Plätzen bleiben nur die ersten zwei.
Bei knapper Kapazität kann sich eine gröbere Einteilung lohnen,
da ein Eintrag dann mehrere gleich beschriftete Fälle abdeckt.
Die Zahl der Eingänge und Synapsen pro Eintrag ist variabel.

Im künstlichen Kontrollsatz mit genau zwei Bedeutungen je
Anfangstext bleiben bei 14 Plätzen beide Verfahren bei 14
von 28 Treffern. Bei 28 Plätzen erreicht nur das vollständige
Paar 28. Das ist der Abruf gelernter Beispiele. Die vielen
Reihenfolgen erhöhen die Zahl unabhängiger Sätze nicht.

Die fünf Lean-Sätze KM-670 bis KM-674 in
`Research.Model.Clarification` begründen diese Diagnose.
Ein Platz trägt höchstens die Häufigkeit der häufigsten Klasse
seines Codes bei. Bei gleicher Platzzahl sind die höchsten
dieser Werte gemeinsam erreichbar, wenn jeder Platz seine
häufigste Klasse ausgeben darf. Perfekter Abruf verlangt genau
zwei Bedingungen. Alle beobachteten Codes passen hinein und
jeder hat ein eindeutiges Ziel. Die Aussage gilt für einen
festen Gedächtniszustand mit Enthaltung ohne Eintrag.

## 2 · Welche Anfragen verdienen einen zweiten Blick?

Der [deutsche Leser](../allocation/RESULTS.md) bleibt
eingefroren. Für jedes Paar A und B liegt eine Lokalisierung aus
[MASSIVE](https://aclanthology.org/2023.acl-long.235/) und eine
[DeepL-Übersetzung](https://huggingface.co/datasets/deutsche-telekom/NLU-Evaluation-Data-en-de)
mit übereinstimmender englischer Spalte `answer_normalised` vor.
A ist die Übersetzung, B die Lokalisierung. Die Partner können
sich in Eigennamen und Bedeutung unterscheiden. Die simulierte
Rückfrage gibt B frei. Es gab keine interaktiven Gespräche mit
Versuchspersonen. Die ursprüngliche deutsche Prüfmenge wurde
bereits vor dieser Untersuchung ausgewertet.

Nach den Ausschlüssen bleiben 8 144 Lernpaare, 1 364
Entwicklungspaare und 2 031 Prüfpaare. Für die Rückfragezellen
liefern acht getrennte Lernläufe Vorhersagen für jeweils
ausgelassene Gruppen. Gleich gewichtete Potenziale aus A und B
gewinnen auf diesen Gruppen mit 6 790 gegenüber 6 438 Treffern
auf A allein. 505 Verbesserungen und 153 Verschlechterungen
speisen zusammen mit den anderen Ereignissen 2 698 lokale
Empfangskanäle. Bei 272 Rückfragen auf der Entwicklung gewinnt
der Abstand mit netto 43 Treffern vor der Nutzenschätzung mit
36 und der Risikoschätzung mit 35.

| Auswahl im Test | Fragen | Richtig von 2 031 | Gewonnen | Verloren |
| --- | ---: | ---: | ---: | ---: |
| Nur A | 0 | 1 602 | 0 | 0 |
| Abstand, 5 % | 101 | 1 630 | 34 | 6 |
| Abstand, 10 % | 203 | 1 653 | 61 | 10 |
| **Abstand, 20 %** | **406** | **1 681** | **99** | **20** |
| Gelernter Nutzen | 406 | 1 680 | 101 | 23 |
| Gelerntes Fehlerrisiko | 406 | 1 676 | 94 | 20 |
| Feste zufällige Reihenfolge | 406 | 1 624 | 29 | 7 |
| Abstand, 40 % | 812 | 1 695 | 126 | 33 |
| Beide Texte immer | 2 031 | 1 699 | 131 | 34 |

B allein erzielt 1 631 Treffer. Eine exakte Kopie von A ändert
keine Wahl. Die Abstandsregel bei 406 Fragen erfasst 250
von 429 anfänglichen Fehlern. Sie ändert 173 Entscheidungen.
Von den 250 erfragten Fehlern lassen sich 99 auf diesem Weg
berichtigen. Wer den Erfolg jeder möglichen Rückfrage vorher
kennt, könnte bei 406 Fragen 1 733 Treffer erreichen.

* **Hauptvergleich**. Der gelernte Nutzen gewinnt gegenüber der
  Abstandsregel 13 und verliert 14 Fälle. Differenz −0,05
  Prozentpunkte, gepaartes 95-%-Intervall −0,54 bis +0,44.
  Die Hypothese eines Vorteils wird nicht gestützt.
* **Nutzen der Auswahl**. Der Abstand gewinnt gegenüber A
  +3,89 Punkte, Intervall +2,86 bis +4,92. Gegenüber der
  festen zufälligen Auswahl +2,81 Punkte, +1,82 bis +3,79.
* **Referenz**. Das [angepasste GELECTRA-Modell](../allocation/ENCODER.md)
  aus Epoche elf erreicht 1 555 auf A, 1 706 auf B und 1 678
  mit eigenem Abstand bei 406 Fragen. Die Differenz NERVA minus
  GELECTRA beträgt +0,15 Punkte, Intervall −1,48 bis +1,82.
  Bei beiden Texten für alle Fälle erreicht GELECTRA 1 741
  gegenüber 1 699. Es ist kein allgemeiner Vorteil belegt.

Je Intervall 4 000 Wiederziehungen ganzer Paare mit festgehaltenen
Entscheidungen. Unterschiede zwischen Lernläufen, eine neue
Rangfolge bei neuer Stichprobe und andere Aufgabenfamilien sind
dadurch nicht erfasst. Eine gute Auswahl im Mittel erfüllt
auch nicht die vollständige Fehlertrennung aus Ziel G19.

### Empfindlichkeit gegenüber der Zuordnung der Texte

Die Telekom dokumentiert als Grundlage der Übersetzung die
Spalte `answer`. Deren Wortfolge weicht bei 373 der 2 031
Prüfpaare von der abgeglichenen Spalte ab. Für die
[nachträgliche Kontrolle](ORIGIN.md) mussten beide mit der
englischen MASSIVE-Wortfolge übereinstimmen. Wir behielten
alle bisherigen Ausschlüsse bei. Mit 6 801 Lernpaaren und
1 151 Entwicklungspaaren wurden NERVAs Rückfragezellen,
Mischgewicht und Auswahl erneut bestimmt. Das allgemeine
Modell blieb unverändert. Die GELECTRA-Potenziale und das
Gewicht eins aus der ersten Auswertung blieben ebenfalls fest.

* Auf 1 658 verbleibenden Paaren steigt NERVA mit 331
  Abstandsfragen von 1 295 auf **1 362 Treffer**, also von
  78,11 auf 82,15 %. 82 Antworten werden richtig und 15
  verlieren ihre Richtigkeit. Der Unterschied beträgt +4,04
  Punkte mit gepaartem Intervall von +2,90 bis +5,19.
* Bei gleichem Aufwand erreicht die gelernte Nutzenschätzung
  ebenfalls 1 362 Treffer. Jeweils elf Fälle gelingen nur einer
  der beiden Regeln. Das gelernte Risiko erreicht 1 358 und
  die zufällige Reihenfolge 1 315. Ohne Beschränkung sind es
  1 376 für NERVA.
* GELECTRA erreicht 1 352 mit 331 Fragen und 1 407 mit allen
  Zweittexten. Bei gleichem Aufwand liegen die Unterschiede
  zwischen den Modellen bei +0,60 Punkten für NERVA mit einem
  Intervall von −1,33 bis +2,53. Auch hier bleibt die Rangfolge
  unsicher. Der Ausschnitt überlappt den ersten Test vollständig.

Die Prüfung bestätigt alle 27 Zeilen aus Abschnitt 1. Die
übrigen Zusatzprüfungen und das Werkzeug behalten ausdrücklich
ihre ursprüngliche Auswahl und Konfiguration.

## 3 · Wie stark schaden vertauschte Hinweise?

Die [Zusatzprüfung](ALIGNMENT.md) verwendet dieselben 406
Anfragen. Ein verworfener Hinweis belässt hier die erste Wahl.
Die Zahlen sind Endtreffer auf allen 2 031 Fällen. Die 32
Vertauschungen nutzen verschiedene deterministische Reihenfolgen.
Die ähnlichste andere Zweitfassung kann die Zielklasse teilen.

| Prüfung | Passend | Fest vertauscht | Mittel über 32 | Ähnlicher Fremdtext |
| --- | ---: | ---: | ---: | ---: |
| Alle zulassen | 1 681 | 1 497 | 1 494,38 | 1 622 |
| Wortüberschneidung | 1 681 | 1 497 | 1 494,38 | 1 622 |
| Buchstabengruppen | 1 677 | 1 597 | 1 599,59 | 1 616 |
| **Kosinus der Ausgänge** | **1 674** | **1 585** | **1 594,00** | **1 623** |
| Gelernte Wortverbindungen | 1 680 | 1 574 | 1 580,34 | 1 618 |
| Unterricht vertauscht | 1 681 | 1 497 | 1 494,38 | 1 622 |
| Verbindungen und Buchstaben | 1 679 | 1 594 | 1 599,22 | 1 615 |

Die Wortschaltung bildet aus 8 516 Wörtern 177 237 positive
gerichtete Verbindungen nach Abzug der Grundhäufigkeit. Die
Wortüberschneidung und die vertauscht unterrichtete Schaltung
lassen bei ihrer jeweiligen Schwelle alle Antworten durch.
Der Kosinus gewann auf der Entwicklung unter der angenommenen
Mischung von 80 % passenden und 20 % vertauschten Hinweisen.
Von den 406 Testantworten lässt er 386 passende und 62 fest
vertauschte durch. Bei den 32 Vertauschungen bleiben 1 586
bis 1 600 Treffer. Der gewählte Schutz ist fehlbar. Andere
Regeln sind auf einzelnen Testbedingungen günstiger.

## 4 · Was die lokale Anwendung tatsächlich ausgibt

Für einen laufenden Dialog ist die Rangfolge aller künftigen
Anfragen unbekannt. Die erste Schwelle liegt bei einem Abstand
unter 0,2663968205. Der Kosinus muss mindestens 0,3057899424
erreichen. Beide Grenzen stammen aus der Entwicklung.
Mit dieser Regel entstehen 420 Fragen, davon 398 mit verwerteter
Antwort. Beim vorläufigen Beibehalten der ersten Wahl wären
1 673 Endtreffer möglich. Die ungeschützte Summe ergäbe 1 682.

Eine nachträgliche Änderung am Werkzeug lässt fragliche
Zuordnungen ausdrücklich offen. Bei 22 Enthaltungen entfallen
20 ursprünglich falsche und zwei ursprünglich richtige
Einschätzungen. Es bleiben **1 671 richtige von 2 009
ausgegebenen Zuordnungen**, 82,27 % bezogen auf alle 2 031
Anfragen. Bei der festen Vertauschung bleiben 358 offen und
1 443 von 1 673 ausgegebenen Zuordnungen richtig. Die Wahl,
Enthaltungen gesondert anzuzeigen, folgte auf einen missglückten
Dialogversuch. Dies ist eine nachträgliche Prüfung des Werkzeugs.

## 5 · Wann hilft ein ausdrücklich gelernter Kontext bei neuen Texten?

Die [Kontextprüfung](CONTEXT.md) baut 28 künstliche Paare für
die 14 Konfliktgruppen. Die jeweils zwei Bedeutungen sind
ausdrücklich gelehrt. Beide Unterrichtsfolgen erhalten nach
Neustart alle 28 Einträge. Neue Hinweise stammen aus der
strengen deutschen Prüfung. 1 207 verschiedene Hinweise liefern
durch Mehrfachnutzung 2 303 Abfragen in passenden Gruppen.

| Entscheidung | Richtig | Ausgegeben | Mittel über Gruppen und beide Bedeutungen |
| --- | ---: | ---: | ---: |
| Anfangstext | 1 186 | 2 303 | 50,00 % |
| Hinweis | 1 686 | 2 303 | 71,88 % |
| Summe beider | 1 989 | 2 303 | 84,43 % |
| Erzwungene Zweierwahl | 2 176 | 2 303 | 93,22 % |
| Vorsichtige offene Wahl | 1 454 | 1 484 | 61,79 % |

Die letzte Spalte zählt Enthaltungen als fehlende Treffer.
Die vorsichtige Variante beantwortet 64,44 % der passenden
Abfragen und liegt bei 97,98 % der ausgegebenen Zuordnungen
richtig. Unter 896 Abfragen außerhalb der beiden Möglichkeiten
lässt sie drei falsche Entscheidungen durch. Diese Kontrolle
nutzt nur 75 verschiedene fremde Hinweise. Die erzwungene Wahl
scheitert dort definitionsgemäß immer. Die hohe Trefferquote
bei vorgegebenem Kandidatenpaar ist keine Messung freien
Sprachverständnisses.

## Folgerung

Die Untersuchung trennt drei Fehlerquellen experimentell.
Ein ununterscheidbarer Eingang begrenzt den besten Leser.
Ein unterscheidbarer Eingang braucht ausreichend viele Plätze.
Selbst bei genügend Platz kann eine zuletzt mitgeteilte
Minderheitsantwort die häufigere verdrängen. Ein sinnvoller
Folgeversuch würde bei gleichem Kontaktbudget nur solche
Kontexte trennen, bei denen widersprüchlicher Unterricht
auftritt. Er müsste dabei auch echte Änderungen einer früher
richtigen Antwort von dauerhafter Mehrdeutigkeit unterscheiden.
