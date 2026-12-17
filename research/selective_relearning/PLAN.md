# LR-0090-G · Lokale LTD beim konfliktbehafteten Umlernen

In LR-0090-F erlernten 7/19 zuvor beidseitig erfolgreiche
Paare die vertauschten Zuordnungen. Insgesamt waren 11/24
erfolgreich. Beide Ausgangsgruppen wurden zugleich breit
aktiviert. Das strengere Konjunktionskriterium lag bei 0/24.

## Vergleich

Sechs neue Netzstarts 900041 bis 900046 und vier neue
Reizbelegungen 91301 bis 91304 ergeben 24 Paare. Wir
verwenden dieselbe D/F-Geometrie, 256 Zellen und 16.384
aktiv geschaltete gerichtete Kontakte. Die nichtnulligen
Endgewichte werden zusätzlich gezählt. Die alte Zuordnung,
Ruhe und disjunkten Anker werden im unveränderten
D/F-Verlauf erworben. Alle Gewichte und neuronalen
Zustände wirken weiter. Diagnosen erfolgen als
lernfreie Forks.

Nach der gemeinsamen Erwerbsphase bei 2,56 s simulierter
Zeit vergleichen wir fünf Arme.

- **Basiswechsel** behält die ursprüngliche Pair-STDP.
- **Gewichteter Wechsel** verstärkt antikausale LTD
  an lokal zuvor stärker gewordenen Synapsen.
- **Gleichmäßiger Wechsel** verdoppelt jede bereits
  von Pair-STDP tatsächlich veröffentlichte Depression
  bei einer ankommenden Präsynapse.
- **Gewichtete Fortsetzung** verwendet dieselbe lokale
  Gewichtung bei Fortführung der alten Paarung.
- **Eingefroren nach Erwerb** erhält dieselbe Wechselfolge
  und behält seinen Gewichtszustand am Ende des Erwerbs.

Die Lernregel sieht die aktuelle Synapse und den Zustand
der postsynaptischen Zelle. Sie erhält weder Kontext-,
Pfad- oder Zielkennungen noch externe Fehlerwerte. Nur
eine lokale Gewichtsabnahme bei einer Ankunft kann
zusätzlich verstärkt werden. Für w vor dem Ereignis und
w₀ = 0,065 ist der Multiplikator in der gewichteten
Variante 1 + 2·clip((w−w₀)/(0,82−w₀), 0, 1).
Unterschreiten von null wird gekappt. Positives Lernen
bleibt unverändert. Der Versuch setzt die Regel einmalig
zur gleichen Uhrzeit ein. Die zeitliche Intervention gibt
den Neuronen keine einzelnen Zielzustände vor. Eine
vollständig autonom ausgelöste Änderung der Lernrate
wird hier nicht geprüft.

Die Cortex-unabhängigen Reize bleiben dieselben wie im
F-Umlernversuch. Es werden je Kontext 12, 24, 48, 96 und
192 Wechselerfahrungen beobachtet. Nach 192 folgt
1,024 s Ruhe. Die Pulszahl, die Framezeiten und die Zahl
externer Reize sind über alle Arme gepaart. Die
ursprüngliche native Binärdatei wird ohne neue Regel als
Referenz für jeden Basisauftrag erneut ausgeführt.

## Endpunkte

Beidseitig richtige neue Antworten werden wie in D/F
im selben 2,75-ms-Fenster gemessen. Individuelles
Umlernen erfordert für dasselbe Paar eine beidseitig
korrekte ursprüngliche Antwort vor der Intervention.
Strikte Konjunktion erfordert zusätzlich Enthaltung
bei isoliertem Kontext, alleiniger Cue und leerer Probe.
Berichtet werden neue Antwort, individuelles Umlernen,
Konjunktion und ihre gemeinsame Erfüllung jeweils
getrennt.

Die Hauptprüfung verlangt nach 192 Erfahrungen wenigstens
6/24 Paare mit **individuellem Umlernen und strikter
Konjunktion**. Der gewichtete Wechsel soll gegenüber
Basiswechsel mindestens 15 Prozentpunkte gewinnen, mit
positiver unterer Grenze des gekreuzt gepaarten
95-%-Intervalls. Mindestens 12 Paare müssen vorab beide
disjunkten Anker nachweisen und davon mindestens
75 Prozent beide erhalten. Mittelwerte individueller
Aktivität, beide aktivierten Ausgangsgruppen,
Einzelentscheidungen und alternative Arme werden auch
bei verfehlten Kriterien ausgewiesen. Als sekundäre
Diagnostik erfassen wir nach dem Lauf die durchschnittliche
Gewichtsänderung auf Kontakten aus Kontextgruppen zu
ihren alten und neuen Ausgangsgruppen. Diese Zuordnung
ist eine externe Messung und beeinflusst den Versuch nicht.
