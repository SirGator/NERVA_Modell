# Wie vier Regionsfunktionen gemeinsam eine Handlung steuern

**Mit allen vier Eingriffen wählte NERVA in 514 von 1.728 Fällen die
richtige Bewegung und sagte ihre Folge korrekt voraus.** Bei bekannter
Frage reichten dafür bereits die gezielte Weiterleitung und zeitlich
getrennte Handlungskopien. Die Grundbedingung erreichte 275 Treffer.

Wenn die Frage ungewohnt aussah und die Bilder verspätet eintrafen,
half zusätzlich eine längere Membranzeit. Die gemeinsame Trefferzahl
stieg von 59 auf 236 von 576. Bei aktiver Kanalsperre brachte die
zusätzliche Gegenhemmung im Bildrelais keinen weiteren Treffer.

[Einzelversuche](REGIONEN_TEST.md) ·
[Vorabplan](sensory_model/REGION_COUPLED_PLAN.md) ·
[Zusatzprobe](sensory_model/REGION_COUPLED_TRANSFER.md) ·
[Vergleich am VM-Modell](sensory_model/region_interaction.md)

## Was das Netz tun muss

Eine visuelle Frage legt fest, welches von zwei nacheinander
gezeigten Zeichen eine Bewegung auslösen soll. Das Netz hat vorher
an einzelnen Zeichen gelernt. Das ausgewählte Zeichen ist `i` oder
`m`. Zusätzlich sieht das Netz ein Kontextbild `c` oder `x`.
Je nach Bewegung und Kontext schaltet die Umwelt eine von zwei Lampen.
Eine zweite Welt vertauscht die Lampen bei identischem Bildablauf.

Ein Treffer erfordert in **beiden Welten** genau die richtige Bewegung
und die jeweils passende Vorhersage, bevor eine Lampe aufleuchten
könnte. Dazu müssen mindestens vier Zellen eines Lampenfelds feuern,
mit mindestens zwei Stimmen Vorsprung. Alle Fehler bleiben im Nenner.
Bei leerer Zielposition sollen Bewegung und eindeutige Vorhersage
ausbleiben. Diese Fälle zählen getrennt.

Die vier Bezeichnungen stehen für funktionale Hypothesen im selben
[NERVA-Graphen](examples/sensory_organization/timed_visual/coupled.rs).
Er umfasst 983 Zellen und 27.120 Kontakte. Die Bewegungsimpulse
laufen über [Synapsen zu den Vorhersagezellen](examples/sensory_organization/timed_visual/coupled/lamp.rs).
Im Test bekommt das Netz nur Elektrodenmuster und Zeitpunkte.

| Bit | Hypothese | Eingriff |
|---|---|---|
| 1 | Kleinhirn, zeitliche Vorhersage | Schnelle und langsame Kopien erreichen getrennte statt gemischter Empfängergruppen. |
| 2 | Basalganglien, Konkurrenz | Eine Auswahlgruppe hemmt die andere Bildweiterleitung. |
| 4 | Thalamus, Weiterleitung | Die gelernte Frageantwort sperrt den unpassenden Zeitkanal. |
| 8 | Präfrontaler Cortex, Erhalt | In 32 Auswahlzellen hält ein Eingang länger nach. Die Membranzeit steigt von 340 auf 850 µs. |

Die Nummer einer Variante ist die Summe ihrer aktiven Bits.
Die Grundbedingung 0 behält die gemischte Handlungskopie. Variante 31
ist eine zusätzliche Kontrolle mit durchtrennter Handlungskopie im
ansonsten vollen Netz. Die Vorhersage wirkt hier nur in Richtung
Lampenfeld. Sie kann eine falsche Bewegung im selben Versuch nicht
rückwirkend korrigieren.

## Welche Kombination hilft bei bekannter Frage?

Die Zielzeichen und Kontextbilder stammen aus drei neuen Ansichten.
Die Darstellung der Frage ist bekannt. Jede Zeile umfasst 24 Starts.
Das Intervall bezieht sich auf den Unterschied der gemeinsamen
Trefferquoten zwischen dem vollen Netz und der jeweiligen Variante
in Prozentpunkten.

| Variante | Auswahl richtig /1.728 | Zusätzlich Folge richtig /1.728 | Differenz [95-%-Intervall] |
|---|---:|---:|---:|
| 15 · alle vier | 816 | **514** | — |
| 14 · gemischte Kopien | 816 | 316 | +11,46 [9,14 bis 13,66] |
| 13 · ohne Gegenhemmung | 816 | 514 | 0 [0 bis 0] |
| 11 · ohne Kanalsperre | 316 | 196 | +18,40 [16,44 bis 20,54] |
| 7 · kürzere Membranzeit | 816 | 514 | 0 [0 bis 0] |
| 5 · nur getrennte Kopien und Kanalsperre | 816 | 514 | 0 |
| 0 · Grundbedingung | 736 | 275 | +13,83 [11,11 bis 16,55] |
| 31 · Kopie unterbrochen | 816 | 0 | +29,75 [27,31 bis 32,18] |

Die 198 zusätzlichen gemeinsamen Treffer gegenüber gemischten Kopien
entstehen bei identischen Bewegungen. Davon entfallen 138 auf verspätete
Bilder. Die Armvergleiche 15 gegen 13 und 15 gegen 7 ergeben bei
allen 24 Starts dieselben Trefferzahlen. Das belegt keine allgemeine
Gleichwertigkeit dieser Schaltungen.

## Warum eine positive Wechselwirkung täuschen kann

Bei 150 µs verspäteten Bildern hängt der Effekt der längeren
Membranzeit stark von der Kanalsperre ab. Je Feld gehen alle vier
Belegungen von Kopien und Gegenhemmung ein, also 4 × 576 Fälle.

| Bekannte Frage, verspätete Bilder | 340 µs | 850 µs |
|---|---:|---:|
| Ohne Sperre, Bewegung und Folge | 668 | 237 |
| Mit Sperre, Bewegung und Folge | 668 | 668 |

Ohne Sperre verliert das Netz 431 Treffer. Mit Sperre vermeidet es
diesen Verlust. Die Differenz der Änderungen beträgt **+18,71
Prozentpunkte** [16,45 bis 21,09]. Bei 340 µs waren beide Gruppen
bereits gleichauf. Bei leerem Ziel schweigt das volle Netz 576 von
576 Mal, ohne Sperre nur 222 Mal.

Die längere Zeitkonstante folgt einer einfachen Rechnung. Für einen
isolierten Beitrag mit exponentiellem Abklingen gilt
`exp(−100/340) = exp(−250/850) ≈ 0,745`. Gleichzeitig steigt der
Rest eines 1.200 µs alten Signals von 0,029 auf 0,244. Eine längere
Zeitkonstante kann also auch störende Beiträge erhalten. Die Formel
allein erklärt weder die Schwellenüberschreitungen noch das Verhalten
des gesamten Netzes.

## Was ändert sich bei einer ungewohnten Frage?

In der explorativen Zusatzprobe änderte sich nur die Darstellung
der Frage. Sie stammt jetzt aus derselben ungesehenen Ansicht wie die
beiden Zeichen. Alle 24 Lernverläufe mit je vier Lampenbedingungen
stimmten mit der ersten Serie überein. Das sind dieselben Starts
und dieselben Zuordnungen.

| 150 µs verspätet, je 576 Fälle | Richtige Motorgruppe führt | Genau ein richtiger Aktor | Zusätzlich richtige Folge |
|---|---:|---:|---:|
| Bekannte Frage, 340 µs | 576 | 388 | 236 |
| Bekannte Frage, 850 µs | 576 | 388 | 236 |
| Neue Ansicht der Frage, 340 µs | 186 | 90 | 59 |
| Neue Ansicht der Frage, 850 µs | 576 | 388 | 236 |

**Der längere Erhalt hilft bei der neuen Darstellung der Frage.**
Mit den anderen drei Funktionen steigt die Zahl gemeinsamer Treffer
bei Verspätung von 59 auf 236. Der zusätzliche Gewinn gegenüber der
bekannten Frage beträgt **30,73 Prozentpunkte** [27,26 bis 34,03].
Bei allen 24 Starts hat er dasselbe Vorzeichen. Für die Bewegung
allein sind es +51,74 [48,26 bis 55,21]. Damit lassen sich die
unterschiedlichen Befunde zur Verspätung schon durch einen Wechsel
des Fragebilds nachvollziehen. Der [frühere Kontextversuch](sensory_model/context_test.md)
verlangt darüber hinaus mehrere Zeichenpaare, Einzelbilder und beide
Fragebedeutungen je Start.

### Alle Kombinationen

Jede Zelle zeigt **gemeinsame Treffer**. Die beiden Gesamtspalten
enthalten je 1.728 Fälle mit Ziel. Die drei folgenden Spalten
schlüsseln nur die neue Frageansicht nach den drei Bedingungen auf.
Die letzte Spalte zählt die richtigen Enthaltungen separat.

| Variante | Bekannte Frage | Neue Ansicht | Pünktlich /576 | Schwach /576 | Verspätet /576 | Leer /576 |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 275 | 181 | 110 | 50 | 21 | 462 |
| 1 | 463 | 257 | 139 | 61 | 57 | 462 |
| 2 | 316 | 237 | 194 | 22 | 21 | 462 |
| 3 | 514 | 331 | 250 | 24 | 57 | 462 |
| 4 | 316 | 239 | 196 | 22 | 21 | 576 |
| 5 | 514 | 337 | 254 | 24 | 59 | 576 |
| 6 | 316 | 239 | 196 | 22 | 21 | 576 |
| 7 | 514 | 337 | 254 | 24 | 59 | 576 |
| 8 | 76 | 83 | 16 | 45 | 22 | 174 |
| 9 | 127 | 108 | 15 | 63 | 30 | 174 |
| 10 | 106 | 89 | 36 | 4 | 49 | 174 |
| 11 | 196 | 165 | 44 | 4 | 117 | 174 |
| 12 | 316 | 316 | 196 | 22 | 98 | 576 |
| 13 | 514 | **514** | 254 | 24 | 236 | 576 |
| 14 | 316 | 316 | 196 | 22 | 98 | 576 |
| 15 | 514 | **514** | 254 | 24 | 236 | 576 |
| 31 | 0 | 0 | 0 | 0 | 0 | 576 |

Die Gegenhemmung hilft besonders dort, wo die Kanalsperre fehlt.
Bei neuer Frage und pünktlichen Bildern steigt die Zahl gemeinsamer
Treffer von 139 auf 250, wenn zu den getrennten Kopien nur die
Gegenhemmung hinzukommt (1 → 3). Bei schwachen Bildern sinkt sie
dagegen von 61 auf 24. Sobald die Kanalsperre greift, erreicht
Variante 13 in beiden Serien dieselben Werte wie 15. In der ersten
Lampenwelt stimmen sogar die protokollierten Impulsfolgen von
Motor, Aktoren, Kopie und Lampenfeld überein. Im [Einzelversuch](sensory_model/basal_test.md)
blieb das konkurrierende Zeichen vollständig sichtbar. Hier verlieren
beide Zeichen je sechs aktive Elektroden.

### Wie groß ist das Zusammenspiel?

Die Tabelle zeigt, um wie viele Prozentpunkte sich der Beitrag der
einen Funktion ändert, wenn die andere hinzukommt. Die vier
Kombinationen der übrigen Faktoren gehen mit gleichem Gewicht ein.
Messwert sind die gemeinsamen Treffer über alle Fälle mit Ziel.

| Kombination | Bekannte Frage | Neue Ansicht |
|---|---:|---:|
| Kopie × Gegenhemmung | +0,71 | +1,00 |
| Kopie × Kanalsperre | +3,83 | +4,64 |
| Kopie × Erhalt | −3,54 | +1,90 |
| Gegenhemmung × Kanalsperre | −2,76 | −2,79 |
| Gegenhemmung × Erhalt | +0,10 | −0,97 |
| Kanalsperre × Erhalt | **+15,38** | **+15,47** |
| Wechselwirkung vierter Ordnung | −1,68 [−2,78 bis −0,58] | −1,91 [−2,95 bis −0,87] |

Die letzte Zeile ist eine gesonderte Rechnung. Von der Summe der
Trefferquoten bei einer geraden Anzahl aktiver Faktoren wird
die Summe bei ungerader Anzahl abgezogen. So entfallen Effekte von
einzelnen Faktoren, Paaren und Dreiergruppen. Das negative Ergebnis
liefert keinen Anhaltspunkt für einen zusätzlichen Gewinn, der
alle vier Eingriffe zugleich voraussetzt. Es bedeutet auch nicht,
dass das volle Netz schlechter als die Grundbedingung abschneidet.
Die Kontrolle 31 geht in keine dieser Rechnungen ein.

## Wo das volle Netz scheitert

Bei schwachen Bildern bleiben für beide Zeichen je 18 von 24 aktiven
Elektroden erhalten. Die erste Zahl ist die nachträgliche Auslese
der stärksten Motorgruppe. Nur eine Gruppe mit eindeutig mehr
Impulsen als jede andere gilt dabei als führend. Für eine Handlung
müssen mindestens vier Motorzellen einer Gruppe gleichzeitig feuern.
Lösen mehrere Gruppen aus, zählt die Handlung als Fehler. Die
nachträgliche Auslese steuert keinen Aktor.

| Variante 15, je 576 Fälle | Richtige Gruppe führt | Aktor richtig | Kein Aktor | Mehrere Aktoren | Bewegung und Folge richtig |
|---|---:|---:|---:|---:|---:|
| Pünktlich | 576 | 388 | 96 | 92 | 254 |
| Schwach | 516 | 40 | 536 | 0 | 24 |
| Verspätet | 576 | 388 | 96 | 92 | 236 |

Beide Darstellungen der Frage ergeben in Variante 15 dieselben
Zähler. **Bei schwachen Bildern bleibt 476-mal eine richtige
Führung ohne Bewegung.** Das erklärt einen großen Teil der Ausfälle.
Auch bei korrekter Bewegung bleibt die Vorhersage schwierig.
Von 816 richtigen Bewegungen verfehlen 302 das gemeinsame Kriterium.
In 222 Fällen bleibt mindestens eine Lampenantwort zu schwach,
in weiteren 56 ist der Vorsprung zu klein und in 24 Fällen liegt
eine klare, aber falsche Vorhersage vor.

Als Nächstes lohnt ein Vergleich der festen Aktorschwelle mit einer
neuronalen Konkurrenz direkt zwischen den Motorgruppen. Die aktuelle
Gegenhemmung greift früher an der Bildweiterleitung. Eine niedrigere
Schwelle allein kann Mehrfachauslösungen begünstigen. Deshalb gehören
leere Ziele und mehrere aktive Aktoren in denselben Vergleich.

## Gegenprobe im regulären VM-Modell

Im [separaten Versuch am regulären Sehmodell](sensory_model/region_interaction.md)
laufen alle 16 Kombinationen an 24 weiteren Starts mit synthetischen
Bildern. Die vier Eingriffe betreffen dort eine Handlungskopie,
die direkte Motorhemmung, die Zahl starker Brücken und die Dauer
der lokalen Aktivität. Diese Schaltung enthält keine erlernte
Lampenvorhersage. Sie erhält auch kein trainiertes Links-rechts-Ziel.

* Nach 80 ms war die frühere Bildseite im zweiten Teil des Netzes
  im vollen Aufbau in 12 von 48 Paarprüfungen auslesbar, bei kürzerer
  Membranzeit in 0. Die Wechselwirkung mit der Zahl starker Brücken
  bleibt mit +9,9 Punkten [−3,1 bis 24,0] unsicher.
* Mit Gegenhemmung feuerte bei 61 von 144 Abfragen genau eine
  Motorzelle. Ohne Gegenhemmung waren es 18. Keine der 16 Varianten
  wählte bei 16 oder 80 ms durchgehend die zur Bildseite passende
  Taste über alle drei Bildhöhen.

Damit kann eine Information im Netz auslesbar bleiben, obwohl das
Verhalten sie noch nicht zuverlässig nutzt. Diese Offline-Messung am
VM-Modell erlaubt keine Aussage über den realen Desktopbetrieb.

## Versuchsdaten und Reproduktion

Der [Vorabplan](sensory_model/REGION_COUPLED_PLAN.md) lag unter
`9345fb9` vor, die Festlegung der einheitlichen Aktorschwelle
nach dem technischen Vorlauf unter `0ee2153`. Die [neue
Frageansicht](sensory_model/REGION_COUPLED_TRANSFER.md) wurde nach der
ersten Auswertung unter `6523ce1` festgelegt. Alle Intervalle sind
beschreibende Perzentilintervalle aus 100.000 gepaarten Ziehungen von
24 ganzen Starts. Sie erfassen die Streuung bei diesem Bildmaterial.
Für die vielen Vergleiche ist keine Mehrfachkorrektur vorgenommen.

Je Start lernt das visuelle Netz an 96 Folgen. Nur die 20.160
Kontaktgewichte wechseln in die erweiterte Schaltung. Die neuronale
Dynamik startet an dieser Grenze neu. Die räumlichen Positionen der
zusätzlichen Zellen entsprechen denen im [Lampenversuch](sensory_model/cerebellum_test.md).
Je Kopienvariante und Welt folgen 48 Erfahrungen. Nur die 4.096
Kontakte zum Lampenfeld dürfen weiterlernen. Gegenhemmung,
Kanalsperre und Membranzeit variieren erst beim Abruf auf separaten
Kopien mit festgehaltenen Gewichten. Das prüft Abruf und Transfer.
[Fortlaufendes Lernen](SENSORY_LANGZEITFORSCHUNG_GOAL.md) ist eine eigene Untersuchung.

Je Serie gab es 78.336 Einzelprüfungen einschließlich der Kontrolle
und beider Welten. Die [Gegenrechnung](sensory_model/coupled_audit.py)
bestätigte je Serie alle 170 Ergebniszähler sowie die Übertragung
jedes Motor- und Kopieimpulses und alle 4.608 Rückmeldungen während
des Lernens. Der erste Start der Hauptserie ließ sich mit einem
separaten Build vollständig reproduzieren. Der Hauptlauf dauerte
lokal 163 Sekunden mit 16 parallelen Prozessen, die Zusatzprobe 155
Sekunden mit zwölf, jeweils einschließlich Kompression. Die summierten
64-ms-Fenster aller Trainings- und Prüfkopien entsprechen je Serie
rund 91 Minuten simulierter Zeit. Kein einzelnes Netz lief so lange.

| Daten | Impulsprotokolle | Zähler und Kontraste |
|---|---|---|
| Bekannte Frage | [Archiv](sensory_model/results/coupled.jsonl.xz) | [Auswertung](sensory_model/results/coupled-estimates.json.gz) |
| Neue Frageansicht | [Archiv](sensory_model/results/coupled-transfer.jsonl.xz) | [Auswertung](sensory_model/results/coupled-transfer-estimates.json.gz) |
| Vergleich der Serien | [Auslese](sensory_model/coupled_transfer.py) | [Ergebnis](sensory_model/results/coupled-comparison.json.gz) |

Die Archive enthalten je Start die Prüfsumme der [Eingabe](sensory_model/coupled_inputs.py),
die Kennung des Frameworks, die Prüfsumme des ausführbaren Programms,
Zahlen der Gewichtsänderungen und ausgewählte Impulse mit Zellnummer
und Zeitpunkt. Aus `NERVA_Modell/research` mit Python und NumPy
prüfen oder neu simulieren.

```sh
python3 -m sensory_model.coupled
python3 -m sensory_model.coupled --transfer
python3 -m sensory_model.coupled_audit
python3 -m sensory_model.coupled_audit --transfer
python3 -m sensory_model.coupled_transfer
python3 -m unittest sensory_model.test_coupled_inputs sensory_model.test_coupled

CARGO_TARGET_DIR=target/coupled python3 -m sensory_model.build --offline --test
binary=target/coupled/release/examples/sensory_organization
python3 -m sensory_model.coupled --binary "$binary" --workers 16
python3 -m sensory_model.coupled --transfer --binary "$binary" --workers 12
```
