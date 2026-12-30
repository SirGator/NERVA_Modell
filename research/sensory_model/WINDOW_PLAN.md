# Vorabfestlegung zum Beginn einer unterbrochenen Bildfolge

Kann NERVA nach einem fremden Vorimpuls eine über mehrere
Zeitpunkte verteilte Frage aufnehmen und zwei weitere Bilder
trotz zeitlicher Streuung richtig weitergeben? Wir verändern
dazu ausschließlich Parameter der vorhandenen Zellen. Ein
früher Impuls kennzeichnet den Beginn der Aufzeichnung.
Der Beginn der Frage wird dem Netz nicht gesondert mitgeteilt.

## Was schon bekannt ist

Die [bisherige Zeitregion](pacing.md) gleicht zeitliche
Abweichungen der beiden Zeichen aus, wenn die Frage als
gemeinsamer Eingangsimpuls eintrifft. In einer offenen Suche
auf Start 30960 wurden Aktivierungsschwellen und die Gewichte
eines vorgeschalteten Feldes von 384 Zellen variiert. Auf
vier weiteren Starts 30961 bis 30964 prüfen wir [18
Schaltungen](orienting.py) einschließlich ein bis sechzehn
Hemisphären sowie [acht Zeitvarianten](window.py).

Das erste Fragefragment umfasst in dieser Vorserie zehn
Elektroden. 200 und 400 µs später folgen acht und sechs
weitere. Ein einzelner Vorimpuls mit zwölf Elektroden kann
die Zeitregion schon vor der eigentlichen Frage auslösen.
Mit den ursprünglichen Speicherzellen erreicht keine der
18 Schaltungen nach diesem Vorimpuls einen vollständigen
Fall. Die Kombination aus längerer Integration, kürzerer
Sperrzeit und höherer Auslöseschwelle erhält auf allen
vier Starts die ursprünglichen Impulsfolgen nach einer
zusätzlichen Verzögerung von 200 µs. Die beiden Zeichen
kommen in der Vorserie stets 400 µs zu früh.

Start 30968 dient einem technischen Probelauf und 30969 dem
Test der Eingabeerzeugung. Beides liegt außerhalb der
folgenden Auswertung.

## Neue Starts und feste Schaltungen

Die Starts 30970 bis einschließlich 30993 lernen je 96 Folgen
mit den beiden Fragebedeutungen auf getrennten Netzen. Jede
[Schaltung](window_confirmation.py) enthält 937 Zellen und
21.984 Verbindungen. Schichten zwischen der Netzhaut und dem
Zeitgeber entfallen hier. Für alle Varianten müssen die
Übungen, Endgewichte sowie alle Impulse der ursprünglichen
675 Zellen bei pünktlichen Eingängen übereinstimmen.

| Schaltung | Auslöseschwelle | Integration beim Auslösen | Integration im Speicher | Sperrzeit im Speicher |
|---|---:|---:|---:|---:|
| Gemeinsam | 13 | 400 µs | 1.000 µs | 100 µs |
| Niedrigere Schwelle | 12 | 400 µs | 1.000 µs | 100 µs |
| Kürzere Integration beim Auslösen | 13 | 200 µs | 1.000 µs | 100 µs |
| Kürzere Speicherung | 13 | 400 µs | 800 µs | 100 µs |
| Längere Sperrzeit | 13 | 400 µs | 1.000 µs | 300 µs |

Die [Schaltung][clock] verwendet weiterhin feste Laufzeiten
für die drei Ausleseimpulse. Sie soll mit dem zweiten Fragment
der Frage auslösen. Bei neun anfänglichen Impulsen, 230 µs
Pause und acht weiteren bleibt die Spannung rechnerisch
knapp über 13. Eine einzelne Gruppe aus zwölf Impulsen erreicht
diese Schwelle nicht. Der Versuch prüft gezielt diesen Bereich.

## Testfolgen ohne Lernschritte

Die 156 Folgen je Bedeutung enthalten Paare aus i, m, c und x,
leere Positionen und die Weiterleitung von h, r und y. Für
jede Folge gibt es vier Darbietungen und abschließend pro
Netz eine Leerprobe. Die erste Darbietung verwendet die
bisherigen ungestörten Zeiten. Für die anderen drei werden
folgende Werte [ausgelost](fragments.py).

- Der Vorimpuls enthält entweder zufällige Elektroden oder
  einen Ausschnitt eines zufällig gewählten h, r oder y aus
  einer der drei ungeübten Ansichten.
- Nach 1.200 bis 2.200 µs beginnt die Frage mit neun bis elf
  Elektroden. Nach weiteren 150 bis 230 µs kommen acht oder neun
  hinzu. Die übrigen folgen 320 bis 440 µs nach dem ersten
  Fragment. Jede der 24 Elektroden tritt genau einmal auf.
- Die beiden Zeichen liegen nominell 2.400 und 3.600 µs nach dem
  ersten Fragment. Jede ihrer Elektroden wird unabhängig in
  ganzen Mikrosekunden verschoben.

| Darbietung | Größe des Vorimpulses | Abweichung pro Zeichenelektrode |
|---|---:|---:|
| Gemischt | 1 bis 12 | −400 bis +400 µs |
| Frühe Zeicheneingänge | 12 | −400 bis −330 µs |
| Über der Grenze | 13 | −400 bis +400 µs |

Die gemischte Darbietung und die letzte stimmen ab dem ersten
Fragefragment exakt überein. Alle Schaltungen und beide
Bedeutungen teilen sich die zufälligen Folgen. Die letzte
Darbietung prüft die erwartete Grenze. Bei 13 Früheingängen
soll auch die neue Schaltung zu früh auslösen.

## Bewertung

Hauptgröße ist der Anteil der 312 Folgen je Start, bei denen
alle Impulse der 675 nachgeschalteten Zellen dem ungestörten
Versuch entsprechen. Wir ziehen nur die am Netz selbst
gemessene Verschiebung des Auslöseimpulses ab. Ausbleibendes
Auslösen zählt als Misserfolg.

Wir vergleichen die gemeinsame Einstellung bei frühen
Zeicheneingängen einzeln mit allen vier Kontrollen. Ein klarer
Vorteil verlangt jeweils eine Untergrenze über 25 Prozentpunkten
im zweiseitigen 98,75-%-Intervall aus 99.999 Ziehungen ganzer
Starts. Zusätzlich muss die obere einseitige Binomialsumme
für Starts mit mehr als 25 Punkten Gewinn bei einer
Nullwahrscheinlichkeit von 0,5 unter 0,05 / 4 liegen.

Ergänzend berichten wir die Zeitpunkte des Auslösens, die
18 vollständigen Fälle mit jeweils 24 richtigen Entscheidungen
je Start und die exakte Weiterleitung unbekannter Zeichen.
Die [unabhängige Nachrechnung](audit_window_confirmation.py)
prüft Eingangszeiten, Zellaktivität und paarweise Vergleiche.

[clock]: https://github.com/SirGator/NERVA_Modell/blob/6584ea7c9329e6869659cc381b6346abd6d570a6/research/examples/sensory_organization/timed_visual/clock.rs
