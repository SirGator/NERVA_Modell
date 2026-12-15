# LR-0083 · Zeiten physischer Verknüpfungen

Festlegung nach der technischen Probe 83000 × 8300, vor den Messreihen.
Die Probe ergab denselben vollständigen LR-0080-Ausgabedigest bei
unveränderter Zeit und Gleichheit der beiden festen Engines bei ±300 µs.
Die lokale Leitungskorrektur löste 6568 Änderungen aus. Der Pilot bleibt
außerhalb der Auswertung. Keine Optimierung von Fenstern oder Lernraten.

## Versuchsplan

Alle Größen außer den jeweiligen Eingriffen wie in
[LR-0080](../link_learning/PLAN.md). Dieselben Kontaktlisten kommen
aus dem alten Binärprogramm. Alle 64 alten disjunkten Lernläufe
(Serien one und two) werden mit vollständigem Job- und Ausgabedigest
gegen das Archiv geprüft. Zusätzlich pro frischer Serie alle Kombinationen
von vier Netzstarts 83001–04 und drei Belegungen 8301–03, dann 83011–14
und 8311–13. Vier zusammenhängende Fälle pro Sitzung. Das sind 48 Pfade
pro Serie und Bedingung, keine 48 unabhängigen Stichproben.

Einzelfaktoren relativ zur Basis mit 1500 µs Leitung und Paarabstand
2000 µs. Alle Zeitangaben in µs. Für die statische Streuung je Kontakt
festes ganzzahliges Delay um 1500 mit Halbbreite 100 oder 300 aus einem
getrennten SplitMix64-Strom (Restklassen). Paarabstand 1200, 1700,
2800 oder 4000, jeweils ausschließlich beim Training. Zufälliger
unabhängiger Zeitversatz pro Eingang und Darbietung in [−200,200]
im Training, in der Probe oder in beiden. Verlängerte Reizdauer über
die 16 Eingänge mit vier Pulslagen −450, −150, 150, 450 (zyklisch,
unveränderte Dosis). Separat halbe Trainingsdauer durch nur acht statt
16 Wiederholungen und die übrigen Fenster in Ruhe. Vier zufällige
Hintergrundpulse je nichtleerer Trainingsdarbietung und jeder Probe,
gleichverteilt über alle Zellen und [750,6500]. Leere Proben prüfen den
Hintergrund allein. Der kombinierte Arm mischt ±100 Leitung, ±150
Eingangsstreuung in beiden Phasen und zwei Hintergrundpulse. Alle
Kopplungskontrollen erhalten dieselben zeitlichen Störungen und
Hintergrundpulse nach Belegung, Phase und Pulsplatz. Die Prüfung mit
vier fehlenden von 16 Eingängen erhält dieselben übrigen Impulse wie
die Vollprobe. Test nach separatem Erwerb X→Y, Y→Z, Z→W und nach
acht Ruhefenstern. Kein gemeinsames Vorspielen der ganzen Kette.

Primäre Familien Basis und Kombination, je regulär, eingefroren,
ausbalanciert umgeordnet, nur die mittlere Bindung aufgelöst oder
gezielt vertauscht. Pro Sitzung unveränderte Pfadkontrolle aus LR-0080
mit vorübergehender Stummschaltung aller Ausgänge des passenden Y
oder einer anderen gleich großen Y-Gruppe aus exakt demselben Zustand.
Weitere Einzelvarianten sind diagnostisch und erhalten dieselben Pfadproben.

## Auslese und Entscheidung

Unveränderter Zeitpunkt und breitere Auslese aus [PILOT.md](PILOT.md)
auf identischen Spikes. Die feste Taktung und die vier möglichen
Zielgruppen pro Stufe sind externe Annahmen. Eindeutiges Maximum ab
vier verschiedenen Zellen. Zusätzlich Endkette unter Konkurrenz aller
16 Gruppen. Stille und Unentschieden scheitern.
Primär gilt die strengere LR-0080-Größe strict_prior. Jede Bindung
muss vor dem ersten Block und unmittelbar vor ihrem Erwerb fehlen,
nach Erwerb in allen Folgeproben halten, jede Teilkette und die ganze
Kette nach Ruhe müssen zugleich für volle und reduzierte Eingabe stimmen.
Kein Ausschluss von Hintergrundtreffern, separater Zähler.

Bestehen pro Auslese, jeweils in beiden frischen Serien. Basis mindestens
50 %, Kombination mindestens 25 % strict_prior. Gegen jede der drei
Negativkontrollen mindestens 20 Prozentpunkte Vorteil. Vertauschte
statt ursprünglicher Endkette im Tauscharm sowie Scheineingriff minus
Pfadunterbrechung beim vollen Reiz jeweils mindestens 25 Punkte.
Untere 95-%-Intervallgrenze jeder dieser fünf Differenzen über null.
Die ganze erste Zeitmaske muss bei beiden Unterbrechungen gleich bleiben.
Gekreuzter gepaarter Bootstrap von LR-0080, 4000 Ziehungen, Seed 8059.
Kleine Stufenzahlen, ausschließlich beschreibende Intervalle.

## Explorative Zeitregel

Erste drei Netzstarts und zwei Belegungen jeder frischen Serie bei
±300 Leitung. AESM ohne Wachstum oder Budget mit Paar-STDP allein
(Deckung mit direkter Simulation prüfen), mit zusätzlicher lokaler
Delay-Regel, mit Zeitregel allein und beide mit umgeordneter Paarung.
Erste synaptische Ankunft und nächster lokaler Post-Spike innerhalb von
800 µs, Schritt 25 Richtung Koinzidenz, eine Bestätigung, [1200,1800],
nur erregende Quelle. Vorteil nur bei mindestens zehn Punkten mehr
strict_prior in der breiten Messung als alle drei Vergleichsarme, je
untere Intervallgrenze über null in beiden Serien. Regel und primäre
Prüfung bleiben voneinander getrennt.
