# Die zeitabhängige Übertragung muss beim Lernen berücksichtigt werden

Bei vollständiger Nutzung und 6 ms Erholungszeit benennt das Modell
**5.493 von 7.680 Positionen** unter allen vier Zuordnungen richtig.
Die stärkste statische Einstellung liefert 5.175. Der Gewinn
von 318 Positionen auf 32 der 40 Graphen unterschreitet die
[festgelegte Mindestwirkung](refinement-release-protocol.md) von 384.
Der Einsatz allein bei der Prüfung kostet 1.235 Positionen gegenüber
der bisherigen statischen Referenz. Diese bleibt erhalten.

## Welche Kontakte ändern sich?

Alle 256 vorhandenen Synapsen von visuellen Rezeptoren zu verarbeitenden
Zellen nutzen denselben Erholungswert. Die Ressourcen bleiben nach
jedem Spike bis zur nächsten Entladung in der Synapse gespeichert.
Beim nächsten Spike nach Pause d beträgt die Abgabe 1 − exp(−d/τ).
Ein zusätzlicher Impuls kann trotz kleinerer Einzelabgaben die
Gesamtabgabe erhöhen. [Beweis und Ressourcenschranke in Lean](https://github.com/SirGator/NERVA_Math/blob/ba5ed45/docs/release-recovery.md)
und [Prüfung der gerundeten Dynamik](https://github.com/SirGator/NERVA/blob/5d1d03d/src/core/short_term.rs).

Die Regel nutzt den [bestehenden Freisetzungszustand](../../Modell/src/model/sensory/release.rs)
im Framework. Die Kontaktwahl und weitere Gewichtsanpassung der
acht Symbolzellen arbeiten auf der resultierenden Aktivität. Das
Licht gelangt nur über die Bilder in das Netz. Die Vorzeichen und
die festen Portpaare bleiben bei allen Vergleichen erhalten.
Beim erstmaligen Zuschalten sind die Ressourcen voll. Innerhalb
eines Durchlaufs gibt es keine Rücksetzung pro Bild.

## Vorauswahl auf 22271 bis 22280

| Eingangsfaktor | 2 | 1,9 | 1,8 | 1,7 | 1,6 | 1,5 |
|---|---:|---:|---:|---:|---:|---:|
| Vollständig / 1.920 | **1.321** | 1.290 | 1.288 | 1.237 | 1.176 | 1.040 |

| Erholung in ms | 4 | 6 | 8 | 10 | 12 | 16 | 24 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Vollständig / 1.920 | 1.323 | **1.359** | 1.213 | 933 | 349 | 24 | 0 |

Die beiden Modelle mit 16 bzw. 24 ms haben 1.160 bzw. 22 richtige
Einzelantworten von 7.680. Bei 24 ms bleibt in 7.658 Fällen der
Zielspike aus. Ein geringerer Eingangsfaktor allein führt in der
Vorauswahl ebenfalls zu häufigeren Ausfällen bei dunklen Bildern.

## Unabhängige Prüfung auf 22281 bis 22320

| Eingriff | 160 | 190 | 235 | 255 | Gesamt | Einzeln / 30.720 |
|---|---:|---:|---:|---:|---:|---:|
| Statisch, Faktor 2 | 465 | 1.618 | 1.760 | 1.332 | 5.175 | 24.376 |
| 6 ms durchgehend | 531 | 1.602 | 1.723 | 1.637 | 5.493 | 25.165 |
| 6 ms nur beim Lernen | 675 | 1.780 | 1.637 | 1.062 | 5.154 | 25.056 |
| 6 ms nur bei der Prüfung | 273 | 925 | 1.222 | 1.520 | 3.940 | 21.384 |
| Zufallsquellen | 1 | 8 | 17 | 73 | 99 | 6.373 |
| Neue E gesperrt | 0 | 0 | 0 | 0 | 0 | 0 |
| Neue I gesperrt | 525 | 1.572 | 1.654 | 1.378 | 5.129 | 24.560 |

Die letzten drei Eingriffe beziehen sich auf das durchgängige Profil.
Die Zufallsquellen erhalten je Empfänger dieselbe Folge von Vorzeichen.
Bei den Sperren wird jeweils nur das aktuelle Bild verändert. Keine
bereits unterwegs befindliche Übertragung wurde entfernt. Die Prüfung
mit und ohne Freisetzung nach dem Lernen hat jeweils genau dieselben
neu gebildeten Kontakte und Gewichte. Alle unveränderten Verläufe
stimmen mit den zugehörigen separaten Prüfungen überein.

Die Verbesserung bei 255 um 305 Positionen geht mit einem Rückgang
weiterer aktiver Ausgänge von 990 auf 322 einher. Bei 160 fällt die
Zahl stummer Zielzellen von 4.831 auf 4.461. Bei 190 und 235 zusammen
kostet die Änderung 53 Positionen. Gegenüber dem Einsatz allein beim
Lernen werden 339 gewonnen, davon 575 bei 255, bei den mittleren
Lichtstufen gehen 92 verloren. Die geforderten Vorteile gegenüber
beiden zeitlich begrenzten Eingriffen bleiben aus.

Die Wahl der Quellen und die Sperre von E erfüllen jeweils das
Abhängigkeitskriterium. Durch Sperre von I gehen 364 Positionen
verloren, auf 38 Graphen sinkt die Leistung. Die vorab geforderte
Differenz wird um 20 verfehlt. Der Versuch misst die Wirkung eines
einheitlichen Zeitwerts an den visuellen Kontakten. Eine lokal
erlernte Verteilung der Erholungszeiten wurde hier nicht untersucht.

## Reproduktion

[Gewichte, Messdaten und Laufzeiten](refinement_release) mit 664,767 s
summierter Prozesszeit bei der Auswahl und 989,547 s bei der Bestätigung.
Maximal 17.256 bzw. 36.024 KiB RSS je Prozess.

~~~bash
python3 -B research/token_ports/refinement_release.py
python3 -B research/token_ports/refinement_release.py --run /tmp/new-recovery --jobs 5
~~~
