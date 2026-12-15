# LR-0080 · Vorabfestlegung des visuellen Teilversuchs

Der Vergleich aus LR-0079 enthielt zwischen dem Basismotiv und der
höchsten Last zugleich einen Positionswechsel. Hier ist die Hauptfrage,
ob lokale Kurzzeitdepression während variierter Erfahrung die spätere
Trennung **am selben Ort** unter einem zusätzlichen, vorher ungesehenen
Nachbarzeichen unterstützt. Eine gelungene Reaktion auf die aus dem
Training vertraute Variante mit q wäre allein kein Transfernachweis.

## Eingänge und Modell

Zwei getrennte Serien von Netzstarts 80001–80006 und 80011–80016,
jeweils vollständig gekreuzt mit den sechs archivierten Debian-Paaren
81–86. Die Serien teilen dasselbe Bildmaterial. Wie in Fixed Vision
TiledBranches, volle positive Ströme bei dreifacher Dosis, 1280 × 800,
Projektionsseed Netzstart + 710000. Die unabhängigen Eingangsprüfungen
müssen das unveränderte Zielzeichen in der verschobenen Einzelansicht,
bei zusätzlichem q und bei qs nachweisen. Nur signierte RGB-Differenzen
gelangen in die Projektion. Prüfungen außerdem an der gestreiften
Teilverdeckung, der früheren Basisposition und der Schriftvariante.
Auf eine gemeinsame Lesart des Fonts und des Positionswechsels achten.

Die Kette aus Fixed Vision mit 256 Neuronen, je acht Eingängen,
identischen Orten, freien Querverbindungen, Zeitkonstanten, Gewichten,
Dämpfung und lokaler Paar-STDP wird übernommen. Feste Rezeptoren.
Drei Anlagen je Netzstart:

* `plain` reproduziert die unbeeinflusste Freisetzung.
* `depress` nutzt ausschließlich an erregenden Kontakten die
  vorhandene lokale Kurzzeitdepression mit Nutzung 1, Erholung
  20000 µs und ohne Fazilitation. Die erste Freisetzung ist voll.
* `inhibit` erhöht anfängliche Gewichte an hemmenden Kontakten von
  0,48 auf 0,64 ohne Kurzzeitdepression. Dies ist ein getrenntes
  Kontrollmodell für einen stärkeren hemmenden Einfluss.

## Faktor Erfahrung

Jede Darstellung ein Puls bei 1 ms in 32 ms. 24 Lernfenster in
sechs Vierergruppen. Pro Gruppe beide Identitäten je einmal allein
und einmal mit q, in der Reihenfolge X, Y, Xq, Yq. Erster Buchstabe
nach Parität aus Familie und Netzstart. Vier Varianten bei gleicher
Dauer und gleicher Ereigniszahl am Bildschirm.

1. `varied` mit beiden Zeichen und beiden Darstellungen.
2. `frozen` gleiche Folge ohne Gewichtsänderungen. Die schnelle
   Freisetzungsdynamik bleibt, wo konfiguriert, auch hier aktiv.
3. `repeat` nur die erste Identität bei identischen Varianten.
4. `solo` beide Identitäten ohne q bei gleicher Zahl der Darbietungen.

Proben auf getrennten Kopien vor der ersten, nach der 24. Darbietung,
nach zwölf Leerfenstern und nach zwölf weiteren Erfahrungen mit einem
anderen Zeichenpaar plus zwölf Leerfenstern. Störpaar zyklisch der
Nachfolger, 86→81. Störung zeigt beide anderen Zeichen allein und mit q
bei allen vier Varianten. Die schnellsynaptische Spur kann in der
unmittelbaren Probe noch wirken. Für die spätere Beurteilung bleiben
384 ms ohne äußeren Reiz. Kein Zurücksetzen des Gewebes. Zusatzzeichen
qs und die übrigen Probevarianten werden im Lernpfad nie präsentiert.

## Externe Auswertung

Unveränderte exklusive Zell-Zeit-Masken aus Fixed Vision, C, 8 Bins.
Die Basis bilden je Zustand die beiden Einzelmotive am selben Ort wie
ihre Nachbarn. In beiden Richtungen müssen mehr exklusive Merkmale
ihre Selektivität bewahren als wechseln. Stille und Unentschieden
scheitern. Zusatzmessung für q→qs getrennt ausweisen. Trennbarkeit
jeder Variante gegen sich selbst, Hamming-Abstand, Kollisionen, Stille,
Rekrutierung und Sättigung (ab 58/64) von allen Schichten separat.

Primär ist der Anteil der 36 Kombinationen je Serie mit neuem und
nach Störung erhaltenem Transfer Einzelmotiv→qs. Das Paar muss
vorher scheitern, nach Ruhe sowie nach Störung bestehen und mindestens
ein ursprüngliches, jeweils innerhalb und zwischen diesen beiden
Proben identisch selektives Zell-Zeit-Merkmal pro Richtung behalten.
Zusätzlich strengere Diagnose mit anfangs in beiden Ansichten völlig
unbesetzten Merkmalen. Erst unmittelbare, dann spätere Reaktionen und
die Identität der Fälle getrennt ausweisen. Nachweis der Hypothese
nur wenn `depress/varied` bei diesem Endpunkt mindestens +10 Punkte
gegen `plain/varied` gewinnt sowie die unteren 95-%-Grenzen gegen
diesen Arm, `depress/frozen`, `depress/repeat` und `depress/solo` in
**beiden** Serien positiv sind. Der Vergleich zu verstärkter Hemmung,
weitere Ansichten, Aktivitäts- und Zellmaße sind explorativ.
Gepaarter Bootstrap über Netzstarts und Paargruppen, je 4000
gekreuzte Ziehungen, Seed 8007, 2,5- und 97,5-Perzentil.
Wegen geteilter Störmotive und gleicher Bildprovenienz zusätzliche
Sensitivität mit nur Netzstarts als Zufallseinheit. Keine Ausschlüsse
bei Stille. Vollständiges Replay. 2 × 6 × 6 × 3 × 4 = 864 Sitzungen.
