# LR-0080 · Hemmung während Erwerb und Abruf

Explorativer Folgetest von LR-0079. Vor dem ersten Datenlauf festgelegt.
Kann verstärkte Hemmung auf den Abrufkopien gemeinsame Antworten
entfernen, während das fortgesetzte Lernen unbeeinflusst bleibt? Und
wann scheitert Erhalt während der zweiten Erfahrung erstmals?

## Eingriff

* Zwei disjunkte Serien, je acht Netzstarts (80121–80128 bzw.
  80221–80228) und vier Quellen (80321–80324 bzw. 80421–80424),
  vollständig gekreuzt. Den Aufbau mit N = 256, 64 Eingängen und
  acht Kontakten je Ziel übernehmen wir aus [PS](../separation/PLAN.md).
  Die native Paarregel läuft wie in free/lateral_free ohne Energiedeckel.
  Keine Geburt, kein Umbau, keine Bewegung, keine weiteren Regeln.
* A und B verwenden die beiden Reihenfolgen derselben 32 + 32 Pulse,
  A ist XY bei geradem Netzseed. 16 A, zwei Leerfenster, 16 B,
  acht Leerfenster, acht simultane Störungen. Je 32 ms, 1,6 an 1
  und 3 ms, in den Störungen beides bei 1 ms. Gemeinsamer Hintergrund
  0,2 bei 4,2 ms nur in Trainingsfenstern mit Reiz.
* 2 × 2 mit Gewichten 0,48 oder 0,84 auf vorhandenen lokalen hemmenden
  Kontakten zwischen Nicht-Eingabezellen bis Abstand 0,9. Erste Ziffer
  0/1 gibt die Stärke im gesamten fortgesetzten Lauf an, zweite Ziffer
  in **allen** isolierten Abrufproben. Jede Probe startet mit demselben
  jeweiligen elektrischen und synaptischen Zustand einschließlich Queue.
  Ausschließlich die gewählten Kanten werden auf der Kopie eingestellt.
  Frühere Impulse bleiben wirksam. In der Probe kein Lernen oder Hintergrund.
  Der Organismus erhält keine Auswertung. Der Unterschied der Vorgeschichten
  umfasst alle Zustandsfolgen des Eingriffs während der 50 Fenster.
* Das ganze Raster zusätzlich mit A/A, mit durchgängig eingefrorenen
  Gewichten und mit genauso vielen zufällig ausgewählten hemmenden
  Kontakten im A/B-Lauf. Die Zufallsauswahl darf die lokale Auswahl
  überschneiden. Der 00-Verlauf im Zufallsarm wiederholt die Referenz
  und dient als technischer Identitätstest.
* Richtungsproben vor A, nach A, vor B, nach jedem Fenster des zweiten
  Blocks, nach anschließender Ruhe und nach Störung. Danach die
  Auslassung jedes vierten Eingangs. Messzellen sind die 192 übrigen
  Zellen. Kennungen und wirksamer Trennwert S wie in LR-0079.

## Vorabkriterien

Primär 01 gegen 00. S ist der Anteil exklusiver Antworten an der
Vereinigung, mit null bei ein- oder beidseitiger Stille. Nach Störung
mindestens +0,03 mit positiver unterer Intervallgrenze und positiver
Untergrenze des Unterschieds der Veränderungen ab der Vorprobe.
Zusätzlich relative A-Retention (robust / neu) höchstens fünf
Prozentpunkte schlechter nach unterer Grenze, mindestens gleich viele
gemeinsame robuste Sitzungen wie 00 und bei robustem gemeinsamen
Erfolg positive Untergrenze der Differenz zu A/A, eingefroren und
zufällig jeweils bei 01. Jedes Kriterium muss in beiden Serien gelten.
Gepaarter gekreuzter Bootstrap über Netzstarts und Quellen mit 4000
gemeinsamen Ziehungen, Seed 80129, 95-%-Perzentilintervalle. Quotienten
nach Summation bilden, undefinierte Nenner ausweisen. Keine einzelne
Zelle, Probe oder Kopie ist eine unabhängige Stichprobe.

Neu A verlangt anfangs beidseitige Stille und A-Exklusivität nach A
und vor B. Neu B verlangt in allen drei Vorproben Stille und
B-Exklusivität nach dem zweiten Block. Robuster gemeinsamer Erfolg
verlangt je mindestens eine solche Kennung, die nach Fenster 16, nach
Ruhe, nach Störung und bei Auslassung ihre Exklusivität beibehält.
Zwischenverluste sind im Hauptkriterium erlaubt. Die frühen und späten
Vergleiche von 10/00 und 11/10, die Wechselwirkung und die folgenden
Diagnosen sind ergänzend.

* Erster A-Verlust pro neuer A-Kennung nach Fenster 1–16 von Block zwei
  als gemeinsame, stille oder ausschließlich umgekehrte Antwort. Spätere
  Rückkehr sowie durchgehender Erhalt getrennt. Auch je Vorgeschichte
  für dieselben Kennungen aus der Schnittmenge der beiden Abrufe zählen.
* Erste Fensterzahl mit mindestens einer bis zum Ende einschließlich
  der weiteren Proben durchgängig exklusiven neuen B-Kennung bei
  mindestens einer während des gesamten zweiten Blocks und danach
  erhaltenen A-Kennung. Ausweisen, wie viele Sitzungen von 32 diese
  Bedingung ab spätestens Fenster 4, 8, 12 und 16 erreichen. Die
  übrigen gelten als nicht erreicht. Keine Mittelzeit nur erfolgreicher
  Verläufe als Beschleunigung deuten.
* Beim akuten Wechsel je Richtung hinzugekommene und verlorene Zellen
  zählen. Bei beidseitig aktiven Teilmengen die Bilanz ΔI·U − I·ΔU
  gegen das Vorzeichen der Trennänderung prüfen. I ist die Schnittmenge,
  U die Vereinigung vor dem Wechsel, Δ die jeweilige Abnahme.
