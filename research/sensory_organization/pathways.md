# Auf welchen lokalen Wegen stört die Gewichtsänderung?

Ein früher Empfänger ist eine Zelle, deren Verbindungen von den
Hemisphären nominell 240 µs benötigen. Ein später Empfänger erhält
den gleichen Weg mit 960 µs. Die [Vorserie](matched.md) zeigt eine
stärkere Zunahme einzelner Gewichte von frühen zu späten Empfängern.

Jetzt behalten die untersuchten Kontakte ihre Leitfähigkeit. Wir
setzen ihre Gewichte bei der Prüfung einer Kopie auf den jeweiligen
Ausgangswert zurück und lösen den Eingriff anschließend wieder.
In einer eigenen Bedingung behalten sie ihr Anfangsgewicht über
den gesamten Lernverlauf. Die übrigen Kontakte lernen wie zuvor.

## Sechs neue Starts

Die [1.344 Simulationen](results/pathways.json.gz) der
[offenen Suche](pathways.py) umfassen die Starts 29088 bis 29093.
Jede Zeile verwendet dieselben Netze mit beiden Belegungen der
Laufzeiten, beiden Übungsreihenfolgen und vier motorischen Zuordnungen.
Der Ausgangswert ohne Eingriff liegt bei **35,24 %** richtigen
Zuordnungswechseln nach beiden Übungen auf den neuen Bildern.

| Lokale Kontakte | Mittleres Gewicht nach beiden Übungen | Nur beim Test zurückgesetzt | Beim Lernen fest |
|---|---:|---:|---:|
| Früh → früh | 0,096 | 36,46 % | 36,46 % |
| Früh → spät | 0,193 | 40,97 % | 43,06 % |
| Spät → früh | 0,094 | 35,24 % | 35,24 % |
| Spät → spät | 0,093 | 36,46 % | 36,63 % |
| Alle lokalen Kontakte beider Zusatzregionen | 0,119 | 42,53 % | 44,62 % |
| Frühe Quellen aus der engeren Gegenprobe | 0,231 | 35,59 % | 35,42 % |
| Späte Quellen aus der engeren Gegenprobe | 0,089 | 35,24 % | 35,24 % |

Früh → spät umfasst 346 bis 371 von 1.440 lokalen Kontakten.
Bei der umgekehrten Laufzeitverteilung sind genau dieselben
Kontakte der Klasse spät → früh zugeordnet. Damit lässt sich der
Vergleich über die beiden Belegungen exakt nach Kontaktidentität
ausgleichen. Ein bloßer Vergleich der mittleren Gewichtszunahme
wäre weniger aussagekräftig. Die kleinere, nach Ziel, Aktivität und
Vorzeichen gepaarte Auswahl zeigt hohe Zunahmen und zugleich wenig
Verhaltensänderung.

Das Festhalten der frühen Eingänge später Empfänger verbessert in
dieser Vorserie vor allem die zweite Zuordnung. Sie steigt von 39,93 %
auf 48,26 %. Der Erhalt der ersten Aufgabe bezogen auf alle Fälle
steigt von 28,82 % auf 31,94 %. Bei der kurzfristigen Rücknahme
liegt der Erhalt weiterhin bei 28,82 %. Aus den
[sechs Startwerten](results/pathways-estimates.json.gz) allein folgt
daher noch keine belastbare Aussage zum Schutz vor Vergessen.

~~~sh
p=sensory_organization/results
python3 -B -m sensory_organization.pathways "$p/pathways.json.gz" --estimates "$p/pathways-estimates.json.gz"
~~~
