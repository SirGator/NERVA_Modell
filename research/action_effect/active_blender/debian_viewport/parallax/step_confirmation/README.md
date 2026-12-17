# Physische Bestätigungsfamilie mit zwei Schrittweiten

Zwei frische, netzlose Debian-Gäste zeichneten in Blender je 60
Gelegenheiten auf. Beide Gäste verwendeten dieselbe neue Textur- und
Positionsanordnung mit vertauschten Tiefen 4 und 8. Alle 104 Tastendrücke
wurden quittiert. Die 16 Wartefenster enthielten keine Tasteneingabe. Die
beiden Medien waren jeweils schreibgeschützt. [Vorabplan](PLAN.md) ·
[Archiv](results/observations.json.gz) · [Einzelschritte](results/steps.csv)

Die beiden Folgeschritte unterschieden sich bei allen **16/16**
Vergleichen in ihrer tatsächlichen Verschiebung beider Flächen, der
zweiten Differenzantwort sowie der 8×8- und 32×20-Tonik des Folgebildes C.
Die erste Differenzantwort war je Paar identisch. Bei **15/16** Paaren
waren zusätzlich alle Zeitpunkte der tonischen A- und B-Impulse in beiden
Auflösungen genau gleich. Damit verfehlte die Aufnahme die vorher
festgelegte Bedingung von 16 identischen Vorgeschichten. Alle 32 Tripel
bleiben im Archiv. [Paarvergleiche](results/matched.csv)

Das abweichende Paar liegt in der rechten Tiefenanordnung, außen,
rechtsgerichtet, mit erstem Port 0 und zweitem Tastenschritt 5 bzw. 33.
Zwischen beiden Bildern B änderten sich 63 Pixel um höchstens eine
Kanalstufe. Von 1.598 Feinimpulsen verschoben sich drei Zeitpunkte um
jeweils 1 µs. Die Anzahl, die Menge der signierten Adressen, die
komplette 8×8-Tonik und die erste phasische Folge blieben gleich. Eine
spätere Bewertung streng identischer Eingaben kann die 15 exakten Paare
und diese eine physische Abweichung getrennt ausweisen.

| Physische Messung | Ergebnis |
| --- | ---: |
| Geometrie und kalibrierte Phasik bei Bewegungen | 96/96 |
| Geometrie und kalibrierte Phasik bei Randanschlägen und Warten | 24/24 |
| Gleiche A- und B-RGB-Prüfsummen | 13/16 |
| Erwartete tonische Übereinstimmung genau einer Stelle je Tiefentausch | 16/16 |
| Identisches mittleres RGB-Bild der beiden Tiefenanordnungen | 1/1 |
| Schrittweite 0,20, mittlerer Verschiebungsbetrag nah / fern | 44,09 / 22,01 px |
| Schrittweite 0,30, mittlerer Verschiebungsbetrag nah / fern | 66,13 / 33,02 px |
| Größte horizontale Abweichung von der geometrischen Vorhersage | 0,527 px |

Das Archiv enthält 29 verschiedene RGB-Prüfsummen und 62 verschiedene
geordnete Bildpaare. Gegen beide früheren Schrittweitenfamilien sind die
Schnittmengen der RGB-Prüfsummen, exakten Tonikfolgen und vollständigen
Mengen signierter Adressen leer. Einzelne Adressen sind hingegen häufig
gemeinsam aktiv. Der maximale Jaccard-Wert gegenüber der alten
Erwerbsfamilie beträgt 29/35 bei 8×8 und 527/631 bei 32×20. Gegenüber
der alten Prüffamilie sind es 151/175 und 1063/1262.
[Tiefenvergleiche](results/swaps.csv) · [Prüfstatistik](results/summary.json)

Die 32 Tripel sind teilweise überlappende Aufnahmen derselben neuen
Erscheinungsfamilie. Die Gewebewirkung muss in der separat festgelegten
Modellprüfung gemessen werden. Diese Aufnahme tauscht Textur und
Anordnung gemeinsam und erlaubt damit keine getrennte Schätzung dieser
beiden Faktoren.

## Archiv und Wiederholung

Die SHA-256 des Archivs lautet
`5549113bf2539f918c796fb0cea913ed67050532c7eacdf37e061b253016f9f0`.
Das vorhandene [Schrittweitenformat](../step_transfer/README.md#verwendung-des-archivs)
bleibt erhalten. Alle `sessions[]` und `triples[]` tragen
`family: "confirmation"`. `stimuli[hash]` und `coarse[hash]` enthalten
die gemessenen Vollbildimpulse, `phasic` die Differenzantworten,
`panels` die externe Optikmessung und `pixels` die Bilddifferenzmaße.
Gerätequittungen, Szenenprüfsummen und verwendete Quellen sind
mitgespeichert. Die RGB-Dateien und Blender-Szenendateien bleiben privat.

Die zweite komplette Auslese beider Sensorauflösungen, Differenzkanäle
und Geometriemessungen stimmte exakt mit dem Archiv überein. Alle neun
Prüfungen des ursprünglichen Schrittweitenprogramms bestanden.
Öffentliche Prüfungen ab `NERVA_Modell/research`.

```bash
module=action_effect.active_blender.debian_viewport.parallax.step_confirmation
python3 -B -m "$module.verify" verify
python3 -B -m unittest action_effect.active_blender.debian_viewport.parallax.step_transfer.test_steps
```

Der vollständige Gegencheck benötigt die privaten Aufnahmen und
dieselben Mediensätze und Sensorprogramme wie
[der ursprüngliche Versuch](../step_transfer/README.md#wiederholung).
`PRIVATE`, `ASSETS` und `FINE_SENSOR` bezeichnen die entsprechenden
absoluten Pfade. Die festgelegten Grob- und Differenzsensoren müssen wie
im ursprünglichen Versuch im Forschungs-Buildverzeichnis verfügbar sein.

```bash
python3 -B -m "$module.export" verify \
  --private "$PRIVATE" --assets "$ASSETS" --sensor "$FINE_SENSOR"
```

## Modellvergleich bei unverändertem Erwerb

Die drei zuvor festgelegten lernenden Varianten unterschieden alle 15 exakt
gematchten Schrittweitenpaare vor dem dritten Bild. Die eingefrorene Variante
und die Variante ohne lokale Bestätigung erreichten 0 von 15. Das
physische Paar mit der Zeitabweichung bleibt in den Einzelantworten sichtbar
und wird im Bericht getrennt ausgewertet. Das Training verwendet
ausschließlich die zuvor publizierte Erwerbsfamilie. Die Wiederholung war für
beide Aufnahmen und alle nativen Antworten exakt. [Vergleich und Reichweite](../STEP_EVIDENCE.md) · [Prüfergebnisse](results/evidence.json)

Mit dem gepinnten [Rust-Host](https://github.com/SirGator/NERVA_Modell/blob/570291513e9b354dc7df19330ee656d816db113c/research/action_effect/active_blender/local_motion/parallax_forecast/EVIDENCE.md) lässt sich der Vergleich ab `research` wiederholen.

```bash
lab=action_effect/active_blender/debian_viewport/parallax
python3 -B -m action_effect.active_blender.debian_viewport.parallax.step_evidence \
  --archive "$lab/step_transfer/results/observations.json.gz" \
  --confirmation-archive "$lab/step_confirmation/results/observations.json.gz" \
  --confirmation-sha256 5549113bf2539f918c796fb0cea913ed67050532c7eacdf37e061b253016f9f0 \
  --binary /pfad/zum/nerva-active-blender-parallax-forecast \
  --binary-sha256 2e9dd12ae459e32f04d112c58c807e8e375395bf2d3ed525ed6395454f49e76e \
  --reference "$lab/step_transfer/results/cohort_audit.json" \
  --verify-against "$lab/step_confirmation/results/evidence.json" \
  --output /pfad/zur/neuen/evidence.json
```
