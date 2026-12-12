# H154 · Das Zeitfenster mit dem sichtbaren Buchstaben

[Plan](H154.md) · [Berechnung](cue_timing.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/2a85c6a010e8ca7effe8565a7aefa13907672176/research/validation/CheckCueTiming.lean) · [Nachlauf](H152-reproduction.md)

Bei sechs der 24 Auftragspaare aus [H152](H152-results.md)
unterschied sich die erste freie Antwort. Bei vier Paaren war sie
passend, bei zwei vertauscht. **Der Tausch der lokalen Ströme
allein während der sichtbaren Vorlage kehrte in allen sechs Paaren
die Wahl in beiden Richtungen um.** Beim Tausch erst nach dem
Löschen blieb jede Wahl erhalten.

## Entscheidungen an denselben motorischen Eingängen

Wir rechneten die Motorik der 48 aufgezeichneten Anfänge mit
je 29 Motorzellen erneut durch. Die ersten beiden Motorvorschläge
blieben gesperrt. Zum Zeitpunkt der ersten freien Entscheidung lag
also noch keine eigene Taste aus diesem Versuch als Rückmeldung vor.
Zu jedem Bild verwendeten wir entweder die 29 Originalströme aus
den Kontextkontakten oder die 29 Ströme des Gegenauftrags bei
derselben Ansicht und Vorlage. Die gemessenen Ankünfte aus dem
Kern und die Impulse der Musterzellen wurden im jeweiligen Versuch
beibehalten. Die Variante ohne Tausch reproduzierte alle
protokollierten Motorimpulse, Ladungen, Motorströme und Wahlen
der 144 Fenster.

| Fenster mit Tausch | Wahl des Gegenauftrags bei vorherigem Unterschied | Wechsel bei vorheriger Gleichheit |
|---|---:|---:|
| Keines | 0/12 | 0/36 |
| Nur nach dem Löschen | 0/12 | 0/36 |
| Nur Vorlage | 12/12 | 0/36 |
| Vorlage und danach | 12/12 | 0/36 |
| Nur Vorschau | 0/12 | 0/36 |
| Vorschau und nach dem Löschen | 0/12 | 0/36 |
| Vorschau und Vorlage | 12/12 | 0/36 |
| Alle drei | 12/12 | 0/36 |

Die Richtung ist jeweils vom tatsächlichen Fall zum Gegenauftrag
gezählt. Zwölf Richtungen gehören zu sechs Paaren. Ein Wechsel zu
einer falschen Taste zählt bei dieser Wirkungsmessung genauso wie
ein Wechsel zu einer richtigen. Die einzige Abweichung der
Xfce-Schaltfläche aus H152 betraf ein Paar mit zwei Pausenfolgen.

## Eingriff in die Zeitkonstante

Als zweite externe Kontrolle setzten wir pro Fenster alle 29
Raten gleichzeitig auf schnell oder langsam. Für jede Zeile
der Tabelle gab es vier Kombinationen der beiden anderen Fenster.
Die Zahlen gelten jeweils für **jede** dieser Kombinationen.

| Abnahme während der Vorlage | Erste Ladung am Kontakt der Vorlage | Kopiert | Still | Wahl geändert |
|---|---:|---:|---:|---:|
| Langsam, Faktor 63/64 | 40 209 | 48/48 | 0/48 | 34/48 |
| Schnell, Faktor 56/64 | 1 041 | 0/48 | 48/48 | 14/48 |

Die pauschale Veränderung erzwingt auf diesen Daten jeweils
gleichförmiges Verhalten. Sie dient ausschließlich zur Diagnose.
Sie würde unter den gegensätzlichen Aufträgen kein einziges
Paar richtig bearbeiten.

## Beweis und Messung

Am Kontakt für den gezeigten Buchstaben wurde in allen 48
Aufnahmen nur im mittleren der drei Fenster ein lokaler Impuls
beobachtet. In dessen erstem Takt setzt der Impuls die Ladung für
den Folgetakt auf 65 536. Danach wird 31-mal mit dem jeweiligen
Faktor multipliziert und jedes Mal abgerundet. Im ersten Takt
nach dem Löschen kommt die verbliebene Ladung an, bevor die neue
Rate angewandt wird.

Für genau diese Dynamik beweist Lean die beiden ganzen Zahlen und
die Unabhängigkeit der ersten ankommenden Ladung von der früheren
Ladung und der späteren Rate. Schon im zweiten freien Takt kann
sich die Ladung zwischen zwei späteren Raten unterscheiden. Eine
gleiche Ladung am ersten Takt beweist keine Gleichheit des
Membranpotentials oder der Entscheidung über alle 32 Takte.

Die Unempfindlichkeit der **Wahl** gegenüber einem späteren
Ratenwechsel ist daher ein empirischer Befund an diesen W- und
X-Versuchen. [H153](H153-results.md) fand dieselbe zeitliche
Grenze bei alternativen Bildmerkmalen. Offen bleibt, ob NERVA
eine später sichtbar werdende Korrektur aus eigener Erfahrung
für eine weitere Entscheidung nutzen kann. Es gab in H154
keine neuen Gastaktionen und keinen Lernschritt. Die Filme der
Originale sind unter H152 lokal archiviert.
