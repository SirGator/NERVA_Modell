# Neue Umrisse im realen Kameragast

Sechs frisch gestartete Debian-Gäste erfassten **18 reale
A–B–C-Folgen** mit beiden Bewegungsrichtungen und Warten.
Vier Gäste übersetzten die Kamera seitwärts, zwei drehten
sie bei festem Ursprung. In allen sechs Sitzungen lieferten
die beiden Bewegungen und Warten jeweils exakt dieselben
A/B-Zeitfolgen bei 8×8 und 32×20. Auch die erste
phasische Antwort A→B war je Sitzung gleich. Alle drei
Ausgänge C waren innerhalb jeder Sitzung in beiden
Auflösungen unterscheidbar. [Vorabplan](PLAN.md) ·
[Archiv](results/observations.json.gz)

## Physische Kontrollen

Die neuen Umrisse und Paletten bilden die Familien
`arcs` (Achteck und Keil) und `prongs` (Kreuz und Gabel).
In jeder Familie vertauschten zwei Blender-Szenen nur
die Tiefen der beiden homothetisch skalierten Flächen.
Unter Translation blieb B in jedem Tiefentauschpaar
bytegleich. A unterschied die beiden Tiefenlagen in
beiden Rasterauflösungen. Bei allen vier Vergleichen
einer ausgeführten Translation wechselte die Bildseite
mit der stärkeren Verschiebung beim Tiefentausch.

| Erscheinung und Kamerabewegung | Bewegte Tripel | Mittlere Verschiebung nah / fern |
| --- | ---: | ---: |
| `arcs`, seitliche Translation | 4 | 66,29 / 33,19 px |
| `prongs`, seitliche Translation | 4 | 66,09 / 33,02 px |
| `arcs`, reines Gieren | 4 | 45,79 / 45,79 px |

Die größte Abweichung einer Translationsmessung von der
geometrischen Erwartung lag bei 0,697 px. In beiden
Giergästen waren A, B und C für jede festgelegte zweite
Taste und beim Warten über die beiden Tiefenzuordnungen
bytegleich und tonisch identisch. Bei Gieren waren die
Bildbewegungen je Seite leicht verschieden. Dieselbe
Bildseite hatte dabei in beiden Tiefenzuordnungen
dieselbe Bewegung. Die sechs Warteproben lieferten
keinen gemessenen Flächenversatz und keine phasischen
Ereignisse. In den 66 Erfassungsfenstern wurden 60
Tastendrücke und sechs Wartefenster vollständig quittiert
beziehungsweise protokolliert. Die Bewegung begann
in der Mitte und erreichte bei keiner Alternative einen
Randanschlag.

Bei direkten Rohbildvergleichen gegen das erste A
beziehungsweise B derselben Sitzung traten in 8 von 24
Vergleichen Abweichungen auf. Je Vergleich änderten
sich höchstens zwei Pixel um eine Kanalstufe. Die vollständigen
tonischen Impulsfolgen und die erste phasische Antwort
blieben exakt gleich. Die aufgenommenen Bilder wurden
weder ersetzt noch bearbeitet.

Gegen die ursprüngliche Erwerbsfamilie, deren Prüffamilie
und die spätere Bestätigungsfamilie fanden sich keine
identischen RGB-Prüfsummen, vollständigen Impulsfolgen
oder vollständigen Mengen signierter Adressen. Einzelne
Rezeptoradressen können gemeinsam auftreten. Die beiden
Körperfamilien variieren Umriss, Textur und Farbe zugleich.
Dieser Aufbau belegt den optischen Tiefenhinweis in den
neuen Aufnahmen. Die native Nutzung vor C wurde in der
[Ausgangsschaltung](NATIVE.md) und mit einem
[lokalen Versatzrelais](CARRY.md) separat geprüft.

## Archiv und Wiederholung

`triples[]` enthält `family`, `mode`, `placement`,
die physische Taste und deren möglichen Motoranschluss
sowie die Bildschlüssel `a`, `b`, `c`. Der Modus
`rotation` kommt ausschließlich in `arcs` vor.
`stimuli[hash]` und `coarse[hash]` enthalten sortierte
Mikrosekunden-/Adresspaare der unveränderten
32×20- beziehungsweise 8×8-Sensoren. `phasic` enthält
sensorische Differenzantworten zwischen beobachteten
Bildern. Die optischen Schwerpunkte, Szenenkennung und
Tiefenzuordnung sind Daten der externen Prüfung.
Die öffentlichen Artefakte enthalten keine RGB-Bilder,
Tastenjournale oder maschinenspezifischen Pfade.

Die SHA-256 des Archivs lautet
`682c84942d8fa45d425eaa6072fa4652376fec8d4e3a07dc56f20898f4bb3eeb`.
Die zweite vollständige Auslese der privaten
Aufnahmen reproduzierte alle veröffentlichten Impulse
und externen Messwerte exakt. Ab `NERVA_Modell/research`.

```bash
module=action_effect.active_blender.debian_viewport.parallax.shape_transfer
python3 -B -m "$module.export" audit

python3 -B -m "$module.export" verify --private "$PRIVATE" \
  --assets "$ASSETS" --sensor "$FINE_SENSOR"
```

Der zweite Befehl benötigt die privaten, unveränderten
Aufnahmen und die gepinnten Medien und Sensorprogramme
des [früheren Versuchs](../step_transfer/README.md#wiederholung).
Für einen frischen physischen Lauf werden die vier
Szenen mit Blender 4.5.3 und `prepare.py` in einem neuen
privaten Ordner erzeugt. `capture` startet die
sechs netzlosen Sitzungen. `export write` legt anschließend
ein neues Archiv an.
