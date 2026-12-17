# LR-0090-H · Wo die sichtbare Wirkung zweier Tasten unterscheidbar bleibt

**A und B erreichen den Sensor mit unterscheidbaren Zeiten.** Beim
bisherigen räumlichen Kontrast ließen sich in sechs kontrollierten
Debian-Konfigurationen die drei Antworten auf A, B und Warten über
die exakten Impulsfolgen unterscheiden. Bei 250-µs-Bins gelang dies
in keiner. Ein verstärktes lokales Zeitsignal trennte alle sechs
Tripel auch nach dieser Zeitverdichtung. A und B aktivierten dabei
dieselben zwei Adressen. Das [Primärkriterium](results/gate.csv)
unterschiedlicher neuer Adressmengen blieb bei **0/6**.

[Vorabplan](PLAN.md) · [Rust-Sensor](../../examples/baby1_sensor.rs) ·
[Aufnahmereplay](capture.py) · [Auswertung](analysis.py) ·
[Impulsarchiv](results/observations.json.gz)

## Gleiche Ausgangsbilder

Der [getrennte physische Versuch](../paired_debian/PLAN.md)
lieferte für drei Hintergründe und zwei Zeigerlagen je drei
unabhängige Gäste mit bytegleichem Ausgangsbild. Verglichen
wurden das Bild nach einer quittierten Taste und das unveränderte
Bild nach Warten. Die Rezeptorvorgeschichte besteht hier aus einem
einzigen gemeinsamen Vorbild.

Alle Varianten benutzen 8×8 Orte, drei Farbkanäle und zwei
Vorzeichen pro Kanal. Damit stehen 384 Adressen zur Verfügung.
Der räumliche Kontrast, die Differenz zum letzten Wert und der
Rest zum lokalen gleitenden Mittel stammen aus demselben
[Rezeptormodul](../../sensor_adaptation/receptors.rs). Die langsame
Spur übernimmt je Bild 1/16 der Abweichung. Der Faktor 8
verstärkt den signierten Wert **vor** der Impulserzeugung.
Die einzelnen Impulse behalten die Amplitude 1,125. Ihre Zahl
und Latenz dürfen sich ändern.

[Alle sechs Tripel](results/triplets.csv) werden innerhalb
der jeweiligen Ausgangslage bewertet. Eine Spalte zählt einen
Treffer, wenn die drei Ausgänge A, B und Warten darin paarweise
verschieden sind. Ein Bin umfasst 250 µs und beginnt am
Vielfachen von 250 µs ab Bildbeginn. Es zählt auch die Zahl der
Impulse je Adresse und Bin.

| Reizsignal | Exakte Zeitfolge | Zeitbins | Impulszahl je Adresse | Adressmenge | Impulse gesamt A / B / Warten |
| --- | ---: | ---: | ---: | ---: | ---: |
| Kontrast | 6/6 | 0/6 | 0/6 | 0/6 | 598 / 598 / 610 |
| Kontrast ×8 | 6/6 | 6/6 | 0/6 | 0/6 | 2.028 / 2.028 / 2.034 |
| Differenz oder Rest | 0/6 | 0/6 | 0/6 | 0/6 | 0 / 0 / 0 |
| Differenz oder Rest ×8 | 6/6 | 6/6 | 6/6 | 0/6 | 12 / 18 / 0 |

Die beiden zeitlichen Regeln liefern nach einem einzigen Vorbild
konstruktionsbedingt identische Ergebnisse. Bei Faktor 8 wiederholte
sich in allen sechs Konfigurationen dasselbe Muster.

| Aufnahme | Impulszeiten Adresse 342 | Impulszeiten Adresse 344 |
| --- | --- | --- |
| A | 1.175 µs | 1.248 µs |
| B | 1.129 und 2.329 µs | 1.217 µs |
| Warten | keine | keine |

Für beide Tasten lagen die ersten Impulse in demselben Bin. Erst der
zweite Impuls an Adresse 342 machte B bei 250 µs unterscheidbar.
In der [ergänzenden Auswertung](results/paired.csv) mit nur dem
ersten Impuls pro Adresse fiel die Trennung für die Zeitspur von
6/6 auf 0/6. Die Gesamtanregung pro Tripel betrug für A 2,25 und
für B 3,375 Modelleinheiten. Diese Trennung kann deshalb bereits
von der Impulszahl abhängen. Verstärkter räumlicher Kontrast trennte
die drei Fälle auch nach Beschränkung auf den jeweils ersten Impuls.
Die veränderte Verstärkung ist selbst ein wirksamer Faktor.

## Welche Bildanteile tragen bei?

Die [Pixelzählungen](results/sources.csv) zeigen erhebliche
Begleitänderungen. Bei zentralem Zeiger änderte A 768 Pixel,
davon 176 im unteren Band der Textzeile. Bei B waren es 833
und 220. Beim versetzten Zeiger lagen die entsprechenden Größen
bei 872 und 208 sowie 987 und 245. Die räumliche Ursache aller
Änderungen außerhalb der Zeile ist offen.

Für eine zusätzliche, synthetische Herkunftsprobe wurden die
Werte außerhalb der Zeilen 720 bis 767 oder innerhalb dieser
Zeilen am Ausgangswert gehalten. Die Hauptprüfung erhielt die
unveränderten Bilder. Beim bisherigen Kontrast und bei der
verstärkten Zeitspur reproduzierte das Band allein in allen
zwölf Tastenfällen die vollständigen Impulsfolgen. Der Rest
allein ergab jeweils die Warteantwort. Bei verstärktem Kontrast
veränderten auch die übrigen Pixel den vollständigen Code.
Das Band trennt Bildbereiche und kann selbst Begleitänderungen
enthalten. Es wird in keinem regulären Sensorpfad verwendet.

## Fortgesetzte historische Bildfolgen

Auf den 36 Sitzungen des [Aktionskopieversuchs](../../baby1_action_copy/README.md)
stimmten beim normalen Kontrast die Impulszahlen und Spikehashes
aller **1.728** tatsächlich verarbeiteten Bilder mit den damaligen
Ausgaben überein. Das Folgebild der letzten Aktion ist jeweils
eine zusätzliche Sensorprobe. Wir vergleichen die Antwort auf
das echte Folgebild mit der erneuten Vorlage des Vorbildes bei
identischem vorherigem Rezeptorzustand. Nur die wirklichen
Aufnahmen bestimmen die weitere Spur.

Die [Chronik](results/history.csv) führt sowohl alle Sitzungen als
auch die 24 verschiedenen vollständigen Bildfolgen auf. Die folgende
Tabelle zählt in der zweiten Gruppe die unterscheidbaren exakten
Impulsfolgen. Eine neue Adresse bedeutet Aktivität beim Folgebild,
die beim erneuten Vorbild vollständig fehlt.

| Signal | Tasten | Tasten mit mindestens 2 neuen Adressen | Zeigerbewegung | Benutzte Kachel |
| --- | ---: | ---: | ---: | ---: |
| Kontrast | 142/142 | 16/142 | 497/593 | 42/42 |
| Kontrast ×8 | 142/142 | 11/142 | 592/593 | 42/42 |
| Differenz | 0/142 | 0/142 | 209/593 | 41/42 |
| Differenz ×8 | 142/142 | 142/142 | 394/593 | 42/42 |
| Rest zur Spur | 90/142 | 3/142 | 354/593 | 41/42 |
| Rest zur Spur ×8 | 142/142 | 31/142 | 548/593 | 42/42 |

Bei den 142 Tastenfolgen ergab die unmittelbare Differenz ×8
insgesamt 411 Impulse gegenüber null bei Wiederholung. Der Rest
zur langsamen Spur ×8 erzeugte 6.627 gegenüber 6.467. Auf 313
Warte- und 44 blockierten Bewegungsschritten blieben die Bilder
gleich und die Antworten in beiden gleich initialisierten Zweigen
identisch. Der Rest ×8 erzeugte bei 297/313 Wartebildern trotzdem
Impulse. Allein anhaltende Aktivität zeigt daher keine neue
Wirkung. Von 18 Klicks ohne benutzte Funktion zeigten zwei einen
sichtbaren Bildwechsel. [Änderungszahlen pro Schritt](results/pixels.csv)
halten diese Fälle separat fest.

Unter den 138 verschiedenen vollständigen Tastenvorbildern fand
sich keines mit beiden tatsächlich ausgeführten Tasten. Die 70
[früher gewählten Transferproben](results/transfer.csv) enthalten
zehn [Paarphasen mit beiden Tasten](results/transfer_pairs.csv)
aus fünf Sitzungen. Keine der sechs Signalvarianten erreichte
in einer dieser Paarphasen die geforderten unterschiedlichen
Mengen mit jeweils mindestens zwei neuen Adressen. Die beteiligten
Bilder und Vorgeschichten unterscheiden sich dort. Die separaten
Tripel schließen diese Lücke allein für den ersten Übergang.

## Reichweite und Reproduktion

Die Daten zeigen eine mögliche sensorische Unterscheidung. Ob
nachfolgende Zellen die zusätzlichen Impulse trotz ihrer Refraktärzeit
nutzen, und ob aus einer Aktionskopie eine passende Erwartung entsteht,
bleibt gesondert zu prüfen. Ein direkter Folgetest kann bei gleich
vielen Impulsen zuerst nur die frühen Zeiten und anschließend den
zusätzlichen Impuls variieren. Keine der sechs Regeln erhält
Aktionsidentitäten oder externe Bewertungen.

Aus `NERVA_Modell/research` rekonstruiert der folgende Aufruf
alle Tabellen und prüft die historischen Sensorhashes.

```bash
bash baby1_copy/sensory_effect/verify.sh
```

Der vollständige Vergleich benötigt die beiden privaten Kampagnenordner
mit den archivierten RGB-Bildern. Er baut ausschließlich
`baby1_sensor`, startet keine VM und sendet keine Aktionen.

```bash
bash baby1_copy/sensory_effect/verify.sh "$H_GUEST_RUNS" "$PAIRED_EFFECTS"
```

Das Wiederholen der Messung reproduzierte alle Impulszeiten, Adressen
und physischen Zählungen. Öffentlich gespeichert sind Rezeptorereignisse
als Paare aus Mikrosekunden und Adresse sowie Messwerte und Prüfsummen.
Die RGB-Aufnahmen bleiben außerhalb des Repositorys.
