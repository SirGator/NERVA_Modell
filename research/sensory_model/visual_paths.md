# Welche Verbindungen ändern die Tastenauswahl nach zwei Bildfolgen?

Bei der Paarregel wählte das reguläre Sehmodell nach dem Lernen in
**54 von 2.304 Bildprüfungen** andere Kanäle als nach denselben Bildern
ohne Gewichtslernen. In **18 Fällen** wechselte es zwischen zwei
gewöhnlichen Tasten. Die übrigen Änderungen betrafen Modifikatoren oder
einen Gleichstand. Die beiden Dreifaktorvarianten veränderten viele
Gewichte im Kern und am Eingang, aber in keinem Fall die Kanalwahl.

Vier Hemisphären mit je vier Zellgruppen verringerten die Zahl
veränderter Kerngewichte gegenüber der räumlichen Schaltung in jedem
der 24 Starts beider Profile. Eine zuverlässigere Zuordnung zur ersten
Übung lässt sich daraus bisher nicht ableiten. Bereits mit festen
Gewichten unterscheidet sich die Wahl der beiden Schaltungen bei über
der Hälfte der Prüfungen. Für einen fairen Gedächtnisvergleich müsste
sich dieselbe Bildaufgabe in beiden Schaltungen eindeutig der ersten
Übung zuordnen lassen. Das gelang nur selten.

[Versuchsplan A, C und E](SENSORY_DIAGNOSE_PLAN.md) ·
[Vorheriger Vergleich der Speicherverfahren](visual_carry.md) ·
[Versuch im regulären Sehmodell](../examples/visual_placement/interference.rs) ·
[Nachrechnung](#nachrechnung)

## Was das Modell sah

Jedes Netz hat 768 deterministische RGB-Kanäle (16 × 16 × 3),
256 Verarbeitungszellen und 105 Motorzellen. Die lokalen chemischen
Felder waren aktiv. Die Lernregel wurde ausdrücklich festgelegt.
Die Topologie blieb fest. Aktionsrückmeldung und Homöostase waren
ausgeschaltet. Es gab weder einen Gast noch eine vorgegebene richtige
Taste. Das hier geprüfte Modell erhält
[archivierte Bildkontraste](audit_visual_placement.py#L22-L58).
Der [Versuch zur ausbleibenden Desktopantwort](../observatory/MOTOR_INPUT.md)
prüft eine andere Situation.

* Block A enthielt die Zeichen i und m, Block B die Zeichen c und x.
  Jede Reihenfolge wurde vom selben Ausgangsmodell aus geprüft. Pro
  Block kamen 24 Bilder zu je 50 ms und zwei schwarze Bilder zum
  Einsatz. Vier Verläufe erlaubten Gewichtslernen in keinem Block,
  nur im ersten, nur im zweiten oder in beiden.
* Nach den letzten zwei schwarzen Bildern wurde das Lernen angehalten.
  Weitere 98 leere Fenster vervollständigten die Pause von fünf
  Modellsekunden. Für jedes der zwölf zurückgehaltenen Bilder und das
  schwarze Kontrollbild wurde eine eigene Kopie geprüft. Pro Start und
  Schaltung ergaben sich 24 Bildprüfungen aus beiden Reihenfolgen und
  zwei gesonderte Schwarzproben je Verlauf.
* Die 24 Starts 31900 bis 31923 wurden in allen Schaltungen verwendet.
  Für den Motortausch C ist 31900 ein gesonderter Pilot.
  E nutzt alle 24 zur Erklärung des Befunds und **zwölf neue Starts**
  32200 bis 32211 als separate Gruppe. Bilder und Reihenfolgen des
  gleichen Starts sind abhängige Messungen.

## A. Was kommt vom Lernsignal bis zur Tastatur?

Die Werte zählen jeweils den Unterschied zwischen Lernen in beiden
Blöcken und fester Gewichtung während derselben Bilder. Bei Gewichten
zählt je Kontakt und Reihenfolge allein der Endwert. Der Nenner pro
Regel beträgt 589.824 visuelle, 196.608 rekurrente und 161.280
motorische Kontaktvergleiche. Eine geänderte Impulsfolge kann einen
anderen Zeitpunkt bei gleicher Impulszahl bedeuten.

| Lernregel | Bild → Kern | Im Kern | Kern → Motorik | Andere Kernimpulsfolgen | Andere Motorimpulsfolgen | Andere Kanalwahl |
|---|---:|---:|---:|---:|---:|---:|
| Dreifaktor, direkt | 43.140 | 7.392 | 0 | 14 | 8 | 0 |
| Dreifaktor, Restbeträge | 93.789 | 11.251 | 0 | 25 | 16 | 0 |
| Paarregel | 98.598 | 11.513 | 26.290 | 1.263 | 1.196 | 54 |

Unter der Paarregel änderten sich in 477 Prüfungen die Impulszahlen
je Kernzelle, in 606 diejenigen je Motorzelle. Bei der Kanalwahl lag
in 16 der 24 Starts mindestens ein Unterschied vor. Die folgenden
Vergleiche stellen die **Zahl der Abweichungen** von der jeweiligen
Kontrolle gegenüber. Mehr Abweichungen bedeuten keine größere
Treffsicherheit. Beide Dreifaktorvarianten liefern dieselbe Spalte
für den Vergleich mit der Paarregel.

| Profil und Kern | Kernfolgen geändert / 576 | Motorfolgen geändert / 576 | Andere Kanalwahl / 576 | Starts mit mehr / gleich vielen / weniger Abweichungen |
|---|---:|---:|---:|---:|
| Kortikal, räumlich | 463 | 458 | 20 | 8 / 16 / 0 |
| Kortikal, vier Teile | 248 | 309 | 17 | 7 / 17 / 0 |
| Hippocampal, räumlich | 343 | 254 | 9 | 5 / 19 / 0 |
| Hippocampal, vier Teile | 209 | 175 | 8 | 6 / 18 / 0 |

### Warum die Dreifaktorregel hier kein Motorgewicht ändern kann

Für genau diese Konfiguration gilt eine Invariante. Die
[Initialisierung](../../Modell/src/model/topology.rs#L114-L142)
weist nur Verarbeitungszellen besondere Rezeptoren zu. Die Motorzellen
beginnen mit dem [Standardprofil](https://github.com/SirGator/NERVA/blob/4f2a8de084ebab9c90eb8ce10b8d6f9ae9946d51/src/core/neuron.rs#L125-L132).
Dessen vier Empfindlichkeiten sind null. Damit ist das
[lokale Lernsignal](https://github.com/SirGator/NERVA/blob/4f2a8de084ebab9c90eb8ce10b8d6f9ae9946d51/src/core/modulation.rs#L90-L137)
$m_j=0$ für jede Motorzelle $j$, auch bei einem aktiven Feld.

Die [Dreifaktorregel](https://github.com/SirGator/NERVA/blob/4f2a8de084ebab9c90eb8ce10b8d6f9ae9946d51/src/learning/pair_stdp.rs#L658-L711)
multipliziert das Zeitintegral der Lernspur $E_{ij}$ mit der Lernrate
und dem Signal der Zielzelle. Es gilt $\Delta w_{ij}=\eta E_{ij}m_j=0$.
Der [Restbetrag am Anfang](https://github.com/SirGator/NERVA/blob/4f2a8de084ebab9c90eb8ce10b8d6f9ae9946d51/src/core/synapse.rs#L148-L155)
ist null. Bei einem Gewicht innerhalb der Grenzen liefert die
[Speicherregel](https://github.com/SirGator/NERVA/blob/4f2a8de084ebab9c90eb8ce10b8d6f9ae9946d51/src/learning/weight_update.rs#L159-L207)
für Eingangsänderung null und Rest null wieder dasselbe Gewicht und
Rest null. Durch Induktion gilt dies für jeden Schritt, solange
Rezeptoren, Signalquelle und Kontaktbestand unverändert bleiben und
kein anderer Mechanismus Gewichte schreibt. Schon ein altes Restguthaben
oder ein erzwungenes Signal würde diese Begründung ändern.

Die [Paarregel](https://github.com/SirGator/NERVA/blob/4f2a8de084ebab9c90eb8ce10b8d6f9ae9946d51/src/learning/pair_stdp.rs#L489-L507)
darf den zeitlichen Paarbeitrag unmittelbar anwenden. Ein Wechsel der
Regel betrifft alle drei Projektionen. Ein eingefrorenes Motorgewicht
kann weiterhin veränderte Signale aus dem Kern weiterleiten. Aus der
Invariante folgt daher keine allgemeine Gleichheit der Tasten.

### 2.304 aktive Ausgaben können viele fehlende Entscheidungen enthalten

Der [Decoder für die vollständige Tastatur](../../nerva-qemu/src/motor_decoder.rs#L185-L252)
behält aktive Modifikatoren unabhängig bei. Unter den gewöhnlichen
Tasten gewinnt die höchste Impulszahl, bei gleicher Zahl der
früheste erste Impuls. Bleiben mehrere Führende, fehlt die
gewöhnliche Taste. Im Versuch waren auf jedem Prüfzeichen Kanäle
aktiv. Bei der Paarregel blieben nach dem Lernen in 596 Fenstern
allein Modifikatoren, gegenüber 593 in der Kontrolle. In jedem
dieser Fälle gab es motorische Impulse für mehrere gewöhnliche
Tasten mit exakt gleichem Spitzenwert und gleicher frühester Zeit.

Die folgende nachträgliche Aufteilung trennt die 54 Fälle. Die
Modifikatoren sind nur in der letzten Spalte allein ausschlaggebend.

| Profil und Kern | Andere gewöhnliche Taste | Gewöhnliche Taste entfällt | Eine kommt hinzu | Nur Modifikatoren ändern sich |
|---|---:|---:|---:|---:|
| Kortikal, räumlich | 10 | 6 | 0 | 4 |
| Kortikal, vier Teile | 0 | 2 | 4 | 11 |
| Hippocampal, räumlich | 5 | 0 | 1 | 3 |
| Hippocampal, vier Teile | 3 | 2 | 2 | 1 |
| **Gesamt** | **18** | **10** | **7** | **19** |

Diese Zählung betrifft die gemeinsame ISO-105-Auslese. Die
getrennten Desktopkanäle für Tastatur, Richtung und Maustasten
haben eigene Regeln.

## C. Was passiert beim Tausch der Motorgewichte?

Nach der Pause erhält der trainierte Zustand die Motorgewichte der
Kontrolle. Getrennt erhält die Kontrolle die trainierten Motorgewichte.
Die vollständigen Kernimpulse stimmen je Kopie mit ihrem Empfänger
überein. Das [native Prüfprogramm](../examples/visual_placement/interference.rs)
kontrolliert jede Kante, das erneute Schreiben desselben Werts und die
Wiederherstellung des übrigen Zustands beim Rücktausch.

Die 23 Starts ab 31901 liefern 552 Prüfungen je Schaltung. Klammern
zeigen die Zahl der Starts mit mindestens einem entsprechenden Fall.

| Profil und Kern | Ursprünglich verschieden | Kontrolle zurückgewonnen | Trainierte Wahl übertragen | Beides | Beide Wahlen bleiben beim Empfänger |
|---|---:|---:|---:|---:|---:|
| Kortikal, räumlich | 16 (7) | 3 (2) | 3 (2) | 3 (2) | 13 (6) |
| Kortikal, vier Teile | 17 (7) | 4 (2) | 4 (2) | 4 (2) | 13 (5) |
| Hippocampal, räumlich | 7 (4) | 1 (1) | 1 (1) | 1 (1) | 6 (3) |
| Hippocampal, vier Teile | 8 (6) | 1 (1) | 1 (1) | 1 (1) | 7 (5) |

Von 2.208 Prüfungen unterschieden sich 48 in 15 Starts. **9 Fälle** in
5 Starts folgten den Motorgewichten beidseitig, **39** in 13 Starts
blieben beim Empfänger. Die Startmengen überschneiden sich. Unter
den 2.160 gleichen Ausgangswahlen änderte der isolierte Tausch keine.
Ohne Modifikatoren blieben 30 Unterschiede, davon 3 mit beidseitigem
Wechsel. Im Piloten 31900 gab es 6 Unterschiede aus 96 Prüfungen,
davon 4 im kortikalen und 2 im hippocampalen räumlichen Kern. Einer
der beiden hippocampalen Fälle folgte den Motorgewichten.

Der Test erfasst den unmittelbaren Einfluss der Motorprojektion in
zwei Hintergründen. Er lässt offen, ob ein anderer Teil des Netzes
in einem dritten Hintergrund die gleiche Entscheidung ändern kann.

## E. Alle 16 Kombinationen aus den beiden Vorgeschichten

Der Vergleich C ändert die Motorprojektion in beiden Richtungen.
Als Erweiterung wählen wir unabhängig die Herkunft der Gewichte
vom Bild in den Kern, im Kern und vom Kern zur Motorik sowie
die Herkunft des übrigen Zell- und Netzzustands. Der Empfänger gibt
diesen Restzustand vor. Die drei Gewichtssätze stammen jeweils aus
dem Verlauf mit beiden Lernblöcken oder aus der Kontrolle.
Es gibt $2^4=16$ Kombinationen pro Prüfzeichen. Die ursprünglichen
Antworten und die beiden Motortausche sind darin enthalten.

### Wann reicht genau ein Bestandteil aus?

Für ein bestimmtes Prüfzeichen sei $F(x)$ die ausgegebene Kanalmenge,
mit vier Binärwerten $x=(v,r,m,s)$ für Bildgewichte, rekurrente
Gewichte, Motorgewichte und Restzustand. Null bezeichnet jeweils
die Kontrolle, eins den trainierten Zustand. Der Ausgangsunterschied
liegt zwischen $a=F(0,0,0,0)$ und $b=F(1,1,1,1)$.

Ein Faktor ist **wirksam**, falls bei mindestens einer Belegung der
anderen drei der isolierte Wechsel dieses Faktors die Antwort ändert.
Ein Faktor **erklärt den Ausgangsunterschied allein**, wenn $a\ne b$
und die Antwort bei allen 16 Belegungen genau dem Wert des Faktors
folgt, also $a$ bei null und $b$ bei eins liefert.

**Beweis der eindeutigen Zuordnung.** Ist nur ein Faktor wirksam,
können wir bei festem Wert dieses Faktors jede andere Belegung durch
schrittweises Ändern der übrigen drei erreichen, ohne die Ausgabe zu
verändern. Die acht Belegungen auf der Nullseite liefern daher alle
$a$ und die acht auf der Einsseite alle $b$. Die Werte müssen verschieden
sein, sonst wäre auch der letzte Faktor wirkungslos. Umgekehrt ist
bei dieser Tabelle einzig der angegebene Faktor wirksam. Damit
sind beide Prüfwege gleichwertig, auch für mehr als zwei mögliche
Tastenkombinationen. Mehrere wirksame Faktoren zeigen eine Abhängigkeit
von mehreren Komponenten. Die Prüfung kann weder einzelne wirksame
Synapsen noch den Zeitpunkt des Lernens bestimmen.

Für binäre Antworten gibt es $2^{16}=65\,536$ mögliche Tabellen.
Zwei sind konstant, acht hängen von genau einem Faktor ab. Bei jedem
Faktor sind $2^8=256$ Tabellen von diesem unabhängig, weil die Werte
der acht Paare übereinstimmen müssen. Der [vollständige Test](test_visual_factorial.py)
zählt diese Fälle und prüft zusätzlich Beispiele mit dritten Antworten.

### Wie zwei Effekte einander verdecken

Start 31901, kortikal, räumlicher Kern, A vor B, Bildindex 40
(Zeichen i, Ansicht `bold`). Kontrolle und trainiertes Modell
liefern jeweils die gewöhnliche Taste auf Kanal 56. Die folgende
Tabelle gilt für beide Motorprojektionen und beide Restzustände.

| Bildgewichte | Kerngewichte | Gewöhnlicher Kanal |
|---|---|---|
| Kontrolle | Kontrolle | 56 |
| Trainiert | Kontrolle | keiner |
| Kontrolle | Trainiert | 56 |
| Trainiert | Trainiert | 56 |

In der zweiten Zeile erreichen die Kanäle 39 und 56 je vier Impulse,
beide mit dem ersten bei 9.669 µs nach dem archivierten Fensteranfang.
Der Decoder enthält sich. In der ersten Zeile führt Kanal 56 mit
vier Impulsen vor Kanal 38, dessen erster von ebenfalls vier Impulsen
erst bei 10.244 µs liegt. Der isolierte Wechsel der Bildgewichte hat
somit eine Wirkung, die nach dem zusätzlichen Wechsel der Kerngewichte
verschwindet. Die ursprüngliche Paarung allein übersieht diesen Fall.

### Welche Antworten sich einem einzelnen Faktor zuordnen lassen

Die Ausgangspaare unterscheiden sich nur bei einem kleinen Teil
der Bilder. Die Zahlen vor den Klammern zählen Bilder, die Zahlen
in Klammern die Zahl der Starts mit mindestens einem solchen Fall.
Die bisherigen 24 Starts einschließlich Pilot liefern insgesamt 2.304
Prüfungen, die neuen zwölf weitere 1.152. Pro Start und Schaltung
sind es jeweils 24. Die vier Einzelkomponenten und die Spalte für
mehrere Faktoren zerlegen die
unterschiedlichen Ausgangswahlen. Die letzte Spalte zählt getrennt
**gleiche** Wahlen, die sich bei mindestens einer Mischbedingung
ändern.

| Gruppe und Kern | Verschiedene Ausgaben | Nur Bildgewichte | Nur Kerngewichte | Nur Motorgewichte | Nur Restzustand | Mehrere Faktoren | Änderung nur beim Mischen |
|---|---:|---:|---:|---:|---:|---:|---:|
| Bisher, kortikal, räumlich | 20 (8) | 0 | 16 (7) | 1 (1) | 0 | 3 (2) | 12 (5) |
| Bisher, kortikal, vier Teile | 17 (7) | 6 (3) | 7 (3) | 4 (2) | 0 | 0 | 9 (4) |
| Bisher, hippocampal, räumlich | 9 (5) | 2 (2) | 5 (2) | 2 (2) | 0 | 0 | 5 (3) |
| Bisher, hippocampal, vier Teile | 8 (6) | 6 (4) | 0 | 1 (1) | 0 | 1 (1) | 0 |
| Bisher, **gesamt** | 54 (16) | 14 (7) | 28 (11) | 8 (5) | 0 | 4 (3) | 26 (8) |
| Neu, kortikal, räumlich | 16 (6) | 5 (3) | 9 (3) | 0 | 0 | 2 (1) | 5 (3) |
| Neu, kortikal, vier Teile | 2 (1) | 0 | 2 (1) | 0 | 0 | 0 | 4 (2) |
| Neu, hippocampal, räumlich | 3 (2) | 1 (1) | 0 | 0 | 0 | 2 (1) | 2 (1) |
| Neu, hippocampal, vier Teile | 4 (2) | 1 (1) | 2 (1) | 0 | 0 | 1 (1) | 0 |
| Neu, **gesamt** | 25 (9) | 7 (4) | 13 (4) | 0 | 0 | 5 (3) | 11 (5) |
| Bisher, ohne Modifikatoren | 35 (13) | 10 (6) | 21 (9) | 3 (3) | 0 | 1 (1) | 24 (7) |
| Neu, ohne Modifikatoren | 16 (7) | 6 (3) | 7 (3) | 0 | 0 | 3 (2) | 13 (5) |

Bei der nächsten Zählung genügt je Faktor ein einziger wirksamer
Wechsel unter den acht Hintergründen der übrigen Faktoren. Ein
Bild kann dabei mehrfach zählen, einschließlich der Bilder mit
gleichen Ausgangswahlen.

| Gruppe und Auslese | Bildgewichte | Kerngewichte | Motorgewichte | Restzustand |
|---|---:|---:|---:|---:|
| Bisher, alle Kanäle | 44 (15) | 58 (16) | 10 (6) | 0 |
| Bisher, ohne Modifikatoren | 35 (13) | 46 (13) | 3 (3) | 0 |
| Neu, alle Kanäle | 23 (9) | 29 (8) | 0 | 0 |
| Neu, ohne Modifikatoren | 22 (8) | 23 (8) | 0 | 0 |

Unter den früheren Starts einschließlich Pilot wechselten in C zehn
Ausgaben mit den Motorgewichten. Nur **acht** folgen ihnen bei
allen Kombinationen. Bei den übrigen beiden wirken weitere Faktoren.
Bei einer früheren und zwei neuen Prüfungen mit verschiedenen
Endpunkten ergab mindestens eine Mischbedingung eine dritte Antwort.

Für die **zwölf neuen Starts** ändert das Lernen in 25 von 1.152
Fällen die Kanalwahl. In 13 Fällen erklärt die Herkunft der
rekurrenten Gewichte allein die Differenz, in sieben die der
Bildgewichte. Fünf erfordern mehrere Komponenten. Die Motorprojektion
wirkt hier in keinem der acht Hintergründe auf die Kanalwahl.
Der frühere Motorbefund gilt folglich nicht durchgängig.

Nach der fünfsekündigen Pause ergab der Wechsel des Restzustands
bei identischen Gewichten in allen acht Gewichtskombinationen
identische Kern- und Motorimpulse einschließlich Zeitpunkten.
Diese nachträgliche Prüfung umfasst 27.648 Paare aus beiden Gruppen
ohne die Schwarzproben. Andere Pausendauern, laufendes Lernen und
Rückkopplung aus dem Gast erfordern eigene Prüfungen.

## Was leisten die vier Hemisphären mit Zellgruppen?

### Welche Bestandteile tatsächlich kontrolliert sind

Die [Verschaltung mit vier Teilen](../../Modell/src/model/hemispheres.rs#L94-L152)
enthält vier Hemisphären mit je 64 Zellen, darin je vier Gruppen mit
16 Zellen. Jede Quelle hat zwei Ziele in der eigenen Gruppe, eines
in der nächsten und eines in der nächsten Hemisphäre.
Das ergibt 512, 256 und 256 rekurrente Kontakte. Die
[mathematische Reichweitenanalyse](region_paths.md) behandelt die
Wege im Ring und ihre Veränderung während der Entwicklung.
In der vorliegenden Bildstudie bleiben die Kontakte fest.

**Innerhalb desselben Profils** behalten die zwei Schaltungen
die visuellen und motorischen Projektionen sowie die Anfangsgewichte
und Laufzeiten der vier rekurrenten Plätze je Quelle. Die Zielzellen
ändern sich. Damit ändern sich Kontaktlängen und Übertragungsstärke.
Im hippocampalen Profil folgen auch die
[Parameter der kurzfristigen Übertragung](../../Modell/src/model/topology.rs#L465-L495)
den Endpunkten. Die vierteilige Variante kombiniert die Einteilung,
die lokale Gruppenstruktur, die Zielverteilung und den gerichteten
Brückenring. Ein isolierter Effekt der Hemisphärenzahl erfordert
[passende weitere Schaltungen](visual_hemispheres.md).

**Zwischen den Profilen** ist ein gleicher Startwert eine schwächere
Kontrolle. Die [Auswahl der rekurrenten Ziele](../../Modell/src/model/topology.rs#L275-L344)
verbraucht je Profil unterschiedlich viele Zufallszahlen. Dadurch
verändern sich auch spätere Ziehungen aus demselben Strom. Die visuellen
Verbindungen und ihre Anfangsgewichte stimmen überein. Bei den
vier Teilen stimmen auch die rekurrenten Endpunktpaare überein.
Aber von 20.160 gerichteten kortikalen Verbindungen zur Motorik
fehlen über die 24 Starts **19.409** im jeweiligen hippocampalen
Gegenstück. Hier werden je Start Mengen von Quell-Ziel-Paaren
verglichen, unabhängig von der Kontaktkennung. Zusätzlich weichen
24.561 von 24.576 rekurrenten Laufzeiten am gleichen Kontaktplatz ab.
Ein Vergleich der beiden Profile erfasst deshalb die gesamte
Konfiguration inklusive der anfänglichen Auslese. Er isoliert keine
Wirkung eines einzelnen Hirnareals.

### Ändert die Schaltung bereits ohne Gewichtslernen die Wahl?

Ja. Wir vergleichen in dieser nachträglichen Kontrolle bei demselben
Start, Profil, Bild und derselben Reihenfolge die beiden Schaltungen.
Die Eingangsbilder stimmen überein. Mit festen Gewichten können sich
Zellzustände und Freisetzung während der Bilder weiterhin entwickeln.

| Profil | Verschiedene Kanalwahl bei festen Gewichten | Verschiedene Kanalwahl nach Lernen | Verschieden → gleich | Gleich → verschieden |
|---|---:|---:|---:|---:|
| Kortikal | 354 / 576 | 344 / 576 | 11 | 1 |
| Hippocampal | 312 / 576 | 312 / 576 | 4 | 4 |

Auch ohne Modifikatoren unterscheiden sich bei festen Gewichten
273 bzw. 229 Wahlen. Der Schaltungswechsel beeinflusst unter diesen
Bedingungen die konkrete Ausgabe deutlich häufiger als das Lernen
bei gleicher Schaltung. Die beiden gleichen Summen im hippocampalen
Profil verbergen gegenläufige Änderungen einzelner Antworten.
Für die Frage nach dem Lernen braucht deshalb jede Schaltung
ihren eigenen Kontrollverlauf.

### Was sich im Inneren ändert

Bei der Paarregel haben die vierteiligen Schaltungen in den
24 ursprünglichen Starts folgende Anzahlen veränderter Endgewichte.
Die Nenner zählen die Kontakte einmal je Reihenfolge und Start.

| Profil | Räumlicher Kern, alle | Vier Teile, alle | In der Zellgruppe | Zur nächsten Gruppe | Zur nächsten Hemisphäre |
|---|---:|---:|---:|---:|---:|
| Kortikal | 5.066 / 49.152 | 1.776 / 49.152 | 896 / 24.576 | 412 / 12.288 | 468 / 12.288 |
| Hippocampal | 3.642 / 49.152 | 1.029 / 49.152 | 519 / 24.576 | 234 / 12.288 | 276 / 12.288 |

Die Brücken ändern sich bezogen auf die verfügbare Zahl von
Kontakten etwas häufiger als die gruppeninternen Verbindungen.
Das gilt für die Summe. Je Start gibt es kortikal 13 höhere, zwei
gleiche und neun niedrigere Quoten, hippocampal 11 / 3 / 10.

Innerhalb beider Profile fällt die Zahl veränderter Kerngewichte
in allen 24 gepaarten Starts. Die Zahl veränderter Kernimpulsfolgen
fällt in 23 der 24 kortikalen und 22 der 24 hippocampalen Starts.
Der Unterschied bei der Kanalwahl ist viel kleiner. Von 576 Prüfungen je Profil
sinkt die Anzahl veränderter Ausgaben von 20 auf 17 und von 9 auf 8.
Der gepaarte Median der Differenz pro Start ist in beiden Fällen null.

Für jeden Start ziehen wir in jedem Profil den Wert des räumlichen
Kerns vom Wert des vierteiligen Kerns ab. Anschließend subtrahieren
wir die kortikale Differenz von der hippocampalen. Bei veränderten
Kernimpulsfolgen ist diese Differenz der Differenzen in 16 Starts positiv, einmal null
und in sieben negativ. Ihr Median ist +2 von 24. Bei der Kanalwahl
sind es 9 / 10 / 5 Starts bei einem Median von null.
Das sind nachträgliche Beschreibungen zweier vollständiger
Konfigurationen. Seltener veränderte Aktivität kann ebenso auf
schwächeren Erwerb wie auf weniger Störung hindeuten.

### Warum die Bezugsgröße beim Erhalt entscheidend ist

Die erste Übung ist einer Antwort nur dann zuordenbar, wenn Lernen
allein im ersten Block eine andere Antwort erzeugt als **beide**
Kontrollen, also kein Lernen und Lernen allein im zweiten Block.
Exakt erhalten ist eine so zuordenbare Antwort, die nach Lernen in
beiden Blöcken vollständig der ersten allein entspricht. Die
Kernantwort umfasst alle Zellkennungen und Impulszeiten.

| Profil und Kern | Kernantwort verändert durch Lernen allein im ersten Block | Davon zuordenbar | Davon exakt erhalten | Zweiter Block exakt erhalten | Tastenauswahl des ersten Blocks verändert / zuordenbar / erhalten |
|---|---:|---:|---:|---:|---:|
| Kortikal, räumlich | 156 | 68 | 19 | 18 | 7 / 1 / 0 |
| Kortikal, vier Teile | 76 | 20 | 11 | 13 | 3 / 1 / 1 |
| Hippocampal, räumlich | 105 | 50 | 29 | 31 | 4 / 3 / 3 |
| Hippocampal, vier Teile | 56 | 29 | 22 | 23 | 3 / 2 / 2 |

Je Zeile gibt es 288 Bilder des ersten und 288 des zweiten Blocks.
Bei der Paarregel blieben damit 6 von 7 zuordenbaren Tastenauswahlen
des ersten Blocks exakt erhalten. Die 7 stammen aus 1.152 Prüfungen.
Bei den Dreifaktorregeln war keine erste Kanalwahl unterscheidbar.

Unter den zuordenbaren Kernantworten steigt der Anteil exakt erhaltener
Fälle bei vier Teilen von 19/68 auf 11/20 und von 29/50 auf 22/29.
Gleichzeitig fällt der Erhalt bezogen auf alle 288 Prüfungen. Das
folgt aus der Identität für die Anzahl $R$ exakter Erhalte, die
Anzahl $Z$ zuordenbarer Bilder und die Gesamtzahl $N$ bei $Z>0$.

$$
\frac{R}{N} = \frac{Z}{N}\,\frac{R}{Z}
$$

Der Rückgang bei $Z/N$ überwiegt hier den Anstieg bei $R/Z$.
Zudem sind fast immer verschiedene Bilder übrig. In der nachträglichen Prüfung auf
denselben Start, dieselbe Reihenfolge und dasselbe Bild bleiben
kortikal nur **3 von 288** gemeinsam zuordenbar. Einmal erhält nur
die räumliche Schaltung die Antwort, zweimal nur die vierteilige.
Hippocampal bleiben **8 von 288** aus sechs Starts. In fünf Fällen
erhalten beide Schaltungen die Antwort, einmal nur die vierteilige,
zweimal keine. Ob vier Hemisphären die Interferenz verringern,
bleibt damit offen.

## Was sich in den zwölf neuen Starts wiederholt

Der vorab geplante Test E verwendete neue Anfangsnetze und dieselbe
Bildsammlung. Zusätzlich vergleichen wir bei der Paarregel
nachträglich die beiden Schaltungen. Die erste Zahlenangabe je
Feld gilt für den räumlichen Kern, die zweite für die vier Teile.

| Merkmal | Kortikal | Hippocampal |
|---|---:|---:|
| Geänderte innere Gewichte je 24.576 Kontaktvergleiche | 2.550 → 825 | 1.720 → 462 |
| Geänderte Kernimpulsfolgen je 288 Prüfungen | 225 → 120 | 179 → 115 |
| Geänderte Motorimpulsfolgen je 288 Prüfungen | 220 → 136 | 158 → 101 |
| Andere Kanalwahl gegenüber der eigenen Kontrolle je 288 | 16 → 2 | 3 → 4 |
| Erste Kernantwort eindeutig zuordenbar je 144 | 40 → 12 | 30 → 16 |
| Erste Kernantwort exakt erhalten je 144 | 13 → 7 | 16 → 8 |
| Zweite Kernantwort exakt erhalten je 144 | 13 → 11 | 9 → 9 |

* **Innere Gewichte.** Die vier Teile verringerten die Zahl
  veränderter Kerngewichte erneut in allen zwölf Starts je Profil.
  In den Gruppen, zur Nachbargruppe und über die Brücken veränderten
  sich kortikal 413, 217 und 195, hippocampal 242, 112 und 108
  Endgewichte bei 12.288, 6.144 und 6.144 Möglichkeiten. Diesmal änderten
  sich die Brücken pro Kontakt in beiden Profilen etwas seltener
  als die Verbindungen innerhalb der eigenen Zellgruppe.
* **Ausgabe.** In jedem Start unterschieden sich die beiden
  Schaltungen bereits bei festen Gewichten. Das betraf 168 von
  288 Prüfungen im kortikalen und 156 im hippocampalen Profil.
  Nach dem Lernen waren es 163 und 158. Von den 25 Änderungen
  gegenüber der jeweils eigenen Kontrolle wechselten acht die
  gewöhnliche Taste, sieben verloren sie, eine kam hinzu und neun
  betrafen nur Modifikatoren.
* **Erhalt.** Von 144 Prüfungen je Profil blieben kortikal zwei
  und hippocampal vier gemeinsam zuordenbar. In einem der zwei
  kortikalen Fälle gelang beiden Schaltungen der exakte Erhalt,
  im anderen keiner. In den vier hippocampalen Fällen gelang er
  beiden. Bei keiner dieser sechs gemeinsamen Prüfungen zeigte
  eine Schaltung allein einen Vorteil.

Der robusteste Befund dieser Bildfolgen betrifft die Abhängigkeit
von der Anfangsverschaltung. Die Zahl veränderter rekurrenter
Gewichte sinkt übereinstimmend. Die Änderungen der Tastenauswahl
und des Erhalts fallen je Profil und Stichprobe verschieden aus.

## Welche Prüfung als Nächstes lohnt

1. **Startmodelle zwischen den Profilen angleichen.** Bei identischer
   Bildprojektion zusätzlich die Motorquellen, Anfangsgewichte und
   Laufzeiten abgleichen. Dann die elektrischen, chemischen und
   kurzfristigen Eigenschaften auf getrennten Kopien variieren.
   Ein unterschiedlicher Ausgang bei aktuell verschiedenen Motorquellen
   lässt sich keiner bestimmten regionalen Funktion zurechnen.
2. **Hemisphären und innere Geometrie getrennt prüfen.** Bei gleichem
   Kontaktbudget eine gemischte Einzelgruppe mit vier gemischten
   Gruppen und anschließend vier gemischte mit vier intern
   gegliederten Gruppen vergleichen. Die Verteilung der Abstände
   und die Zahl der Quellen pro Ziel kontrollieren. Dabei Erwerb,
   gemeinsame Zuordenbarkeit und Erhalt separat ausweisen.
3. **Aufgabe mit überprüfbarer Wirkung.** Um einen Vorteil einer
   [zusätzlichen Region für zeitliche Koordination](../KLEINHIRN_MATHEMATIK.md)
   zu prüfen, zuerst eine
   eindeutig erworbene, bildabhängige Handlung zeigen. Danach die
   Verzögerung bis zur sichtbaren Konsequenz variieren. Vergleiche
   dieselbe Anzahl Zellen und Kontakte mit zufällig vertauschten
   Eingängen, vertauschten Zeitbeziehungen und intakter Kopplung.
   Wenn sich nur die Tastenhäufigkeit ändert, ist die
   Vorhersagehypothese weiterhin offen.

## Nachrechnung

Im Verzeichnis `research` genügen für die Archivprüfung Python und
NumPy. Die Programme rekonstruieren die Bilder, Übungsfolgen,
rezeptorseitigen Impulszahlen, Schaltungen und Kanalwahl. Für den
Eingriff prüfen sie die Herkunft jedes Gewichts als Bitmuster,
die Zeitgrenzen, die Kernimpulse in sämtlichen ausschließlich
motorisch verschiedenen Paaren und die Schwarzproben. Bei den
Kontrollbildern blieb die Ausgabe in allen Verläufen leer.

| Messung | Daten und Prüfwerte | Programm |
|---|---|---|
| Zwei Dreifaktorvarianten | [192 Netze](results/visual-carry.jsonl.xz) | [Frühere Prüfung](audit_visual_carry.py) |
| Paarregel und Tausch der Motorprojektion | [96 Netze](results/visual-paths.jsonl.xz) · [Werte je Start und Prüfwerte](results/visual-paths-estimates.json.gz) | [Vergleich A und C](visual_paths.py) · [Tests](test_visual_paths.py) |
| Alle Herkunftskombinationen | [144 Netze](results/visual-factorial.jsonl.xz) · [Werte je Start und Prüfwerte](results/visual-factorial-estimates.json.gz) | [Vergleich E](visual_factorial.py) · [Tests](test_visual_factorial.py) |

```sh
export OPENBLAS_NUM_THREADS=1
python3 -B -m unittest sensory_model.test_visual_paths sensory_model.test_visual_factorial
python3 -B -m sensory_model.visual_paths
python3 -B -m sensory_model.visual_factorial
```

Alle 288 Wiederholungen ohne den Gewichtstausch stimmten mit den
jeweiligen Referenzverläufen überein. Das umfasst 192 Netze aus dem
früheren Dreifaktorversuch und 96 Netze mit Paarregel. Von den
144 erweiterten Läufen in E lagen beim Abbruch des Prozesses 58
abgeschlossene Datensätze vor. Die Fortsetzung mit demselben
Programm ergänzte die restlichen 86. Die Daten bestehen aus
selbstständigen Prüfungen. Es wurde kein laufendes Netz über eine
unvollständige Prüfung hinweg fortgeschrieben.

Die archivierten Prüfsummen in `records` betreffen jeweils den
kanonischen Auftrag und die vollständige Antwort ohne Rechnerlaufzeit.
Die archivierbare Auswertung der 288 Wiederholungen ohne Tausch
setzt den exakten Vergleich aller Daten mit den beiden früheren
Bedingungen und dem unveränderten Teil der neuen Paarbedingung
voraus. Das erste Prüfprogramm rechnet diese erwarteten Prüfsummen
aus den Archiven nach. Die vollständigen Wiederholungsdateien sind
dadurch nicht doppelt im Repository nötig. Der Vergleich E prüft alle
96 bereits vorhandenen Netze aus C erneut gegen die erweiterten
Verläufe. Die Ableitungen zu den Profilen, der Ausgabekonkurrenz und
dem gemeinsamen Nenner sind **nachträgliche Auswertungen**.

Zur Wiederholung der Simulationen wird zusätzlich das Projekt
`NERVA` neben `NERVA_Modell` mit dem im
[Bauprogramm](build.py) angegebenen Git-Stand sowie eine eingerichtete
Rust-Umgebung benötigt. Ein neuer Zielordner trennt die Daten von
bereits laufenden Untersuchungen. Für einen Neuaufbau dürfen sich
die Kennungen der ausführbaren Programme ändern. Die Prüfsummen
der Aufträge und Antworten müssen übereinstimmen.

```sh
run=$(mktemp -d)
CARGO_TARGET_DIR="$run" python3 -B -S -m sensory_model.build --offline --test --visual-placement
binary="$run/release/examples/visual_placement"
python3 -B -m sensory_model.visual_paths \
  --binary "$binary" --folder "$run/cross" --archive "$run/visual-paths.jsonl.xz" \
  --repeat-binary "$binary" --repeat "$run/standard"
python3 -B -m sensory_model.visual_factorial \
  --binary "$binary" --folder "$run/all" --archive "$run/visual-factorial.jsonl.xz" \
  --original "$run/visual-paths.jsonl.xz"
```
