# LR-0090-H · Vorabplan für lokale Anpassung der Abrufschwelle

Die [unabhängige Reserveprüfung](../reserve/CONFIRM.md)
zeigte bei 0,84 mehr richtige kontextabhängige Abrufe.
Hier prüfen wir, ob sich eine passende Änderung aus
lokalen nativen Eingangsspuren und Feuerraten ergibt.

Vier neue Netzstarts 91401–91404 werden mit drei neuen
Reizbelegungen 91461–91463 gekreuzt. Der Rust-Aufbau und
der tatsächliche Handlungs-Wirkungs-Erwerb stammen aus
dem unveränderten LR-0090-H-Host. Lernende und während
des Erwerbs eingefrorene Netze erleben dieselben
physischen Aktuator- und Rückmeldepulse. In jedem Netz
bleiben Anordnung, 208 Zellen und 5.648 aktive Kontakte
gleich. Nach dem herkömmlichen Erwerb behalten alle
Kopien ihre synaptischen Gewichte bei.

In der anschließenden Anpassungsphase werden die vier
Kontext-Handlungs-Paare weiterhin 16-mal physisch
ausgeführt. Die sensorische Rückmeldung wird dabei
vollständig ausgelassen. Dieselbe Reizfolge und
derselbe Zeitablauf gelten für alle Vergleichsarme.
Nach jedem nativen 80-ms-Intervall wird der elektrische
Zustand jeder Effektzelle bis zur Wartungszeit
fortgeschrieben. Eingangs- und Feuerrate sind die
bereits vorhandenen exponentiellen Spuren der
jeweiligen Zelle. Der Regler erhält weder
Kontextkennung noch Lehrantwort, Probeauswertung,
Outputklasse oder Zustand anderer Zellen.

Bei einer lokalen absoluten Eingangsrate von
mindestens 2 Potentialeinheiten pro Sekunde
wird die Schwelle nach
`θ' = clip[0,84;1,04](θ + clip[-0,025;+0,025](η·(Rate-4 Hz)))`
aktualisiert. Unter der Eingangsschranke bleibt sie
gleich. Positive Schritte begrenzen Aktivität.
Die Schwelle startet bei 1,00. Primär ist η = 0,004
pro Hz. Ein zweiter Arm prüft η = 0,008.

| Arm | Anfangsschwelle | Wartungsregel |
| --- | ---: | --- |
| Fest | 1,00 | keine |
| Feste Reserve | 0,84 | keine |
| Lokaler Regler | 1,00 | η = 0,004 pro Hz |
| Schneller Regler | 1,00 | η = 0,008 pro Hz |
| Identisch, Regler aus | 1,00 | gleiche Beobachtung und Ablauf, ohne Mutationen |

Der unveränderte und der abgeschaltete Arm müssen
übereinstimmen. Jedes Ergebnis wird nach der
Anpassung und nach weiteren 2 s ohne äußeren Reiz
geprüft. In der Pause darf der Regler weiterhin
jede 80-ms-Wartung durchführen. Probe-Forks verändern
weder Gewichte noch Schwellen. Dieselben isolierten
Kontexte, isolierten Motoraktionen, verspäteten
Kopien und Leerreize wie in LR-0090-H prüfen die
Unterdrückung unerwünschter Antworten.

Ein positiver Pilot verlangt für η = 0,004 nach der
Anpassung mindestens 6 von 12 vollständige
Kontextabrufe und mindestens drei zusätzliche
gepaarte Treffer gegenüber der festen Schwelle
1,00. Höchstens eine vollständige Sitzung ist
im eingefroren erworbenen Netz zulässig. Keine
neue falsche Einzelantwort und kein isolierter
Ausgabespike dürfen durch die Anpassung hinzukommen.
Der Haltevergleich erfasst Gewinne und Verluste nach
der Pause separat. Das Absenken einer Schwelle
allein zählt nicht als Erfolg. Dieser Pilot testet
lokale Regulation **nach** dem Erwerb einfacher
Assoziationen in einer Miniwelt.
