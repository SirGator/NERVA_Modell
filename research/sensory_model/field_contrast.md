# Die Kontrastschicht schützt ruhende Bilder an drei Kanten

Die neue Schaltung erhält mit Störpixeln an den vier Kanten
**252 von 252 Debian-Aufnahmen** und **322 von 384 gerasterten
Zeichen**. Die geplanten mindestens 90 % je Sammlung sind
damit **verfehlt**. Alle 62 Fehler liegen an der oberen Kante
der gerasterten Bilder. Dort behält das Netz jeweils den ganzen
Fleck. Keines der ursprünglichen Zeichen verliert ein Pixel.

[Vorab festgelegter Plan][plan] · [Versuch](field_contrast.py) ·
[Archiv](results/field-contrast.jsonl.xz) · [Einzelwerte](results/field-contrast-estimates.json.gz) ·
[Unabhängige Prüfung](audit_field_contrast.py)

![Richtige Bildfelder nach Kante und Beispiel am gerasterten a](../sensory_organization/figures/field-contrast.svg)

## Wie die Schicht arbeitet

Die beiden Vorzeichen der RGB-Änderung laufen über getrennte
Wege. Jeder Ort hat dieselbe [Verschaltung][native]. Ab einem
mittleren Kontrast von 180 erregt ein Ort die innere Gruppe
und hemmt über eine zweite Zelle die Gruppen im äußeren Ring.
Bei 21 µs kann eine Zelle feuern, wenn der Ort selbst aktiv ist
und die Zahl starker Impulse im Quadrat von drei mal drei Pixeln
die Zahl im äußeren Ring um mindestens sieben übersteigt.

Diese Aktivität trifft nach 280 µs bei hemmenden Zellen im
direkten Umfeld ein. Dort muss auch der lokale starke Kontrast
ankommen. Wählt das Netz eine Verschiebung des Cursors aus,
unterdrückt eine weitere hemmende Zelle den neuen Weg. Bei
341 µs erreicht der verbleibende hemmende Impuls die letzte
[Nachbarschicht](retinal_support.md). Die Bewegungsvorhersage
bleibt lernfähig. Für die zusätzliche Schicht sind die
Verbindungen fest.

## Welche Bildmuster übertragen sich?

Im Hauptvergleich variieren Seite und freie Ecke des Flecks
aus acht Pixeln mit Kontrast 206. Vor jeder Prüfung hat das Netz
eine einzelne Bewegung gesehen. Bei den Debian-Aufnahmen gehört
dazu das Schreiben eines h. Bei den gerasterten Zeichen bewegt
sich der Cursor ohne Schrift. Jede Prüfung beginnt aus demselben
eingefrorenen Zustand der jeweiligen Ansicht. Ein Treffer verlangt
sämtliche vorzeichenbehafteten Pixel sowie beide Elektrodenmengen.

| Variante | Debian / 252 | Zusatzpixel übrig / 2.016 | Echte Pixel verloren | Gerastert / 384 | Zusatzpixel übrig / 3.072 | Echte Pixel verloren |
|---|---:|---:|---:|---:|---:|---:|
| Ausgang abgetrennt | 100 | 1.183 | 0 | 183 | 1.562 | 0 |
| Ohne äußeren Ring | 144 | 0 | 1.268 | 137 | 0 | 5.745 |
| Auch bei Bewegung aktiv | 252 | 0 | 0 | 322 | 496 | 0 |
| Schwelle sechs | 252 | 0 | 0 | 339 | 268 | 105 |
| Gewählte Variante | **252** | **0** | **0** | **322** | **496** | **0** |

Von den 3.072 Zusatzpixeln der zweiten Sammlung verschwinden
2.576. Die kleinere Schwelle verbessert die Zahl vollständiger
Felder. Allerdings gehen dann schon bei drei sauberen Zeichen
27 echte Pixel verloren. Ohne äußeren Ring bleiben von den 159
sauberen Bildern nur 78 vollständig erhalten. Die Prüfungen
weisen keinen Vorteil der Abschaltung bei Bewegung nach.

Die gewählte Variante erhält alle 159 sauberen ruhenden Bilder,
alle 159 sauberen bewegten Bilder und alle 159 bewegten Bilder
mit acht hellen Randpixeln. Dies gilt auch bei derselben
Randstörung ohne Bewegung. Bei den [bisherigen Debian-Messungen](field_debian.md)
war im letzten Fall nur eines von 63 Bildern richtig.

## Wo die Form entscheidet

Die folgenden Eingänge dienten als Gegenproben. Jeder Test
verwendet wieder die gewählte Variante bei ruhendem Cursor.

| Form | Debian / 63 | Gerastert / 96 |
|---|---:|---:|
| Achterblock links, Kontrast 255 | 63 | 96 |
| Derselbe Block, Kontrast 179 | 1 | 4 |
| Rechteck aus zweimal vier Pixeln | 1 | 4 |
| Strich aus acht Pixeln | 1 | 4 |
| Entfernter Block aus 16 Pixeln | 0 | 0 |

Als weiteres echtes Zeichen zeigen wir in jeder Ansicht ein
einzelnes ausgefülltes Quadrat von drei mal drei Pixeln. Mit
abgetrenntem Ausgang bleiben alle 13 Quadrate erhalten. Die
gewählte Schaltung entfernt **alle 117 Pixel** dieser Quadrate.
Daraus folgt eine praktische Grenze. Aus der Form allein kann
das Netz nicht wissen, ob ein kompakter Fleck zum Inhalt gehört.

Im [gespeicherten Modell](README.md#helle-flecken-bei-ruhendem-und-bewegtem-cursor)
kann man den Versuch mit `--retina contrast` und
`--retina dual-contrast` bis zur Motorantwort fortsetzen.

Die [Weiterentwicklung mit vier Richtungen](field_edges.md)
schützt das volle Quadrat und prüft versetzte Flecken beider
Vorzeichen an allen vier Kanten.

## Reproduktion

Die Rekonstruktion kontrolliert 9.800 Darbietungen, 20.419.831
Impulse, 36.120 Gewichtsänderungen und 250.900 gespeicherte
Gewichte. Alle fünf Varianten haben je Ansicht dieselben
Kontaktzahlen, Bewegungsvorhersagen und ursprünglichen
Restimpulse.

~~~sh
cd research
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/field-contrast
python3 -B -m sensory_model.field_contrast "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_field_contrast "$p.jsonl.xz" "$p-estimates.json.gz"
python3 -B -m sensory_organization.field_contrast_figure
~~~

[plan]: https://github.com/SirGator/NERVA_Modell/blob/00d5a37060d58501333e67408cba82b99d4b83b1/research/sensory_model/CONTRAST_PLAN.md
[native]: https://github.com/SirGator/NERVA_Modell/blob/e2691510d74d4b013eafbe89b66c70124d74b166/research/examples/sensory_organization/foreground/contrast.rs
