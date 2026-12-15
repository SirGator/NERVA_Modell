# LR-0082 · Überlappende Reizgruppen

**Vier gemeinsame von 16 Stellen an allen Stufen erschwerten die
Verkettung stärker als dieselbe Überlappung allein am Eingang.** In
zwei neuen Serien gelangen mit Überlappung nur bei X 37 bzw. 42 von
je 72 strengen Zuordnungen, bei Überlappung auf allen Stufen 18 bzw. 24.
Ein lokaler Abbau häufiger verwendeter Verstärkung verfehlte das Ziel.
Die Endantwort auf einen sauberen Hinweis allein hätte die Qualität
des Lernens überschätzt.

[Reproduktion und Daten](REPRODUCE.md) · [Vorabplan](PLAN.md) · [Ergänzung zur Kalibrierung](REFINE.md) ·
[Rust-Versuch](../examples/overlap_learning.rs) ·
[Ergebnisse](results/summary.csv) · [Intervalle](results/effects.csv) ·
[Aktivitätsabgleich](results/activity.csv) · [Entscheidung](results/gates.json)

## Welche Information bleibt bei Überlappung?

Ein zufälliges Gewebe aus 256 stationären Zellen mit je 64 eingehenden
Kontakten erlebt nacheinander Paare X→Y, Y→Z und Z→W. Pro Stufe sind
vier Zuordnungen zu lernen. Die räumlichen Positionen gehen wie in
[LR-0080](../link_learning/) nicht in die Kontaktwahl ein. Der
Versuchsaufbau gibt 16 Reizgruppen und synchronisierte Erregung vor.
Keine vollständige Folge wird im Erwerb gezeigt. Im Abruf ab X muss
die Aktivität selbst die weiteren Gruppen erreichen.

Je Gruppe erhalten 16 Orte einen Impuls zu 1,6. Davon gehören k Orte
allen vier Alternativen der Stufe an. Nur die Auswertung lässt diese
Orte beim Zählen weg. Die gemeinsame Aktivität kann jede Änderung der
Gewichte und jede weitere Entladung mitbestimmen. Der Graph kennt keine
Gruppen, Nachfolger, Bewertung oder Aufgabe. Die lokalen Anpassungen
laufen während aller 206 Erfahrungs- und Leerfenster je 32 ms. Die
185 Einzelprüfungen laufen auf getrennten Kopien ohne Gewichtsänderung.
Ihre Resultate beeinflussen keine spätere Erfahrung.

Die strenge Prüfung verlangt für alle drei Übergänge zunächst
Fehlschläge und vom jeweiligen Erwerb an zuverlässige direkte und
verkettete Antworten bis nach der letzten Pause. Gemessen wird jeweils
genau eine Leitungszeit von 1,5 ms je Übergang. Mindestens vier
eindeutige Zellen müssen feuern und die Antwort muss jede der drei
anderen Gruppen strikt übertreffen. Alle Bedingungen gelten zugleich
bei vollständigem Hinweis und bei Ausfall der ersten vier Stellen.
Ein einzelner Treffer in der letzten Prüfung ist leichter zu erreichen.

### Kleines Raster

Vier Netzstarts × drei Eingangsbelegungen × vier Zuordnungen ergeben
48 Fälle je Spalte. Die erste Zeile dient als gemeinsame Referenz.
Die beiden letzten Spalten ändern nur die externe Prüfung auf Kopien.
Die verteilte Auslassung entfernt bei 16 Stellen die Indizes 0, 4, 8
und 12. Die relative Prüfung verlangt dabei mindestens ein Viertel der
eindeutigen Zielgruppe, aufgerundet und mindestens eine Zelle.

| k | Exklusiv je betroffene Gruppe | Nur X streng | Alle streng | Alle nach Ruhe, voller Hinweis | Alle streng, verteilt | Alle streng, verteilt und relativ |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 16 | 23 | 23 | 32 | 24 | 24 |
| 2 | 14 | 24 | 18 | 32 | 21 | 21 |
| 4 | 12 | 22 | 10 | 20 | 15 | 16 |
| 6 | 10 | 17 | 3 | 7 | 3 | 3 |
| 8 | 8 | 7 | 0 | 3 | 1 | 1 |
| 10 | 6 | 4 | 1 | 1 | 0 | 0 |
| 12 | 4 | 1 | 0 | 0 | 0 | 0 |
| 14 | 2 | 0 | 0 | 0 | 0 | 0 |
| 16 | 0 | 2 | 0 | 0 | 0 | 0 |

**Die letzte Zeile ist eine Kollisionskontrolle.** Bei k = 16 sind
die vier X-Eingaben identisch. Wir prüften, dass auch ihre Antwortmasken
übereinstimmen. Eine solche feste Antwort kann zufällig zu einer der
vier erwarteten Folgen passen. Die zwei gewerteten Treffer bei
Überlappung nur an X zeigen deshalb keine Unterscheidung. Bereits
ab k = 12 beseitigt die feste Auslassung alle exklusiven Hinweisstellen.
Bei Überlappung aller Stufen und k > 12 fehlen zudem vier erreichbare
eindeutige Zielzellen. Diese Fälle blieben mit eigenem Kennzeichen
im Nenner. Bei k = 14 erhält die verteilte Auslassung noch eine
eindeutige Stelle. Auch dort gab es keinen relativen strengen Erfolg.

Bei k = 4 und Überlappung aller Stufen überstanden 36, 18 und 10
der 48 Fälle die strengen Anforderungen nach jeweils einem, zwei
und drei Übergängen. Bei k = 8 waren es 13, 3 und 0. Der Einbruch
setzt also bereits bei mehr als vier verfügbaren Zielstellen ein.

### Konstante Zahl exklusiver Stellen

Im Gegenversuch bleiben je Gruppe dieselben acht exklusiven Stellen.
Je Reiz verteilen sich insgesamt 25,6 Anregungseinheiten gleichmäßig
auf 8+k Orte. Damit ändern sich Impulszahl und Stärke pro Ort.
Die Ladung ist die Summe der externen Impulsamplituden vor Rundung
auf f32. Sie garantiert keine gleiche Anzahl von Spikes.

| Gemeinsame Stellen | 0 | 2 | 4 | 6 | 8 | 10 | 12 | 14 | 16 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Erster Übergang streng von 48 | 0 | 4 | 6 | 11 | 13 | 11 | 12 | 10 | 0 |
| Vollständige Kette streng von 48 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Vollständig nach Ruhe, voller Hinweis | 0 | 0 | 0 | 1 | 3 | 3 | 0 | 0 | 0 |
| Sitzungen mit Spikes auf Leerkopien von 12 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 1 | 4 |

Bei k = 8 sind die beiden Darstellungen physisch identisch. Diese
Zeile wurde einmal simuliert. Bei k = 16 gibt es eine weitere
technische Grenze. Der volle Impuls liegt wie geplant bei 25,6/24
und damit oberhalb der Schwelle 1. Nach der festen Auslassung bleiben
20 Orte zu jeweils 19,2/20 = 0,96. Aus Ruhe reicht das pro Zelle
nicht für einen Spike. Tatsächlich blieben bei den acht Sitzungen
mit ruhigen Leerkopien alle 32 X-Proben mit fester Auslassung nach
der Ruhephase vollständig still. Mit verteilter Auslassung erhalten
18 Orte je 19,2/18 und alle 32 Proben erzeugten Spikes. Auch damit
blieb die Zahl strenger Ketten null. Die Aussage im Plan zur
überschwelligen Einzelanregung bezieht sich auf den vollen Reiz.

Bei hoher Überlappung beobachteten wir
erstmals fortgesetzte Aktivität auch in Prüfkopien ohne Eingang. Die
ursprüngliche technische Prüfung auf Ruhe wurde deshalb während der
Auswertung durch Protokollierung aller Fälle ersetzt. Der ergänzende
Wert `strict_quiet` verlangt ausnahmslos ruhige Leerkopien. Kein Erfolg
des Rasters ging dadurch verloren. Daueraktivität zwischen den exakt
gemessenen Antwortzeitpunkten kann bei der Aktivitätskalibrierung
übersehen werden.

## Lokale Eingriffe

Die zusätzliche Regel kostet einen plastischen erregenden Kontakt bei
jeder Ankunft bis zu 0,012 seiner Verstärkung über dem Startgewicht.
Darauf folgt die normale Paarregel mit A+ = 0,055. Ein häufig aktiver
Kontakt ohne zeitnahe Entladung des Empfängers kann so einen früheren
Zuwachs verlieren. Dieser Schritt kennt allein das eigene Gewicht. Die
Referenz nutzt A+ = 0,037 ohne Abzug. Die unveränderte native
Kurzzeitdepression verwendet volle anfängliche Freisetzung und
64 ms Erholungszeit an erregenden Kontakten. Es gibt keine Bahnung.

Die Aktivitätskalibrierung misst auf den vier sauberen X-Kopien nach
Ruhe den Anteil der 256 Zellen, die an mindestens einem der drei
Zeitpunkte feuern, sowie die Häufigkeit von Stille und hoher
Rekrutierung ab 64 Zellen. Diese drei Anteile dürfen jeweils um
höchstens drei Prozentpunkte vom Vergleich abweichen. Die Auswahl
von A+ nutzt ausschließlich Aktivität an drei separaten Netzstarts
und zwei Belegungen. Das grobe Raster verfehlte im Kalibriersatz
bereits bei k = 4 die Toleranz zur lokalen Regel. Deshalb wurde nach
der Kalibrierung und vor der Auswertung von Erfolgen ein feineres
Raster separat festgelegt. Die ursprüngliche Entscheidung blieb
unverändert.

## Zwei neue Serien

Jede Serie kreuzt sechs neue Netzstarts mit drei neuen Eingangsbelegungen.
Je 18 Sitzungen mit vier Zuordnungen ergeben 72 Fälle pro Spalte.
Die letzten beiden Spalten prüfen nur die vollständige Folge auf
sauberes X nach Ruhe. In den beiden strengen Spalten gehen alle
Vorproben, Direktübergänge und die feste Auslassung ein.

| Eingriff | Streng 1 | Streng 2 | Sauber 1 | Sauber 2 |
|---|---:|---:|---:|---:|
| Disjunkt, Referenz | 45 | 44 | 58 | 57 |
| Vier gemeinsam nur bei X | 37 | 42 | 58 | 52 |
| Vier gemeinsam bei X, Y, Z, W | 18 | 24 | 30 | 35 |
| Acht gemeinsam bei X, Y, Z, W | 0 | 1 | 0 | 4 |
| Acht gemeinsam und lokaler Abzug mit A+ = 0,055 | 0 | 0 | 0 | 1 |
| Zwölf exklusive mit umverteilter Ladung | 0 | 4 | 10 | 18 |
| Zwölf exklusive plus vier wechselnde Hintergrundorte | 3 | 8 | 22 | 26 |

Vergleiche bei vier gemeinsamen Stellen an allen Stufen mit gleicher
Anregung der 16 Stellen und unterschiedlichen Lernregeln.

| Lernregel oder Kontrolle | Streng 1 | Streng 2 | Sauber 1 | Sauber 2 |
|---|---:|---:|---:|---:|
| Referenz | 18 | 24 | 30 | 35 |
| Lokaler Abzug und A+ = 0,055 | 13 | 17 | 36 | 38 |
| A+ = 0,055 allein | 29 | 20 | 35 | 29 |
| Lokaler Abzug allein | 0 | 0 | 0 | 0 |
| Native Kurzzeitdepression | 8 | 12 | 36 | 39 |
| Paarregel nach grober Angleichung | 0 | 0 | 0 | 2 |
| Gewichte eingefroren | 0 | 0 | 0 | 0 |
| Durchmischung mit lokaler Regel | 0 | 0 | 0 | 0 |

Gepaarte Differenzen der strengen Erfolge in Prozentpunkten mit
95-%-Perzentilintervallen aus 4.000 gekreuzten Ziehungen von Netzstarts
und Belegungen. Die vier Zuordnungen einer Sitzung bleiben zusammen.
Nur drei Belegungen und mehrere Zusatzvergleiche begrenzen die Aussage.

| Unterschied bei vier gemeinsamen Stellen | Serie 1 | Serie 2 |
|---|---:|---:|
| Nur X gegenüber allen Stufen | +26,4 [13,9 bis 40,3] | +25,0 [9,7 bis 37,5] |
| Zwölf exklusive mit umverteilter Ladung gegenüber stabiler Überlappung | −25,0 [−37,5 bis −11,1] | −27,8 [−41,7 bis −13,9] |
| Vier wechselnde gegenüber vier stabilen Zusatzstellen | −20,8 [−33,3 bis −5,6] | −22,2 [−38,9 bis −9,7] |
| Lokaler Abzug und höheres A+ gegenüber Referenz | −6,9 [−20,8 bis 6,9] | −9,7 [−31,9 bis 8,3] |
| Höheres A+ allein gegenüber Referenz | +15,3 [−8,3 bis 41,7] | −5,6 [−20,8 bis 9,7] |
| Kurzzeitdepression gegenüber Referenz | −13,9 [−27,8 bis 0] | −16,7 [−33,3 bis −1,4] |

Die größten deskriptiven Gegensätze beantworten unterschiedliche
Fragen. Werden vier eindeutige Stellen durch gemeinsame ersetzt,
sinkt die Leistung gegenüber den 16 eindeutigen Stellen. Bleiben
zwölf eindeutige Orte fest, unterstützen vier stabile gemeinsame
Orte den Abruf in diesem Versuch besser als umverteilte Ladung oder
wechselnde Zusatzorte. Das zweite Ergebnis ist vereinbar mit
zusätzlicher wiederkehrender Anregung, die schwache Übertragungen
über die Schwelle hebt. Ein allgemeines Verfahren zum Unterdrücken
gemeinsamer Merkmale lässt sich daraus nicht ableiten.

### Was die lokale Regel veränderte

Auf erregenden Kontakten von gemeinsamen Quellen zu exklusiven Orten
der Folgestufe sank das mittlere Endgewicht gegenüber der Referenz
von 0,671 auf 0,126 bzw. von 0,683 auf 0,126. Auf Kontakten zwischen
passenden exklusiven Gruppen stieg es von 0,584 auf 0,634 bzw. von
0,585 auf 0,635. Diese Auswertung der Endgewichte war explorativ.
Der Eingriff verringerte die beobachtete Rekrutierung bei sauberem
X nach Ruhe von 23,8 auf 9,5 % bzw. von 25,6 auf 9,7 %. Gleichzeitig
stieg die Zahl vollständiger sauberer Endantworten in beiden Serien.
Unter der strengeren Erwerbs- und Erhaltungsprüfung mit Auslassung
ging der Vorteil verloren. Auch die native Kurzzeitdepression zeigte
dieses Auseinanderfallen.

**Das vorab festgelegte Gesamtziel wurde in beiden Serien verfehlt.**
Der lokale Abzug mit höherem A+ brachte weder gegenüber der Referenz
noch gegenüber der bloßen Erhöhung von A+ die geforderten zehn
Prozentpunkte. Die Abstände zu den beiden Armen ohne geordnete
Gewichtsbildung betrugen 18,1 bzw. 23,6 Punkte und blieben unter 25.
Der grobe Aktivitätsvergleich mit A+ = 0,021 unterschritt die Aktivität
der neuen Regel um 4,7 bzw. 4,8 Prozentpunkte. Dieser Vergleich verfehlte
somit die geforderte Toleranz.

### Nachprüfung mit feinerer Aktivitätskalibrierung

Die zweite, explorative Auswahl folgte der [Ergänzung](REFINE.md).
Für k = 4 näherte die reine Paarregel mit A+ = 0,025 die Aktivität
der lokalen Variante mit 7,82 gegenüber 9,46 % bzw. 8,02 gegenüber
9,72 % an. Stille und hohe Rekrutierung blieben in diesen Armen bei
jeweils null von 72 vollständigen X-Proben. Alle drei Toleranzen hielten.
Die streng erfolgreichen Zuordnungen betrugen mit der feineren
Kontrolle 2 bzw. 4, mit der lokalen Regel 13 bzw. 17. Die Differenzen
betrugen +15,3 [5,6 bis 27,8] und +18,1 [6,9 bis 30,6] Prozentpunkte.

Dieser Vergleich zeigt einen Unterschied bei ähnlichem Umfang der
späten Aktivierung. Die Kontrollregel verändert mit A+ auch den Erwerb.
Sie gleicht weder die zeitliche Verteilung der Entladungen noch die
beteiligten Zellen an. Die natürliche Referenz blieb in beiden Serien
erfolgreicher als die lokale Variante.

Eine zweite Kalibrierfrage gilt dem gleichen Aktivitätsniveau über
das gesamte Raster. Ziel war hierbei die Aktivität der Referenz mit
k = 0. Die Werte zeigen die Anwendung auf die zwölf neuen Sitzungen
pro Stufe. Die feinere Kalibrierung ergänzte Werte ab k = 4.

| k | A+ der Paarregel | Aktivität in % | Stille / hohe Rekrutierung von 48 | Streng von 48 |
|---:|---:|---:|---:|---:|
| 0 | 0,037 | 9,53 | 0 / 0 | 23 |
| 2 | 0,037 | 12,25 | 0 / 2 | 18 |
| 4 | 0,026 | 7,83 | 0 / 0 | 1 |
| 6 | 0,023 | 9,11 | 1 / 1 | 0 |
| 8 | 0,019 | 7,48 | 0 / 1 | 0 |
| 10 | 0,017 | 9,03 | 0 / 1 | 0 |
| 12 | 0,013 | 8,33 | 0 / 0 | 0 |
| 14 | 0,009 | 6,96 | 0 / 0 | 0 |
| 16 | 0,009 | 8,40 | 0 / 0 | 0 |

Nur bei k = 2 überschritt der Anteil hoher Rekrutierung die angesetzte
Toleranz. Auch innerhalb der Toleranzen blieben die strengen Erfolge
ab k = 4 selten. Die Kontrolle stellt somit keine Gleichwertigkeit
der Antwortcodes her. Der Vergleich variiert gleichzeitig die
Plastizität und kann keinen isolierten Effekt der Reizüberlappung
bestimmen.

### Wo die Antwort ausfiel

Nach der Auswertung haben wir die [Spike-Masken](diagnose.py) in den
beiden unabhängigen Serien erneut geprüft. Bei vier gemeinsamen Orten
auf allen Stufen betrachten wir die vier W-Gruppen genau 4,5 ms nach
dem isolierten X-Impuls auf der Endkopie. Gezählt werden nur die zwölf
exklusiven Zellen jeder Gruppe. Frühere Y- und Z-Antworten gehen in
diese [Fehlerdiagnose](results/diagnosis.csv) nicht ein.

| Lernregel und Hinweis | Mindestens ein Konkurrent aktiv | Alle W-Alternativen leer | Nur 1–3 Zielzellen trotz Vorsprung | Gleichstand mit Aktivität oder falscher Sieger | W korrekt |
|---|---:|---:|---:|---:|---:|
| Referenz, vollständig | 70 / 71 | 0 / 1 | 3 / 0 | 32 / 34 | 37 / 37 |
| Lokaler Abzug mit höherem A+, vollständig | 0 / 0 | 16 / 14 | 20 / 20 | 0 / 0 | 36 / 38 |
| Referenz, Auslassung | 69 / 69 | 3 / 3 | 3 / 1 | 37 / 36 | 29 / 32 |
| Lokaler Abzug mit höherem A+, Auslassung | 0 / 0 | 32 / 26 | 23 / 27 | 0 / 0 | 17 / 19 |

Jedes Wertepaar bezeichnet die erste und zweite Serie mit je 72 Fällen.
Die erste Zahlenspalte ist eine zusätzliche Aktivitätsmessung. Die
vier letzten Spalten ergänzen sich zu 72 Fällen pro Serie. Bei der
lokalen Variante blieben die exklusiven Orte aller falschen
W-Alternativen still. Gleichzeitig blieb die gewünschte Antwort
häufig zu schwach oder ganz aus. Das ist eine Aussage über die
vorgegebenen Zeitpunkte und Gruppen. Andere Entladungen, auch auf
gemeinsamen Orten, bleiben möglich.

## Konsequenzen für die nächste Prüfung

Die Daten sprechen dafür, dass zumindest zwei Schwierigkeiten über
mehrere Übergänge zusammenwirken. Zu starke Mitaktivierung macht
Alternativen schwer unterscheidbar. Zu schwache Übertragung erreicht
die nächste Stufe nicht verlässlich. Die Anteile der beiden Fehler
hängen hier von den Lernparametern und der Darbietung ab. Der Verlauf
bei hoher Überlappung verbietet keine bessere Lösung in einem anderen
Gewebe. Bei identischen Hinweisen bleibt ohne Zusatzinformation
die Unterscheidung unmöglich.

Die nächste prüfbare Hypothese ist, dass wiederholt kurz vor einer
lokalen Entladung eintreffende Signale mehr Gewicht vertragen als
Signale mit seltenem zeitlichem Zusammenhang. Dazu je Kontakt den
Anteil der Ankünfte mit nachfolgendem lokalen Spike in einem festen
Zeitfenster messen. Erst nach ausreichender Beobachtungszahl eine
begrenzte Anpassung der Verstärkung zulassen. Gegen die unveränderte
Paarregel, den hier geprüften Abzug, einen konstanten Zusatzbetrag
und getrennt kalibrierte Aktivität testen. Vorab sowohl den Anteil
zu schwacher W-Antworten als auch die Wiederkehr von Konkurrenten
begrenzen. Der Kontakt erhält keine Gruppen- oder Trefferinformation.

Dieses Experiment untersucht keine inhibitorische Lernregel,
Schwellenhomöostase, zusätzliche synaptische Konkurrenz, Expansion,
zeitliche Entmischung, nach Population getrennte Aktivitätsziele
oder Wahrnehmung in der VM. Die Gruppen sind vorgegeben, die
Außenimpulse gleichzeitig, die Leitungszeiten gleich. Aus den
Resultaten folgen weder allgemeine Abstraktion noch Transfer auf
natürliche Bilder oder langfristiger Wissenserhalt.
