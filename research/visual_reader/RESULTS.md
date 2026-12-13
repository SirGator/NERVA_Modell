# Welcher Teil einer Antwort aus einem Bild gelingt?

12. Dezember 2026 · [Versuchsplan](PLAN.md) · [Wiederholung](REPRODUCE.md)

**Bei einer bekannten Schrift verlor der Hauptleser gegenüber
sauberem Text 0,37 Punkte Wort-F1. Bei der bis zum Test unbenutzten
Schrift Adwaita Sans kostete die Bildabschrift 2,12 Punkte. Wenn er
auch die Seite finden musste, verlor er weitere 2,91 Punkte.**
Häufig war die richtige Seite offen und die Auswahl der Antwort
trotzdem falsch. Selbst aus sauberem Text und mit vorgegebener
Seite stimmten nur 818 von 2 204 Antworten exakt mit einer
normalisierten Referenz überein.

## Was wurde gemessen?

Die Aufgabe ist an [Dokumentfragen wie DocVQA](https://arxiv.org/abs/2007.00398)
angelehnt. Die Zahlen stammen aus einem eigenen, einfacheren Aufbau.
Die 474 Absätze zu allen 2 204 Testfragen aus
[GermanQuAD](https://aclanthology.org/2021.mrqa-1.4/) wurden
mit vereinheitlichtem Leerraum in drei Schriften gesetzt.
Das ergibt 1 422 einspaltige Rasterbilder mit insgesamt 34 800
Zeilen. Die Texte enthalten je Schrift 918 444 Zeichen einschließlich
Leerzeichen. Jede Frage liegt als Text vor. Weder der Dateiname
noch die richtige Antwort geht in die Schrifterkennung ein.

Die [Aufteilung des Fragenlesers](../passage_memory/RESULTS.md)
arbeitete mit 10 541 Trainings- und 977 Entwicklungsfragen.
Von 233 Testartikeln haben 204 denselben Artikelschlüssel wie ein
Trainingsartikel und 19 weitere denselben wie ein Entwicklungsartikel.
Kein Testabsatz ist eine exakte Kopie eines Trainingsabsatzes. Für
die **Schrifterkennung** sind alle 233 Schlüssel ausgeschlossen.
Es bleiben 575 Absätze aus 143 Artikeln für das Lernen und 36
Absätze aus 12 weiteren Artikeln für die Entwicklung. Vorwissen
des festen Sprachencoders ist unbekannt. Die GermanQuAD-Fragen
sind aus früheren Textmessungen des Projekts bekannt.

Der Zeichenerkenner mit 250 025 Parametern lernte aus 65 536
gerenderten Streifen. Sie mischen Textstücke mit künstlichen
Ziffern-, Buchstaben- und Zeichenfolgen aus zehn Schriften.
Die beste von acht Epochen war die achte mit 93 Editierschritten
auf 30 668 Entwicklungszeichen und 1 972 vollständig richtigen
von 2 048 Streifen. Ein zweites Training mit dem gleichen
Startwert und den gleichen Streifen reproduzierte alle 55
gespeicherten Tensoren und die Ausgabeprojektion exakt.

## Auswirkung der Abschrift auf die Antwort

Der richtige Absatz ist hier vorgegeben. Die Kontrolle verwendet
Tesseract 5.5.5 mit [deutschem Sprachmodell](https://github.com/tesseract-ocr/tessdata_fast/tree/4.1.0),
Seitenmodus 6 und 160 dpi auf denselben Bildern. Danach folgen
immer dieselben beiden [Fragenleser](../context_memory/RESULTS.md)
mit ihrer eingefrorenen Entscheidung `join-2-15`.

| Eingabe | Zeichenfehler in % | Ganze Seiten richtig von 474 | Wort-F1 | Exakt in % |
|---|---:|---:|---:|---:|
| Ausgangstext | 0 | 474 | 60,67 | 37,11 |
| DejaVu Sans · Hauptleser | 0,0425 | 337 | 60,30 | 36,62 |
| DejaVu Sans · Tesseract | 0,3815 | 120 | 59,41 | 34,71 |
| Open Sans · Hauptleser | 1,2232 | 0 | 58,15 | 33,94 |
| Open Sans · Tesseract | 0,5399 | 116 | 59,32 | 34,98 |
| Adwaita Sans · Hauptleser | 0,2985 | 88 | 58,55 | 33,67 |
| Adwaita Sans · Tesseract | 0,3094 | 96 | 59,27 | 34,44 |

Auf DejaVu Sans liegt die Differenz des Hauptlesers gegenüber
Tesseract bei +0,89 Punkten Wort-F1 mit einem gepaarten
95-Prozent-Intervall von +0,27 bis +1,50. Auf Open Sans sind
es −1,18 [−2,42 bis +0,10], auf Adwaita Sans −0,72
[−1,52 bis +0,09]. Die Ergebnisse stützen keinen generellen
Vorteil. Gegenüber sauberem Text bleiben 2 038, 784 beziehungsweise
1 587 gewählte Zitate zeichengetreu gleich. Alle zehn Bedingungen
einschließlich der Kontrastvarianten ergaben je 2 204 Antworten.

Die Zeichenfehlerrate ist die Summe der Levenshtein-Abstände
geteilt durch die Summe der Vorlagenlängen. Wort-F1 auf der
Skala 0 bis 100 misst die Überlappung der Wörter einschließlich
ihrer Häufigkeit. Das [Projektmaß](../passage_memory/measure.py)
verwendet Kleinschreibung, entfernt ASCII-Satzzeichen und die
englischen Artikel a, an und the und vereinheitlicht Leerraum.
„Exakt“ verlangt Gleichheit nach dieser Normalisierung. Pro
Frage zählt der beste Wert über die Referenzen. Beide Kennzahlen
messen Textübereinstimmung. Eine inhaltliche Prüfung durch Menschen
fand nicht statt. Die Intervalle stammen aus 2 000 gemeinsamen
Bootstrap-Ziehungen über ganze Artikel, Startwert 10141.
Sie berücksichtigen weder die Streuung zwischen Trainingsstarts
noch eine Korrektur für die Zahl der Vergleiche.

### Kontrast

Vor der Testauswertung wurden auf 72 Entwicklungsbildern alle
1 122 Zeilen gefunden. Bei Open Sans waren 436 der 470 Fehler
Verwechslungen von kleinem i und großem I. Die
[Kontrastprüfung](CONTRAST.md) wählte daher aus acht Kandidaten
die Potenz 1,25 mit sechs statt acht Fehlern auf DejaVu Sans
und 376 statt 470 auf Open Sans. Auf den Testseiten ergab sie
folgende Werte.

| Schrift | Zeichenfehler in % | Wort-F1 | Exakt in % | F1-Änderung zur linearen Kennlinie |
|---|---:|---:|---:|---:|
| DejaVu Sans | 0,0450 | 60,13 | 36,52 | −0,17 [−0,53 bis +0,20] |
| Open Sans | 0,9921 | 58,95 | 34,75 | +0,81 [−0,25 bis +1,83] |
| Adwaita Sans | 0,3339 | 58,58 | 33,98 | +0,03 [−0,79 bis +0,87] |

Auf Open Sans fielen die i-zu-I-Ersetzungen von 9 863 auf
6 526. Die übrigen Schriften zeigen höhere Zeichenfehlerraten.
Keine der drei F1-Differenzen ist klar von null getrennt.
Die lineare Kennlinie bleibt voreingestellt. Adwaita Sans kam
weder im Training noch bei der Kontrastwahl vor.

## Die richtige Seite finden

Die [Zusatzprüfung](SEARCH.md) gibt dem Suchprogramm nur die
gemischten Fragen mit ihrer Kennung und eine Sammlung aus
474 Seiten. Auf jede Anfrage werden bis zu acht Kandidaten
genauer geprüft. Die Wahl der Quelle wird vor der Wahl der
Antwort gespeichert. Die folgende Tabelle zählt die Übereinstimmung
der Quelle mit der tatsächlich vorgesehenen Seite.

| Eingabe | Erste Wahl | Nach Prüfung | Geprüfte Seiten je Frage | Wort-F1 | Exakt | Exakt und richtige Seite |
|---|---:|---:|---:|---:|---:|---:|
| Ausgangstext | 2 006 | 2 064 | 2,20 | 57,72 | 777 | 775 |
| Adwaita Sans · Hauptleser | 1 996 | 2 054 | 2,23 | 55,64 | 699 | 697 |

Bei den Bildern korrigierte die genauere Prüfung 90 erste
Entscheidungen und verschlechterte 32. Die Trefferquote
stieg um 2,63 Prozentpunkte [1,60 bis 3,69]. Für alle
2 054 richtigen Seiten entsprach die Antwort genau derjenigen
mit vorgegebener Seite. In 1 357 dieser Fälle fehlte trotzdem
eine exakt passende Antwort. Im Mittel gingen durch die Suche
2,91 Punkte Wort-F1 verloren [−3,68 bis −2,18]. Gegenüber der
Suche auf dem Ausgangstext betrug der Unterschied −2,08 Punkte
[−2,95 bis −1,22].

## Gleiche Abschrift für das lokale Sprachmodell

Im [festgelegten Vergleich](COMPARISON.md) erhielten beide
Textmodelle die gleiche Abschrift des Hauptlesers aus Adwaita Sans
und dieselbe Frage. Ein lokales Qwen2.5-Coder 7B sollte ein
vollständiges kurzes Zitat liefern. Alle 48 Antworten waren
abgeschlossen. Es gab keine nachträgliche Kürzung.

| Antwortleser | Wort-F1 | Exakt | Wörtlich |
|---|---:|---:|---:|
| NERVA mit den beiden Textlesern | 63,60 | 16 von 48 | 12 von 48 |
| Qwen2.5-Coder 7B | 76,63 | 20 von 48 | 14 von 48 |

Die Differenz beträgt −13,03 F1-Punkte [−24,76 bis −0,69].
In 17 Fällen lag NERVA vorn, in 19 zurück, zwölf waren gleich.
Das 95-Prozent-Intervall für den Unterschied der exakten
Treffer reicht von −25,00 bis +8,33 Prozentpunkten. Die Stichprobe
enthält eine Frage je Artikel mit 2 000 gepaarten Ziehungen und
Startwert 10142. Sie ist klein und aus früheren Vergleichen
bekannt. Sie misst die Antwortwahl aus derselben Abschrift.
Sie erlaubt keine Aussage über die allgemeine Leistungsfähigkeit
moderner Sprach- oder Bildmodelle.

## Trägt die zusätzliche Änderung zur Erkennung bei?

Im [Kanalversuch](CHANNELS.md) wurden zwei weitere Modelle mit
demselben Startwert, derselben Reihenfolge der Streifen und
derselben Auswahlregel trainiert. Eines erhielt nur die aus den
Impulsen integrierte Helligkeitsstufe. Das zweite erhielt nur die
vorzeichenbehaftete Änderung. In beiden Fällen war die andere
Hälfte der ersten Eingangsschicht immer null. Damit blieb die
Zahl der gespeicherten Parameter gleich, die Zahl der wirksamen
Eingangsgewichte war halbiert. Auf den Entwicklungsstreifen
ergaben sich 93, 94 und 112 Fehler für beide Signale, nur Stufe
und nur Änderung. Alle drei erreichten ihr Minimum nach Epoche acht.

| Schrift | Fehler mit beiden Signalen | Nur Stufe | Nur Änderung | Differenz Stufe zu beiden in Prozentpunkten |
|---|---:|---:|---:|---:|
| DejaVu Sans | 390 | 382 | 502 | −0,0009 [−0,0037 bis +0,0020] |
| Open Sans | 11 234 | 2 545 | 8 409 | −0,9461 [−0,9815 bis −0,9108] |
| Adwaita Sans | 2 742 | 2 503 | 2 948 | −0,0260 [−0,0370 bis −0,0142] |

Alle drei sahen identische Impulszahlen und gleich viele
Ausgabetakte. Die Intervalle verwenden die Summe der Fehler
pro gemeinsam gezogener Artikelauswahl geteilt durch deren
Zeichenanzahl, 2 000 Ziehungen mit Startwert 10144. Auf
Open Sans entfielen beim Stufenleser nur noch 1 310
Editierschritte auf i zu I. Die niedrigste Fehlerrate lieferte
in allen drei Fällen die integrierte Stufe allein. In DejaVu
Sans ist der Unterschied klein und sein Vorzeichen unsicher.
Die Messung untersucht je einen Lauf auf bekannten Seiten.
Eine allgemeine Überlegenheit der einfacheren Darstellung
folgt daraus nicht.

### Weniger Lesefehler ergeben nicht immer bessere Antworten

Nach diesem Befund wurde die [Folgeprüfung](TRANSFER.md)
festgelegt. Die ersten drei Zeilen verwenden wieder die
2 204 bekannten Fragen. Jede Variante erhält die vorgegebene
Seite, die eigene Abschrift und denselben Textleser.

| Daten und Schrift | Wort-F1 beide Signale | Wort-F1 nur Stufe | Differenz mit 95-Prozent-Intervall | Exakt beide → nur Stufe |
|---|---:|---:|---:|---:|
| GermanQuAD · DejaVu Sans | 60,30 | 60,33 | +0,03 [−0,35 bis +0,38] | 807 → 806 |
| GermanQuAD · Open Sans | 58,15 | 59,49 | +1,34 [+0,20 bis +2,47] | 748 → 776 |
| GermanQuAD · Adwaita Sans | 58,55 | 58,86 | +0,31 [−0,38 bis +1,03] | 742 → 756 |
| MLQA · Inter Variable | 42,13 | 40,43 | −1,71 [−3,08 bis −0,38] | 92 → 86 |

Die letzte Zeile ist eine getrennte Messung auf allen 512
deutschen Entwicklungsfragen aus [MLQA](https://aclanthology.org/2020.acl-main.653/).
Ihre Textmessung war bekannt. Die 456 Seiten mit 4 268 Zeilen
und die Schrift Inter Variable wurden erstmals im Bildversuch
verwendet. Auf 328 950 Zeichen sank die Fehlerzahl von 1 451
auf 1 336, also von 0,4411 auf 0,4061 Prozent. Gleichzeitig
gewannen nur 33 Antworten an Wort-F1 und 63 verloren. Die
Textkontrolle erreichte 42,72 Punkte und 98 exakte Antworten.
Die Paarung verwendet 281 Artikel, 2 000 Ziehungen und Startwert
10145. Wegen des gleichzeitigen Wechsels von Textsammlung und
Schrift kann man diesen Rückgang keiner einzelnen Ursache zuordnen.

Die [nachträgliche Aufteilung](diagnostics.py) prüft, ob mindestens
eine Referenz nach Vereinheitlichung des Leerraums wörtlich in der
jeweiligen Abschrift vorkommt. Bei 447 der 512 Fragen war das bei
beiden Varianten der Fall. Schon in dieser Gruppe gab es
18 Verbesserungen und 46 Verschlechterungen. Ihr Beitrag zum
Gesamtunterschied betrug −1,70 Punkte. Dass die richtige
Zeichenfolge irgendwo lesbar ist, genügt dem Fragenleser häufig
nicht, um sie auch auszuwählen. Eine naheliegende Folgefrage
ist, wie sich die Antwortwahl verändert, wenn man kontrolliert
nur außerhalb der Antwortstelle einzelne Zeichen stört.

## Formale und numerische Prüfung

Die [24 Lean-Sätze](../../../NERVA_Math/research/lean/Research/Model/VisualReader.lean)
behandeln die Integration der Impulse, die Grenzen endlicher
Fenster, die Mindestzahl von Takten für Wiederholungen und die
Stabilität unter Rundung. Der [mathematische Bericht](../../../NERVA_Math/research/investigations/VisualReader.md)
gibt die Annahmen an.

[certify.py](certify.py) las alle 1 422 Seiten der Hauptvariante
erneut und verglich die gespeicherten Abschriften. Kein Zustand
musste abgeschnitten werden. Die größte errechnete obere Schranke
des vorzeichenbehafteten ganzzahligen Betrags lag bei
1 530 084 182. Für 11 202 249 von 11 214 728 Takten erfüllte der
Vorsprung die hinreichende Stabilitätsbedingung. Die tatsächliche
Wahl wich in 145 Takten von der Auswertung mit einfacher und
in 145 von der mit doppelter Genauigkeit ab. Keine dieser
Abweichungen betraf einen so abgesicherten Takt. Da auch der
Vorgänger die Zeichenausgabe beeinflusst, waren 2 711 911 von
2 720 304 Zeichenimpulsen durch die Abstandsprüfung beider
beteiligter Klassen abgesichert. Ein rundungsstabiler Buchstabe
kann ein Lesefehler sein. Die Aussagen über die Rechnung liefern
keinen Beweis für richtiges Lesen oder inhaltlich korrekte Antworten.
