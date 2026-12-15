# LR-0078 · Wann verdrängt die zweite Erfahrung die erste?

15. Dezember 2026 · [Versuchsplan](PLAN.md) · [Nachtrag](ENTRY.md) ·
[Daten und Reproduktion](README.md) · [Ausgangspunkt LR-0077](../aesm/REPORT.md)

**Die Zahl der Eingänge am Ziel konstant zu halten, hat nicht genügt.**
Eine häufig aktive Quelle kann einen zuvor stillen Eingang ersetzen und
damit die tatsächlich eintreffende Erregung erhöhen. Die Daten sprechen
dafür, die anfängliche Stärke neuer Kontakte zu begrenzen. Ob dafür eine
Zählung aktiver Eingänge besser geeignet ist als ein fester Teiler, bleibt
für das gemeinsame Behalten offen.

## Vergleich mit identischer erster Erfahrung

A und B bezeichnen entgegengesetzte Reihenfolgen desselben Reizpaars
mit 2 ms Versatz. Bis auf den eingefrorenen Arm haben die verglichenen
Sitzungen einer Kombination denselben A-Vorlauf einschließlich der
erworbenen selektiven Zellen. Erst im zweiten Block öffnen sich je nach
Arm die Schranken für Bildung und Abbau. Die acht anfangs an jeder Zelle
endenden Kontakte, die Ortsverteilung, Preise und Lernregel sind gepaart.
Die 64 Eingangszellen bleiben aus der Auswertung ausgeschlossen.

Jede neue A-Kennung war anfangs bei beiden Reihenfolgen still und
antwortete nach A sowie nach zwei leeren Fenstern nur auf A. Neue
B-Kennungen mussten bis dahin bei allen drei Prüfungen still bleiben
und nach dem zweiten Block nur auf B antworten. Für den robusten
gemeinsamen Endpunkt muss je Richtung mindestens eine solche Kennung
bei B16, nach acht Ruhefenstern, nach acht gleichzeitigen Reizgaben
und bei Auslassung jedes vierten Eingangs selektiv bleiben. Identitäten
werden über alle vier Prüfungen geschnitten. Zwischenzeitliche Verluste
während des zweiten Blocks werden getrennt gezählt.

Die Tabelle zeigt **Sitzungen mit beiden robusten Antworten**. Die beiden
synthetischen Serien kreuzen jeweils acht Graphen mit vier Belegungen.
Für Debian sind es sechs Graphen und sechs Zeichenpaare. Jede Zelle der
Tabelle enthält alle Kombinationen ihres Arms.

| Änderung während des zweiten Blocks | Serie 1 von 32 | Serie 2 von 32 | Debian von 36 |
|---|---:|---:|---:|
| Feste Kontakte mit STDP | 10 | 14 | 2 |
| Nur Bildung | 5 | 6 | 0 |
| Nur Abbau | 9 | 11 | 2 |
| Freie Bildung und freier Abbau | 4 | 1 | 0 |
| Lokaler Tausch mit Zeitwahl | 3 | 5 | 0 |
| Tausch mit Zufallsauswahl im gleichen radialen Drittel | 7 | 8 | 0 |
| Zeitwahl, A wiederholt | 3 | 3 | 0 |
| Feste Kontakte, A wiederholt | 3 | 3 | 0 |
| Eingefroren | 0 | 0 | 0 |

[Alle Zähler](results/summary.csv) · [Gepaarte Differenzen](results/effects.csv) ·
[Entscheidung](results/gates.json) · [Verlauf](results/curves.csv)

Der Tausch gegenüber freiem Umbau änderte den Anteil um **−3,13**
[−28,13 bis +18,75] und **+12,50** [−6,25 bis +34,38] Prozentpunkte.
Gefordert waren mindestens +10 mit positiver Untergrenze in beiden Serien.
Auch der Vergleich zur zufälligen Quellwahl ergab keinen Vorteil.
Dass einzelne Kontrollnetze nach wiederholtem A das B-Kriterium erfüllen,
begrenzt die Aussage über erfahrungsspezifischen Erwerb. Bei festen
Kontakten betrug die Differenz A/B gegen A/A +21,88 [−3,13 bis +43,75]
und +34,38 [+12,50 bis +62,50] Punkte.

Alle Intervalle sind 95-%-Perzentilintervalle mit 4.000 gepaarten
Ziehungen der Graphen und Belegungen auf getrennten Achsen. Kleine
Achsen und viele explorative Vergleiche begrenzen die Aussagekraft.
Zellen, Einzelproben und Fenster sind keine unabhängigen Wiederholungen.
Weder ein Null einschließendes Intervall noch ein verfehltes Kriterium
belegt Gleichwertigkeit.

## Zwei unterschiedliche Arten des Verlusts

Die 360 bzw. 381 neuen A-Kennungen wurden nach jedem B-Fenster geprüft.
Bei isolierter Bildung antworteten 264 bzw. 290 beim ersten Verlust
auf beide Richtungen, gegenüber 127 bzw. 154 bei fester Verdrahtung.
Das sind **+38,06** [+24,08 bis +51,76] und **+35,70** [+24,37 bis
+48,50] Prozentpunkte. Isolierter Abbau erhöhte dagegen die erste
Stille von 26 auf 84 bzw. von 33 auf 91 Fälle. Die Differenzen lagen
bei +16,11 [+7,39 bis +26,37] und +15,22 [+8,33 bis +22,95] Punkten.
Manche Kennungen erholten sich bis B16, beim Tausch 24 bzw. 17.

Bei isolierter Bildung waren 5.538/6.550 und 5.775/6.870 neue Kontakte
mit alten derselben Quelle paarbar. Auf separaten Kopien bei B16 stellte
eine Sperre dieser neuen Kontakte bei 164 bzw. 154 zuvor beidseitigen
A-Kennungen die A-Selektivität wieder her. Die Sperre der gepaarten
alten Kontakte bewirkte dies bei je 48. Bezogen auf alle neuen A-Kennungen
sind das +32,22 [+20,00 bis +44,20] und +27,82 [+14,99 bis +37,89]
Punkte. Die alten Kontakte hatten im Mittel rund 18 % höhere gedämpfte
Stärke und 2,20 bzw. 2,15 ms Verzögerung gegenüber 1,50 ms. Zielzellen
können verschieden sein. Bereits unterwegs befindliche Impulse laufen
weiter. Der Eingriff zeigt eine akute Wirkung der unterbrochenen Wege.
Er isoliert weder das Alter der Kontakte noch den Einfluss ihrer früheren
Lerngeschichte.

## Nachtrag mit neuen Netzstarts

Nach dieser Diagnose wurden zwei zusätzliche Serien mit jeweils
neun Armen vorab [festgelegt](ENTRY.md). Der Teiler gilt einmalig bei
Bildung. Beim Tausch ist zuvor die gedämpfte Stärke des ersetzten
Kontakts eine Obergrenze. Der lokale Teiler ist 1+k mit k verschiedenen
positiv zustellenden Kontakten am Ziel im letzten Fenster.

Die Zahlenpaare gehören zu den Serien drei und vier. Die Nenner der
ersten Mitaktivierung sind 320 und 359 A-Kennungen, die des gemeinsamen
Erfolgs jeweils 32 Sitzungen. Aktivität ist die Summe aktiver interner
Zellen über beide Richtungen bei B16, maximal 12.288 je Serie.

| Regel | Zugänge | Mittleres Startgewicht | Aktivität | Erst beide | Neue B | Robust A und B |
|---|---:|---:|---:|---:|---:|---:|
| Fest | 0 / 0 | – | 4017 / 4006 | 113 / 126 | 248 / 246 | 12 / 11 |
| Bildung voll | 7425 / 7175 | 0,400 / 0,400 | 6246 / 5859 | 237 / 246 | 98 / 162 | 3 / 6 |
| Bildung ÷4 | 6866 / 6704 | 0,100 / 0,100 | 4148 / 4074 | 131 / 134 | 325 / 325 | 16 / 10 |
| Bildung lokal | 6819 / 6627 | 0,083 / 0,087 | 3923 / 3906 | 97 / 117 | 242 / 276 | 15 / 11 |
| Tausch voll | 7378 / 7394 | 0,388 / 0,387 | 5961 / 5543 | 213 / 215 | 109 / 125 | 6 / 8 |
| Tausch ÷4 | 7050 / 7036 | 0,097 / 0,097 | 4531 / 4378 | 169 / 173 | 401 / 345 | 14 / 11 |
| Tausch lokal | 7018 / 7039 | 0,083 / 0,085 | 4377 / 4299 | 159 / 174 | 351 / 331 | 16 / 11 |
| Tausch lokal, A wiederholt | 7161 / 6988 | 0,088 / 0,087 | 4004 / 4012 | 113 / 143 | 83 / 66 | 8 / 2 |
| Fest, A wiederholt | 0 / 0 | – | 3855 / 3856 | 90 / 104 | 75 / 67 | 4 / 4 |

[Summen](results/entry/summary.csv) · [Effekte](results/entry/effects.csv) ·
[Entscheidung](results/entry/gates.json)

Gegen vollen Tausch sank die erste Mitaktivierung beim lokalen Teiler um
16,88 [8,06 bis 25,76] bzw. 11,42 [3,75 bis 20,96] Punkte. Im geplanten
Vergleich zu ÷4 waren es −3,13 [−9,73 bis +1,21] und +0,28
[−2,65 bis +4,08] Punkte. Die robusten gemeinsamen Antworten änderten
sich um +6,25 [0 bis +25] und 0 [−12,50 bis +12,50] Punkte. **Beide
Kriterien wurden verfehlt.** Bei reiner Bildung senkte die lokale
Regel gegenüber ÷4 die Mitaktivierung in beiden Serien, gleichzeitig
entstanden weniger neue B-Kennungen.

Das mittlere k beim lokalen Tausch lag bei 4,22 bzw. 4,09. Rund 11 bzw.
13 % der neuen Kontakte trafen auf k unter drei. Der lokale Tausch
verbrauchte insgesamt 10.479.348 bzw. 10.455.065 Modellquanten,
der feste Teiler 10.486.243 bzw. 10.458.543. Die Aktivität und erste
Erregung sind trotz ähnlicher Ausgaben verschieden. Bei B16 war keine
synthetische Richtungsprobe vollständig still oder zu mindestens 90 %
rekrutiert. Ein nach Dosis und Aktivität eingestellter Vergleich fehlt.

## Übertragung in Debian

Die [72 neu aufgenommenen Leerbild-Zeichenbild-Paare](../selective_vm/README.md)
stammen aus zwei separaten temporären Kopien der ruhenden Debian-Vorlage.
Die erste Bank stimmt vollständig mit historischen Paaren aus LR-0071
überein. In der zweiten sind alle Vollbildpaare verschieden. Erst beim
stärksten Zoom sind auch alle zwölf Zeichenmuster nach Herausrechnung
der Translation neu gegenüber den untersuchten Archiven. Die Zeichen
selbst waren bekannt. Bei Zoom ändern sich zusätzlich Ort, aktive
Adresszahl und Dosis.

In beiden Banken waren die **positiven Eingangssignale** von Basis und
Verschiebung um (−63, −32) Pixel in allen 324 Sitzungen bereits nach der
festen Projektion gleich. Die 648 Richtungsmasken pro Bank waren jeweils
identisch. Diese Translation prüft daher keine erlernte Ortsinvarianz.

Bei festen Kontakten überstanden die gehaltenen A- und B-Kennungen in
10/36 Sitzungen die erste Verschiebung und in 3/36 den ersten Zoom. In
der zweiten Bank waren es 1/36 bei der Basis und ihrer Verschiebung.
Beim stärksten Zoom gelang dies in keinem Arm. Die strengere
[Identitätsprüfung](results/transfer.csv) verlangt zusätzlich dieselben
Kennungen bei der separaten Auslassungsprobe. Bei festen Kontakten
bleiben dann 2/36 bei der ersten Verschiebung und 0/36 beim ersten Zoom.
Die Auslassung von 16 der 64 Eingänge entfernte je nach Reizpaar und
Netzstart 13,55–40,53 % der gemeinsamen positiven Basisdosis.

Das Gewebe erlebte projizierte Bildänderungen. Die Reizzeiten und
Reihenfolgen gab der Versuch vor. Die Messung liefert keinen Nachweis
für gelesene Zeichen, Handlungsplanung oder selbstständige VM-Nutzung.

## Neue Zellen und Reichweite der Beweise

Eine [separate Reihe](../child_integration/README.md) prüfte die
Erreichbarkeit des ersten Spikes unter Wachstum. Mit drei schwachen
Startkontakten aktiver Nachbarn feuerten 250/1.035 und 315/965 neue
Zellen, mit einem schwachen Kontakt 0/1.390 und 0/1.410. Unterschiedliche
Preise verändern auch die Auswahl der Geburten. Die Sperre der Ausgänge
der neuen Zellen änderte nur 12 bzw. 2 von jeweils 3.456 binären
Antworten älterer Zellen. Ein reproduzierbarer Funktionsgewinn bleibt offen.

Das [reduzierte Modell](https://github.com/SirGator/NERVA_Math/blob/main/research/validation/Selectivity.md)
erklärt eine Grenze der lokalen Regel. Bei einem isolierten positiven
Zusatzbeitrag w/(1+k), Gegenpotential b und Schwelle θ liegt die Summe
genau dann unter θ, wenn w < (θ−b)(1+k). Zu jedem endlichen k kann die
Reserve zu klein sein. Diese Aussage über einen Schritt setzt keine
gemessenen Schwellenreserven des rekurrenten Netzes voraus.
Der unabhängige Lean-Abgleich der 1.476 Verläufe rekonstruierte jeweils
elf Zellmengen aus 22 Paaren von Richtungsmasken. Die Python-Prüfung
verglich zusätzlich die Geburtsdaten von 17.349 Zellen. Die
Ereignissimulation selbst wurde nicht formal verifiziert.

## Reproduktion und technische Abweichungen

Alle 900 Hauptsitzungen und 576 Zusatzsitzungen lieferten in der
Wiederholung identische Auftrags- und Ausgabehashes sowie identische
deterministische Tabellen. Sie umfassen 73.800 fortgesetzte Fenster und
77.040 Kopien. Die Messprozesse brauchten 174,31 bzw. 126,67 CPU-Sekunden
und insgesamt 180,85 bzw. 131,13 Sekunden summierter Prozesslaufzeit.
Die größten RSS-Werte einzelner Prozesse betrugen 70.332 bzw. 66.436 KiB.
Pro Sitzung liefen 1,6 s simulierter Zeit zuzüglich der Proben.
[Manifeste der Wiederholung](results/replay/) ergänzen die ursprünglichen
Messstände. Die frühere LR-0077-Reihe wurde mit unveränderten Ausgaben
wiederholt, einschließlich Fernwegen und Geburten.

Beim ersten Start von Serie drei lief noch die ältere ausführbare Datei.
Alle [288 Anfragen](results/rejected_before_start.json.gz) scheiterten
vor Simulationsbeginn am unbekannten Feld `entry`.
[Manifest dieses Starts](results/rejected_manifest.json.gz).
Nach Abschluss des Builds liefen dieselben 288 Aufträge vollständig.
Es gab keine Auswahl erfolgreicher Verläufe oder Änderung der Kriterien.

## Nächster Versuch

Bei neuen Graphen auf Kopien die erste Zustellung eines neu gebildeten
Kontakts gezielt auslassen. Vor dem Ereignis Potential, Schwellenabstand,
Dämpfung, laufende Impulse und Gleichzeitigkeit protokollieren. Für den
primären Vergleich den Anteil unmittelbar ausgelöster Entladungen gegen
eine nach Quelle, Zustellzeit und wirksamer Dosis gepaarte ältere
Verbindung prüfen. Unpaarbare Fälle und Gleichzeitigkeit ausweisen.
Anschließend die spätere Selektivität derselben Zelle in beiden
Reihenfolgen messen. Die Ergebnisse der Kopien bleiben außerhalb der
lokalen Lernregel. Dieser Versuch soll direkte Rekrutierung und spätere
rekurrente Ausbreitung voneinander trennen.
