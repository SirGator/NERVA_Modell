# LR-0080 · Verketten separat gelernter Reizpaare

Festlegung nach dem [technischen Piloten](PILOT.md), vor neuen Starts.
Im Piloten vervollständigte das Gewebe vier von vier sauberen Ketten
und drei von vier bei Ausfall eines Viertels der ersten Reizgruppe.
Daher unveränderte Parameter. Pilot und Hauptdaten getrennt lassen.

## Hypothese und Grenzen

Getrennt beobachtete zeitliche Nachbarschaften könnten im selben
Gewebe ein späteres Ereignis nach einem isolierten frühen Hinweis
reaktivieren. Der Versuch setzt die Reize als disjunkte, stark
synchronisierte Gruppen voraus. Wir untersuchen die Assoziation einer
willkürlichen Reihenfolge. Das Auffinden der Gruppen aus Bildern,
abstrakte Regeln, Ziele oder Handlungsplanung sind offene andere Fragen.

## Protokoll

Zwei disjunkte Serien. Acht Graphen 80501–80508 × vier Belegungen
8501–8504 und 80511–80518 × 8511–8514. Je 32 Sitzungen pro Arm,
vier Zuordnungen je Sitzung. Keine Auslassungen aufgrund der Leistung.
Unveränderter Graph und Startgewichte innerhalb jedes Paars.
Eine Belegung umfasst die Gruppen, drei zufällige Permutationen und
die zeitliche Reihenfolge. Gleiche Belegung über Netzstarts.

256 Zellen bei festen zufälligen Orten. Alle Zellen haben dieselbe
Eingangsgradgrenze und dieselbe Erregbarkeit. Ein zufälliger gerichteter
Graph mit 64 verschiedenen Eingängen pro Zelle entsteht ohne Kenntnis der
Gruppen. Pro Zelle 20 % Hemmungswahrscheinlichkeit. Anfangsgewicht 0,065,
Laufzeit 1,5 ms. Schwelle 1, Ruhe und Reset 0, Membranzeit 4 ms,
Refraktärzeit 6 ms. Native Paarregel an lernfähigen Kontakten,
+0,037 und −0,041, Zeitkonstanten je 3 ms, Paarfenster 2,2 ms,
Obergrenze 0,82. Kein Energiedeckel, kein Wachstum, keine Belohnung.
Es gibt keine festen Regionen oder erzwungenen Pfade.

Eine unabhängige Permutation teilt die 256 Eingangsorte in 16 Gruppen
zu 16. X, Y, Z, W bezeichnen in der externen Versuchsplanung je vier
dieser Gruppen. Jede Stufe zeigt nur Zweierfolgen. 16 Durchgänge mit je
vier zufällig geordneten Paaren, je ein Paar je 32-ms-Fenster.
Alle Zellen der ersten Gruppe erhalten bei 1 ms einen Impuls 1,6,
alle der zweiten bei 3 ms ebenfalls 1,6. Zunächst nur X→Y, danach
nur Y→Z, schließlich nur Z→W. Jeweils zwei leere Fenster am Ende
jedes Blocks und weitere acht nach dem letzten Block. Zwischen den
Blöcken weder Neustart noch Entfernung alter Kontakte oder Spuren.
Die Außenwelt zeigt **keine einzige vollständige Dreier- oder Viererfolge
im selben Lernfenster**. Im Gewebe selbst können weitere Spikes entstehen.

Vor Beginn, nach jedem Block und nach Ruhe Einzeleingaben X, Y und Z
auf getrennten Kopien ohne Gewichtsänderungen. Sauber und mit Ausfall
der jeweils ersten vier Stellen der zufällig sortierten Gruppen.
Zusätzlich leere Kopie ohne Eingang. Ein einziger externer Impulszeitpunkt
in der Probe. Alle erwarteten Folgen werden erst nach dem Rust-Lauf
berechnet. Das Netz kennt weder die Permutationen noch Auswertungswerte.

## Acht Arme

* `learn` reguläre Paarung, `frozen` identische Stimulation ohne STDP.
* `scramble` jedes einzelne Muster gleich häufig, aber jeder Eingang
  sieht zyklisch alle vier Nachfolger gleich oft, in allen drei Blöcken.
  `break0`, `break1` und `break2` zerstören jeweils nur die entsprechende
  Paarung im ersten, zweiten bzw. dritten Block.
* `swap1` und `swap2` zeigen im zweiten bzw. dritten Block eine andere
  konsistente Zuordnung (zyklisch um einen Zielindex versetzt). Training
  mit gleichem Stimulusinventar. Gegen alte und neue Folge bewerten.

## Entscheidung

Bei isoliertem X prüfen wir nach exakt 1,5, 3 und 4,5 ms die vier
Kandidatengruppen der jeweiligen Stufe. Die richtige Gruppe muss mit
mindestens vier verschiedenen aktiven Zellen alle anderen strikt
übertreffen. Zusätzlich messen wir, ob sie auch **unter allen 16
Gruppen** gewinnt. Stille und Gleichstände sind Fehlschläge.
Eine Kette verlangt alle Zwischenantworten in der richtigen Reihenfolge.
Die strenge Variante verlangt zu Beginn fehlende Antworten aller
einzeln geprüften direkten Übergänge, nach ihrem Erwerb intakte
Direktantworten an allen weiteren Prüfpunkten, jeweils vollständige
Ketten ab X nach den entsprechenden Blöcken und nach Ruhe. Das gilt
für saubere sowie unvollständige Hinweise. Ein Fehler schließt nur
diese Zuordnung aus dem Erfolgszähler aus, ihr Platz im Nenner bleibt.

Primär die strenge Variante auf allen vier Zuordnungen. In **jeder**
Serie mindestens 50 % Erfolg und mindestens +25 Prozentpunkte gegenüber
`frozen`, `scramble` und jeder Einzelunterbrechung, jeweils mit positiver
unterer 95-%-Grenze der Differenz. Zweite Prüfung für vertauschte
Erfahrungen nach Ruhe. In beiden Tauscharmen muss die neue vollständige
Folge nach sauberem X die alte um ≥25 Punkte mit positiver Untergrenze
übertreffen. Gepaarte 4000 gekreuzte Bootstrapziehungen (Seed 8059)
auf Graphen und Belegungen, Perzentile 2,5 und 97,5. Die vier
Zuordnungen einer Sitzung zusammenhalten.

Auf Endkopien des Standardarms zusätzlich alle ausgehenden Kontakte
der zugehörigen Y-Gruppe unterbrechen, verglichen mit derselben
Anzahl benachbarter Gruppenmitglieder im Indexraum (gesamte andere
Y-Gruppe). Beide Eingriffe betreffen 16 Zellen. Kontaktzahl, Stärke,
Polarität und Quellaktivität getrennt ausweisen. Als Pfadnachweis
mindestens 25 Punkte Verlust kompletter sauberer Ketten gegenüber
Kontrollsperre, positive Intervalluntergrenze in beiden Serien und
erste Y-Antwort unverändert. Nur die Wirkung dieser Eingriffe ist
identifizierbar. Einzigartigkeit des Pfades bleibt offen.
