# LR-0090-H · Vorabplan zur motorischen Projektion

Das [Screening der lokalen Hemmung](../competition/README.md)
ließ trotz kurzer Laufzeiten oft mehrere nahezu gleichzeitige
Motorquoren zu. Zu prüfen ist, ob der zeitliche Gleichlauf oder die
Stärke der erregenden Projektion vom Assoziationsgewebe zum Motor
dazu beiträgt. Hypothese ist ein Anstieg isolierter früher Quoren
bei gleichzeitiger Absenkung und zeitlicher Streuung der Anregung.

## Intervention

Ein plastisches Netz je Lauf verarbeitet 96 aufgezeichnete RGB-Bilder.
Es verwendet die kurze Hemmung (20/20 µs), Inhibitorschwelle 0,50
und die unveränderte Quorumregel aus dem Screening. Unmittelbar vor
den Bildern 1, 25, 49, 73 und 96 werden jeweils vier unabhängige
Kopien desselben Zustands angelegt. Lernen ist in allen Kopien aus.
Jede Kopie sieht nur das aktuelle Bild, die unveränderte Hauptlinie
lernt weiter. Keine Kopie beeinflusst die Umwelt oder andere Kopien.

Gekreuzt werden unveränderte und auf ¼ skalierte positive
Projektionsgewichte mit zwei Laufzeitplänen. Der ursprüngliche Plan
ist 440 µs je Kante. Die Alternative verteilt die Laufzeiten der
erregenden Projektionen pro Motorzelle symmetrisch von 80 bis 800 µs.
Die Zuordnung erfolgt nach einer festen zufälligen Permutation je Netz,
unabhängig von Aktivität und Aufnahmen. Mittlere anatomische Laufzeit
pro Ziel bleibt exakt 440 µs, die ladungsgewichtete Zeit darf variieren.
Unverändert bleiben der aktuelle Zustand der Zellen, alle übrigen
Kontakte, Vorzeichen, Zahl und räumliche Dämpfung der Projektionen.
Das Viertel ist eine experimentelle Gegenprobe auf denselben erworbenen
Gewichten. Daraus folgt keine Empfehlung für eine dauerhafte Lernregel.

## Prüfplan

Als technische Pilotstufe dienen die vier plastischen LR-0090-G-Folgen
mit den zugehörigen ursprünglichen Netzstarts. Die freie Lernlinie
muss die Aktionen und Quorumzeiten des vorausgehenden Short-Early-Arms
reproduzieren. In jedem Satz Kopien müssen alle Spikefolgen bis
einschließlich Assoziation identisch sein. Die Eingangspakete der
erregenden Assoziationskontakte werden über die ganze Probe nach
Synapsen-ID auf Anzahl und signierte Amplitude verglichen. Zeitliche
Streuung darf keine Ladung kosten, das Viertel muss je Paket stimmen.
Bereits unterwegs befindliche Impulse auf betroffenen Kanten oder
unvollständig erfasste Projektionen werden als technische Abweichung
gemeldet. Kein stiller Ausschluss. Bei bestandener technischer
Prüfung folgt unabhängig von der Wirkungsrichtung der zweite Teil.

Der zweite Teil kreuzt vier neue Netzstarts 91021–91024 mit den vier
historischen RGB-Folgen der Zufallsarme aus G. Diese Aufnahmen wurden
im motorischen Screening nicht als Lernfolgen der Eingriffe verwendet.
Sie stammen aus denselben zwei Gastkontexten, mit zwei zugrunde
liegenden Zufallsaktionsfolgen. Die in der Hemmungsstudie vorgesehenen
Bestätigungsstarts bleiben unbenutzt.

Primär zählt je Probe ein erstes Quorum, dem innerhalb von einschließlich
390 µs kein zweites folgt. Kein Quorum und simultane Quoren zählen als
Misserfolg. Ausgewertet werden gemeinsam die Bilder 25, 49, 73 und 96.
Bild 1 dient getrennt als Diagnose aus dem Startzustand. Ein relevanter
Hinweis für die Kombination verlangt mindestens +20 Prozentpunkte zum
unveränderten Arm und höchstens +10 Punkte Warten. Zusätzlich muss das
gepaarte 95-%-Bootstrapintervall des Unterschieds oberhalb null liegen.
Resampling erfolgt über neue Netzstarts und ursprüngliche Zufallsseeds,
jeweils mit beiden Kontexten und allen vier späteren Zeitpunkten.
Die zwei einzelnen Eingriffe und die Differenz der Differenzen dienen
der Diagnose. Wegen der wenigen unabhängigen Faktoren gelten alle
Schätzungen nur für diesen Pilotbereich.

Sekundär erfassen wir erste und zweite Quorumzeit, Gleichstand,
Aktionswechsel, in der Nähe des ersten und zweiten Quorums zugestellte
Erregung und Hemmung, Refraktärität bei Zustellung und mögliche
Hemmung von Konkurrenzgruppen. Sichtbare Erfolge, Korrektur von
Handlungsfehlern und Lerngewinn sind auf diesen festen Folgen offen.
