# LR-0090-F · Wo feine Spikezeitunterschiede verloren gehen

LR-0090-E konnte vier reine Subzellmuster anhand von
Empfänger-Spikezeiten unterscheiden. Im Cortex brach
die Zuordnung ein. Hier lauten die getrennten Fragen,
ob die ausgehenden Spikes vom afferenten Eingang, vom
nächsten elektrischen Zustand oder von der Hemmung
begrenzt werden und ob eine isolierte Änderung hilft.

## Gleiche Eingänge und Eingriffsarme

Wir übernehmen das lokal differenzierte LR-0090-E-Gewebe
mit 96 erregenden Cortexzellen, 16 Hemmungszellen,
768 Replay-Eingängen und 9.696 aktiven Synapsen.
Die anfängliche wirksame afferente Summe pro Cortexzelle
beträgt 21. Alle Eingriffe verwenden dieselben vier
Reizvariantenpaare, identische Empfänger-Spikezeiten,
Zellpositionen, Kontaktpaare und erregende Gewichte.

| Arm | Änderung vor der Auslese |
| --- | --- |
| Referenz | Unveränderte Parameter aus LR-0090-E |
| Kurze Integration | Membranzeitkonstante der erregenden Cortexzellen halbiert |
| Lange Integration | Dieselbe Konstante verdoppelt |
| Einheitliche Laufzeit | Afferente Verzögerungen auf den gerundeten Mittelwert je Zielzelle gesetzt |
| Feine Teilpositionen | Afferente Verzögerung je Rezeptorpaar um −80/+80 µs versetzt |
| Weniger Hemmung | Positive Beträge der hemmenden Verbindungen halbiert |
| Mehr Hemmung | Dieselben Beträge verdoppelt |

Die Laufzeitintervention mit Teilpositionen verwendet
ausschließlich die physische Adresse. Sie hält die
mittlere Laufzeit über jedes Rezeptorpaar konstant.
Die Prüfungen beginnen mit demselben kurzzeitigen
Ausgangszustand. In allen Prüfungen sind
die synaptischen Regeln eingefroren. Als sekundärer
Vergleich durchläuft dasselbe Anfangsnetz zunächst
64 Frames der ursprünglichen lokalen Pair-STDP-Regel.
Alle sieben Arme übernehmen anschließend genau denselben
gelernten Gewichtssatz. Dadurch bleibt die Intervention
auch in diesem Vergleich eine Änderung je Faktor.

## Stufen und Erfolgskriterien

Ein technischer Anker wiederholt die 16 Detailreizpaare
aus LR-0090-E mit den gespeicherten Empfänger-Spikes.
Die Referenz muss in allen Fällen dieselben Cortexspikes
liefern. Ein neuer Pilot kreuzt drei weitere Netzstarts
mit drei neuen Reizbelegungen. Die Bestätigung kreuzt
sechs wiederum andere Netzstarts mit vier neuen
Belegungen. Die feinen Szenen haben dasselbe Grobbild.
Unabhängig generierte störende Bildmerkmale trennen
Referenz, Prüfung und Training.

Die externe Auswertung vergleicht die Empfänger-Spikes,
die Summe positiver afferenter Stromimpulse, den
erreichbaren Membranwert direkt vor der
Schwellenentscheidung und die ausgegebenen Spikes.
Für jede Zielzelle und 250 µs werden die Stromimpulse
summiert. Beim Membranwert wird das Maximum der
Summe aus bereits fortgeschriebenem Potential und
aktuellem Eingang relativ zur Schwelle abgelesen.
Refraktäre Zellen gehen in diese Ablesung nicht ein.
Die beiden Felder sind auf Hundertstel quantisiert.
Diese Analogauslese ist eine technische Diagnose.
Sie ist keine intern gelernte Auslese des Graphen.

Primär zählt die strikte Zuordnung über die
Cortex-Spikezeitbins gegenüber der Referenz mit
anfänglichen Gewichten. Stille, fehlende Referenzen und
Gleichstand zählen als Misserfolg. Im Pilot wählen wir
unter Varianten mit mindestens 80 Prozent aktiven
Prüfproben und höchstens fünf Prozentpunkten weniger
aktiven Antworten als die Referenz die Variante mit
den meisten richtigen Zuordnungen. Gleichstände folgen
der Tabellenreihenfolge. Wenn keine Variante die
Aktivitätsgrenzen erfüllt, verwenden wir die mit
der höchsten aktiven Quote als explorativen Vergleich.

In der Bestätigung braucht die ausgewählte Variante
mindestens zehn Prozentpunkte Zugewinn, eine positive
untere Grenze des gepaarten 95-%-Intervalls und
höchstens fünf Prozentpunkte weniger aktive Antworten
an der relevanten Intervallgrenze. Netzstarts und
Reizbelegungen werden getrennt resampelt. Für eine
zuverlässige absolute Zuordnung sind zusätzlich
mindestens 50 Prozent richtige Antworten erforderlich.
Die übrigen Vergleiche bleiben beschreibend. Stabile
externe Zuordnung und funktionaler Kontextabruf sind
getrennte Versuche.
