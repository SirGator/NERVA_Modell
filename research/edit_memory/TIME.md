# Wann eine widersprechende Meldung die Antwort ändert

[Bedienung](README.md) · [Adresswahl](RESULTS.md) ·
[Wiederholung](REPRODUCE.md)

Eine ausdrückliche Korrektur ersetzt den Eintrag sofort. Die
folgenden Versuche betreffen **unsichere Beobachtungen**. Je
Adresse gibt es genau zwei mögliche Antworten und eine am Anfang
richtig mitgeteilte Zuordnung. Ab dem nächsten Schritt kann
sich der wahre Zustand ändern und die eingehende Meldung kann
unabhängig davon falsch sein. Die Schaltung kennt nur die Meldungen.
Wir messen jeweils, ob die nach der Meldung bevorzugte Antwort mit
dem verdeckten Zustand übereinstimmt. Die Zielzustände werden vom
Versuchsprogramm erzeugt. Diese Zahlen sind keine Trefferquoten
auf frei gestellten Sachfragen.

## 1. Die Zählregel scheitert am Hauptvergleich

Im [ersten Versuch](PLAN.md) sollte eine bestätigte Erinnerung
mehr widersprechende Meldungen überstehen. Bei langsamen und
gestörten Folgen half das. Bei schnellen Änderungen schadete
es. Die Entwicklung wählte für die feste und die mitwachsende
Schutzdauer jeweils eins. Damit unterschieden sich beide Verfahren
im Test mit 423 168 Schritten nicht mehr vom sofortigen Übernehmen.
Alle drei erreichten 83,39 Prozent.

## 2. Zuverlässigkeit und tatsächliche Wechsel getrennt bewerten

Im [Nachversuch](FOLLOWUP.md) arbeiteten zwanzig Hypothesen mit
verschiedenen Fehler- und Wechselraten. Die beiden Zustände jeder
Hypothese tauschen vor der Beobachtung einen Teil ihrer Masse.
Dann gewichtet die Wahrscheinlichkeit der eingehenden Meldung
die beiden Zustände. Die gemeinsame Normierung gibt besseren
Erklärungen im Verlauf mehr Gewicht. Bei getrennter Normierung
bleibt jede Hypothese gleich wichtig. Die Bezugspunkte sind die
[Unterscheidung zwischen Störung und Veränderlichkeit](https://pubmed.ncbi.nlm.nih.gov/34782597/)
und die [Bewertung von Evidenz bei Änderungen](https://pmc.ncbi.nlm.nih.gov/articles/PMC4584511/).

Für die sechs Kombinationen fester Raten ergaben sich erneut
423 168 Schritte, davon 52 280 mit einem echten Wechsel der
Antwort. Die beiden weiteren Bedingungen tauschen zur Halbzeit
Fehler- und Wechselraten zwischen zwei Umgebungen. Alle Angaben
sind Prozent richtig nach der Beobachtung.

| Verfahren | Feste Raten | Bei echtem Wechsel | Bei gleichem Ziel | Raten wechseln zur Halbzeit |
|---|---:|---:|---:|---:|
| Letzte Meldung | 83,04 | 83,00 | 83,04 | 86,58 |
| Zweimal in Folge | 81,86 | 30,23 | 89,14 | 81,99 |
| Schutz bis zwei Bestätigungen | 83,68 | 39,93 | 89,85 | 85,12 |
| Einzelne Hypothese | 83,07 | 82,35 | 83,17 | 86,57 |
| Getrennt normiert | 83,14 | 81,30 | 83,39 | 86,57 |
| Gemeinsam normiert | **87,02** | 70,82 | 89,30 | 86,29 |

Bei festen Raten verbessert die gemeinsame Bewertung das Ergebnis
gegenüber der letzten Meldung um 3,98 Prozentpunkte. Das gepaarte
95-Prozent-Intervall über 551 Adressen liegt zwischen +3,86 und
+4,11. **Der Schutz kostet Reaktionsgeschwindigkeit.** Bei einem
echten Wechsel sinkt die sofortige Richtigkeit um 12,18 Punkte.
Bei einer neuen Umgebung verliert sich der Vorteil insgesamt.
Genau deshalb gilt eine ausdrückliche Korrektur ohne Wartezeit.

Verknüpft man rechnerisch die ursprüngliche Adressentscheidung
für die 413 Umformulierungen mit den erzeugten Zustandsfolgen,
steigt der gemeinsame Trefferanteil von 66,95 auf 70,18 Prozent.
Dazu muss der ausgewählte Index stimmen und der zeitliche Zustand
an diesem Index richtig sein. Das ist eine Verknüpfung zweier
Messungen bei fester Adresse, keine neue Sprachprüfung.

## 3. Wechselnde Verlässlichkeit

Der [nächste Versuch](SHIFT.md) prüft 1 048 576 weitere Schritte
bei wechselnder und 2 097 152 bei fester Umgebung. Bei der neuen
Regel fließt ein Anteil h der Masse jeder Hypothese vor der
nächsten Meldung gleichmäßig an alle zwanzig Hypothesen **für
dieselbe Antwort**. Die Bank kann so andere Erklärungen wieder
berücksichtigen. Bei der Kontrolle mit Vergessen verteilt sich
dieser Anteil auch auf die jeweils andere Antwort.

| Variante | Wechselnde Umgebung | Feste Umgebung | Erste acht Schritte nach Umgebungswechsel |
|---|---:|---:|---:|
| Ohne Umverteilung | 83,87 | 86,97 | 81,26 |
| h = 1/64 | 84,92 | 86,67 | 81,63 |
| h = 1/64 mit Vergessen | 84,92 | 86,64 | 81,76 |
| h = 1/16 | 85,07 | 85,91 | 82,39 |
| h = 1 | 83,92 | 83,95 | 83,77 |
| Letzte Meldung | 82,76 | 82,72 | 82,69 |

Beim vorgesehenen Vergleich mit h = 1/64 gegenüber h = 0 betrug
die Differenz bei wechselnder Umgebung +1,05 Prozentpunkte
[+0,98, +1,11] und bei fester Umgebung −0,30 [−0,33, −0,27].
Der Vergleich mit der Kontrolle mit Vergessen ergab −0,005
[−0,023, +0,011]. Die Daten belegen keinen eigenen Vorteil
des Erhalts der Antwortmassen in diesem Vergleich.

## 4. Kann der Speicher die Geschwindigkeit mitlernen?

Im [letzten Versuch](ADAPT.md) werden 4 096 neue Folgen zu je
512 Schritten geprüft. Die wahren Fehler- und Wechselraten kommen
aus kontinuierlichen Verteilungen. Drei Banken mit h gleich 0,
1/64 und 1/16 arbeiten parallel. Der feste Mittelwert gewichtet
sie immer gleich. Bei der adaptiven Regel wächst der Einfluss
der Banken, die die eingehenden Meldungen gut vorhersagen.
Die zeitliche Hierarchie ist von der [Forschung zu variablen
Wechselraten](https://pmc.ncbi.nlm.nih.gov/articles/PMC2966286/)
angeregt. Das konkrete Modell ist eine eigene Vereinfachung.

| Regel | Alle Schritte | Direkt bei Wechsel der Antwort | Bei gleichem Ziel |
|---|---:|---:|---:|
| Letzte Meldung | 81,48 | 81,34 | 81,49 |
| h = 0, im Programm `einfach` | 85,57 | 55,38 | 88,15 |
| h = 1/64 | 85,74 | 61,17 | 87,84 |
| h = 1/16 | 85,32 | 61,43 | 87,36 |
| Gelerntes Gewicht, `adaptiv` | 85,92 | 60,65 | 88,08 |
| Fester Mittelwert, `mittel` | **85,98** | 58,46 | 88,33 |

Gegenüber h = 0 gewinnt die adaptive Regel 0,35 Punkte
[+0,31, +0,39]. Der feste Mittelwert liegt um 0,063 Punkte
[+0,037, +0,090] vor der adaptiven Variante. Der Unterschied
ist klein und hängt vom Messziel ab. Bei wirklichen Wechseln
der Antwort ist die adaptive Regel schneller.

Die letzte Spalte der folgenden Tabelle zeigt, wie viel Gewicht
die adaptive Regel am Ende der schnellsten Bank gibt. Die
Fehlerrate der Quelle ist von der hier angegebenen Wahrscheinlichkeit
eines Quellenwechsels zu unterscheiden.

| Wahrscheinlichkeit einer neuen Quelle | h = 0 | h = 1/64 | h = 1/16 |
|---|---:|---:|---:|
| 0 | 85,73 % | 10,39 % | 3,89 % |
| 1/96 | 15,02 % | 65,51 % | 19,47 % |
| 1/24 | 6,12 % | 35,39 % | 58,48 % |
| 1/8 | 12,77 % | 15,16 % | 72,07 % |

Der mittlere negative natürliche Logarithmus der Wahrscheinlichkeit
der eingehenden Meldung pro Schritt betrug 0,56926 für die
adaptive Regel und 0,57764, 0,57106 sowie 0,57345 für die
einzelnen Banken. Der größte zusätzliche Verlust über eine ganze
Folge gegenüber ihrer besten einzelnen Bank war 1,098609 und
damit kleiner als ln(3). Eine gute Vorhersage der **Meldung**
kann sich von einer guten Entscheidung über die **wahre Antwort**
unterscheiden.

## Formale und technische Grenzen

`Research.Model.EditMemory` in NERVA_Math prüft unter anderem die
genaue Schutzdauer der ersten Regel, eine Bedingung für sofortiges
Wechseln, den Erhalt der Antwortmasse bei Umverteilung und die
Wahrscheinlichkeit einer ganzen Meldungsfolge. Der letzte Schritt der
Schaltung rundet zwanzig Massendifferenzen mit einer Auflösung
von 2⁻²⁰. Bei einem Fehler von höchstens 2⁻²¹ pro Beitrag beträgt
die durch die Rundung entgangene Masse höchstens 10/1 048 576.
Die Aussage setzt die ungerundeten Massen voraus.

Die [Rust-Implementierung](../examples/edit_trace.rs) und getrennte
[vektorisierte](shift.py) [Vergleichsrechnungen](adapt.py) ergaben
für jeden Schritt dieselbe Wahl. Die erneute Ausführung mit der
abschließenden Schaltung reproduzierte alle elf Datendateien und
Berichte der letzten beiden Versuche bytegleich. Die Ergebnisse
lassen weder auf ein allgemeines Modell menschlicher Erinnerung
noch auf Schutz vor Vergessen bei beliebig vielen konkurrierenden
Antworten schließen.
