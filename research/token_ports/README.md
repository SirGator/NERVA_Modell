# Feste Tokenports in Sensory

Der gemeinsame Architekturplan für Sensory und Token hat eine eigene Nummerierung. Die Bezeichnungen aus diesem Plan ändern die früheren Versuche unter `research/intrinsic` nicht.

Sensory bindet je Symbol genau eine Eingangs- und eine davon verschiedene Ausgangszelle im bestehenden Verarbeitungskern. Die geordneten ID-Listen liegen beim Besitzer des Vokabulars. Auch NERVA Token validiert sie mit [TokenPorts aus dem Framework](https://github.com/SirGator/NERVA/blob/383506b/src/ports/tokens.rs). Die Modelle teilen keine Gewichte oder laufenden Zustände. Für den Checkout das Framework mindestens in diesem Stand neben das Modell legen.

## Lernversuche an vier Symbolen

Die [lokale Kontaktbildung](local.md) und die
[Anpassung alter Kontakte](retention.md) nutzen die gemeinsame
Bibliothek für lokales Lernen im Framework. Die
[weitere Übung](refinement.md) ändert die Stärke der neu gebildeten
Verbindungen. Wir prüfen auch die [Reihenfolge der Bilder](refinement_order.md)
und die [Regulation der Ausgangszellen](refinement-current.md).
Die [Normierung der neuen Gewichte](refinement-scale.md) erfasst auch
die Streuung der gleichen Referenz auf 60 Graphen.
Weiter geprüft wurden das [lokale Signal nach der Bildantwort](refinement-event.md),
die [Zeitpunkte der Kontaktbildung](refinement-maturation.md),
die [Stabilität bei weiterer Übung](refinement-consolidation.md)
und [unterschiedliche Trainingsbilder](refinement-variety.md).
Die [gezielten Sperren und Ersetzungen](refinement-sources.md)
trennen die Wirkung der Hemmung von der Auswahl hemmender Quellen.
Die [Spannungsmessung beim Lernen](refinement-voltage.md) prüft
das Membranpotential als Ergänzung zur lokalen Spike-Spur.
Mit der [Auswahl ergänzender Kontakte](refinement-residual.md)
gelingt die Benennung bei allen vier Zuordnungen für 716 von 960
Testbildern, gegenüber 578 bei bisheriger Auswahl auf denselben Graphen.
Eine [erneute Prüfung der hemmenden Quellen](refinement-residual-sources.md)
unter dieser Regel erreicht 776 von 960 auf weiteren Graphen. Durch
Ersatz mit ähnlich aktiven Quellen sinkt die Zahl auf im Mittel 588,5.
Die [Kombination mit neuen Übungsbildern](refinement-combination.md)
steigert die Zahl nach 32 Zyklen von 692 auf 771 bei 960 Bildern.
Die andere Quellwahl profitiert in ähnlichem Umfang vom Übungsplan.
Beim [Austausch der zuerst gebildeten Kontakte](refinement-imprint.md)
erreicht die Wiederholung vor der abwechslungsreichen Übung 830 Bilder,
die Abwechslung von Anfang an 625 von 960. Die Quelleffekte und der
übrige Graphzustand sind getrennt geprüft.
Der [Kontrollversuch mit gleichen Vorzeichen](refinement-polarity.md)
führt den Unterschied vor allem auf die Verteilung der Polaritäten
pro Empfänger zurück. Zwei gelernte Quelllisten mit der gleichen
Verteilung lösen 798 und 807 Bilder, Zufallsquellen 61.
Bei [teilweiser Berücksichtigung der mittleren Antwort](refinement-level.md)
steigt die Zahl nach früher Variation von 634 auf 777. Nach früher
Wiederholung erreicht das Verfahren zunächst 852 von 960. Die
[unabhängige Prüfung auf 40 Graphen](refinement-repeat.md)
erreicht in der ursprünglichen Reihenfolge 1.483 von 1.920,
bei neuer Reihenfolge 1.461. Bei fünf schwachen Graphen bleibt
jeweils eine bestimmte Ausgangszelle häufig stumm.
Die [Messung der ersten Antworten](refinement-probe.md) findet solche
Unterschiede schon vor Einbau der Kontakte. Mit der [späteren Antwort
des zugehörigen Eingangs](refinement-neighbor.md) gelingen auf
40 neuen Graphen 1.652 von 1.920 vollständigen Benennungen. Wird nur
das Signal zeitlich verschoben, bleiben drei. Die [Anpassung der
Gewichte mit einem Teil des mittleren Fehlers](refinement-update.md)
gewinnt auf weiteren 40 Graphen drei Bilder gegenüber 1.685 mit
unveränderter Regel. Bei [gleicher Maske und gleicher Vorgeschichte](refinement-light.md)
gewinnt das Modell durch neue Hemmung bei Helligkeit 235 insgesamt
137 vollständige Benennungen, bei 190 nur 16. An den Randstufen
160 und 255 dominieren fehlende Zielspikes bzw. aktive Konkurrenten.
Die [Reihenfolge der Helligkeiten](refinement-order-light.md)
erreicht keinen gesicherten Vorteil. Bei gleicher Bildvorgeschichte
kostet die Sperre neuer hemmender Kontakte im gewählten Modell
565 von 7.680 vollständig benannten Positionen.
Die [kurzfristige Abschwächung der visuellen Übertragung](refinement-release.md)
bringt bei 6 ms Erholungszeit 318 vollständige Positionen zusätzlich.
Das verfehlt das Kriterium von 384. Allein während der Prüfung
eingesetzt kostet sie 1.235 Positionen gegenüber der Referenz.
Die [Abschwächung an neu gebildeten Kontakten](refinement-formed.md)
erreicht mit 8 ms Erholung 5.013 vollständige Positionen gegenüber
5.041 bei statischer Übertragung. Die Sperre der neuen Hemmung
kostet auf demselben Netz 473 Positionen.
[Belichtung und visuelle synaptische Abschwächung](refinement-exposure.md)
erreichen zusammen 6.587 von 7.680 vollständigen Positionen. Mit
Belichtungsregel allein sind es 5.456, ohne beide 5.169. Die
Belichtungsregel ist Teil der Sensorvorverarbeitung.
Beim [Eingriff in die kombinierte Variante](refinement-assembly.md)
auf 40 weiteren Graphen sinkt der Wert von 6.292 auf 5.642 ohne
die neu gebildete Hemmung, auf null ohne die neuen erregenden
Kontakte. Bei später Belichtung sind es 6.420. Die durchgängige
Kombination verfehlt den Schutz der mittleren Helligkeiten gegenüber
der statischen Referenz.
Bei der [lokalen Wahl des Vergleichspartners](refinement-partner.md)
stimmen 632 von 640 Entscheidungen mit dem anatomisch vorgegebenen
Nachbarn überein. Die zusätzliche lokale Stärkeschätzung verfehlt
das Ziel mit 5.480 gegenüber 6.414 vollständigen Positionen.
Die [Kalibrierung auf einen Spike](refinement-scale-choice.md)
verbessert die lokale Regel auf weiteren Graphen von 5.523 auf
6.004. Die Vorgabe erreicht dort 6.550.
Bei der [Wahl nach einfacher Kovarianz](refinement-partner-current.md)
stimmen auf 40 neuen Graphen alle 640 Partner mit der Anatomie
überein. Das Verfahren erreicht 6.196 von 7.680 Positionen. Die
zusätzliche Gewichtung mit der Kontaktstärke ändert keine Auswahl.
Bei [stummem Zeichenkontakt ab dem ersten Reiz](refinement-bridge.md)
wählt die lokale Regel 13 von 640 geplanten Partnern. Keine
der 7.680 Positionen gelingt vollständig. Mit vorgegebener
Zuordnung gelingen bei gleicher Unterbrechung 6.198.
Bei [Erkundung und Rückmeldung eigener Ausgaben](refinement-echo.md)
entstehen alle 160 fehlenden direkten Zeichenverbindungen. 6.474
von 7.680 Bildpositionen gelingen vollständig. Mit verschobener
Rückmeldung gelingen 6.626 in der vorhergesagten Gegenrichtung.
Bei [ungerichteter Anregung im Inneren](refinement-explore.md)
entstehen je nach Häufigkeit bis zu 63 von 80 richtigen Kontakten.
Bei 1/32 sind alle 62 gebildeten Kontakte richtig und schwächer als 0,25.
Bei [128 Beobachtungen und einem starken inneren Zufluss](refinement-gain.md)
finden 19 von 20 Netzen alle vier Partner ohne vorgegebenen Ausgang.
Eine korrelationsabhängige Stärke hebt 44 richtige Verbindungen über 0,25.
Im [Bildtest nach der Erkundung](refinement-transfer.md) entstehen
158 von 160 richtigen Zeichenverbindungen. Die Hauptbedingung löst
5.185 von 7.680 Bildpositionen und verfehlt das Ziel.
Der [getrennte Tausch von Kontakten und Zuständen](refinement-density.md)
zeigt bei 1/32 einen Gewinn von 1.065 Lösungen auf 23 der 40 Graphen.
Die geforderte Zahl von 26 Siegen wird verfehlt.
Bei [256 Erkundungen mit anschließender Partnerwahl](refinement-circuit.md)
entstehen 160 von 160 Zeichenverbindungen. Die lokale Wahl
erregender Bildquellen trägt den Hauptteil der 6.263 Lösungen.
Der Beispielcode verwendet das Framework ab
[8d7df97](https://github.com/SirGator/NERVA/commit/8d7df97).

## Schnittstellen

* `Model::bind_token_ports` prüft Existenz, Region, gleiche Breite und Eindeutigkeit. Die visuelle Netzhaut, Motorik und Aktionskopien bleiben erhalten.
* `schedule_token` plant einen einzelnen positiven Reiz relativ zum Beginn der nächsten Beobachtung. Die Ereigniswarteschlange des Modells ordnet ihn zusammen mit den anderen Eingaben ein. Ein kürzerer Simulationsabschnitt lässt spätere Ereignisse anhängig.
* `token_activities` liest die Spike-Spuren der Ausgangszellen zum **Ende des Beobachtungsfensters**. Zwischen letztem Ereignis und Fensterende kann die Spur weiter abfallen. Ein erster Test hat hier eine Abweichung von rund 0,00068 gefunden. Die Messzeit ist jetzt unabhängig vom letzten Ereignis. Wiederholte Beobachtung ändert den Zustand nicht.

Ein Checkpoint enthält die anhängigen Ereignisse und den Graphen. Beim Laden sind dieselben Portlisten in derselben Vokabularreihenfolge erneut zu binden. Das Speicherformat bleibt kompatibel. Ein bestandenes Portexperiment zeigt noch keine gelernte Assoziation.

## Reproduktion

```sh
cd Modell
cargo test --locked --release --test token_ports
```

Drei Tests mit synthetischen 8×8-Bildern prüfen Fehler ohne Nebeneffekte, gemeinsame Zeitachse mit zwei Symbolen und identische Fortsetzung nach einem Checkpoint. Es ist keine virtuelle Maschine erforderlich.

## Erste Zuordnung zwischen Bild und Symbol

Der [vorab festgelegte Versuch](protocol.md) verwendet vier feste Portzellen im bereits existierenden Sensory-Kern. Wir lernen zwei entgegengesetzte Wörterbücher in getrennten Kopien desselben Ausgangsgraphen. Eine Bildantwort zählt als erfolgreiche Umkehr, wenn unter beiden Wörterbüchern jeweils das richtige Neuron strikt gewinnt. Das Netz sieht zur Prüfung ausschließlich ein Bild. Zehn Graphen mit je 24 neuen Bildern ergeben 240 solche Vergleiche. Die Bilder eines Graphen sind keine unabhängigen Wiederholungen des Trainings.

| Bedingung | Neue Synapsen gesamt | Richtiger Ausgang /480 | Beide Ausgänge still /480 | Richtige Umkehr am Ausgang /240 | Richtige Umkehr am Eingang /240 |
|---|---:|---:|---:|---:|---:|
| Unverändert | 0 | 8 | 464 | 0 | 0 |
| Bild gefolgt von zugehörigem Symbol | 156 | 191 | 264 | 57 | 55 |
| Zufällige Quellen bei gleichen Empfängern | 156 | 68 | 359 | 3 | 8 |
| Je Bild abwechselnd beide Symbole | 76 | 85 | 300 | 0 | 0 |
| Bild allein im Training | 0 | 8 | 464 | 0 | 0 |

**Das Kriterium ist verfehlt.** Es waren mindestens 168 richtige Umkehrungen und ein Vorteil vor der Zufallskontrolle auf acht Graphen verlangt. An beiden Ports gab es nur auf fünf Graphen einen Vorteil. H110 und H111 des gemeinsamen Plans bleiben offen.

Eine nachträgliche Aufteilung liefert eine Spur für den nächsten Versuch. Bei 192 Einzelabfragen hatte das erwartete Ausgangsneuron keine einzige neue Verbindung. Es gewann dabei nie. Mit vier neuen Kontakten gewann es in 165 von ebenfalls 192 Fällen. Die Kontakthäufigkeit hängt von der anfänglichen Lage und Erregbarkeit ab. Diese Aufteilung isoliert ihre kausale Wirkung noch nicht.

Der Aufruf des kompilierten Programms dauerte 6,54 s mit 11.760 KiB Spitzen-RSS auf einem CPU-Kern. Es gab 960 unabhängige Trainingsepisoden aus einem gemeinsamen Ausgangszustand pro Seed und insgesamt 2.400 Bildantworten einschließlich Kontrollen. Die Zufallskontrolle übernimmt die Empfänger der gelernten Version. Sie erhält damit auch die Information, welche Zellen überhaupt neue Kontakte bekommen.

```sh
cd Modell
cargo build --locked --release --example token_binding
target/release/examples/token_binding > /tmp/answers.tsv 2> /tmp/edges.tsv
cmp /tmp/answers.tsv ../research/token_ports/results.tsv
cmp /tmp/edges.tsv ../research/token_ports/edges.tsv
python3 -B ../research/token_ports/audit.py
```

[Quellcode](../../Modell/examples/token_binding.rs) · [Antworten](results.tsv) · [Zell-IDs und alle Wachstumsrunden](edges.tsv) · [Unabhängige Auszählung](audit.py). Benötigt [NERVA 0303d90](https://github.com/SirGator/NERVA/commit/0303d90) oder einen kompatiblen Folgestand.

## Einfluss der Lage und Übertragungsstärke

Mit [zwei anatomischen Kriterien](placement-protocol.md) kommen auf zehn **neuen** Graphen **155 von 240** richtige Umkehrungen zustande. Die Referenz erreicht dort **27 von 240**. Der Vorsprung beträgt 53,3 Prozentpunkte. Alle zehn Graphen schlagen die Kontrolle mit zufälligen Quellen. Das Kriterium von 168 Umkehrungen am Ausgang bleibt verfehlt. An den Eingängen gelingt die Umkehr 185-mal und erfüllt dort alle drei Kriterien. Die reaktivierten Eingangszellen und die getrennten Ausgangszellen sind unterschiedlich zuverlässig.

| Entwicklungsgraphen | Zahl neuer Kanten | Richtige Umkehr am Ausgang /240 | Beide Ausgänge still /480 |
|---|---:|---:|---:|
| Erste geeignete Kanten | 156 | 57 | 264 |
| Viele erreichbare visuell innervierte Nachbarn | 238 | 44 | 256 |
| Vorhandene Portkante mit Gewicht ≥0,25 | 208 | 123 | 149 |
| Beide Kriterien | 293 | 136 | 85 |

Die reine Nachbarschaftswahl verschlechtert das Ergebnis. Die stärkere Portkante wirkt sich in beiden Gruppen günstig aus. Die Zahl neuer Kontakte verändert sich mit, daher schätzt der Versuch den Gesamteffekt der Platzierung. Im gemeinsamen Modell braucht die Zuordnung keine bildspezifische Portwahl.

| Neue Graphen, beide Kriterien | Richtige Umkehr am Ausgang /240 | Richtige Einzelantworten /480 | Stille /480 |
|---|---:|---:|---:|
| Gepaart | 155 | 390 | 66 |
| Zufällige Quellen, gleiche 310 neue Kanten nach Empfänger und Runde | 0 | 111 | 263 |
| Abwechselnd beide Symbole | 0 | 104 | 270 |
| Nur Bild | 0 | 22 | 436 |
| Keine Entwicklung | 0 | 22 | 436 |

Das gemeinsame Kriterium verbessert die Aktivität erheblich. Es bleiben 24 Einzelabfragen ohne neue Synapse am erwarteten Ausgang. Selbst bei vier neuen Synapsen sind nur 390 von 456 Antworten richtig. Die separat gewählte Mindeststärke der Portkante beeinflusst, ob beim Hören ein Ausgang mit aktiv wird. Als Nächstes lohnt die Prüfung einer längeren und gleichmäßiger verteilten **sensorischen Erfahrung** bei unverändertem Modell.

Die drei neuen Entwicklungs- und zwei Bestätigungsläufe dauerten summiert 29,51 s bei höchstens 17.852 KiB RSS je CPU-Prozess. Die wiederholte Ausgangsbedingung auf den Entwicklungsgraphen reproduzierte beide alten Tabellen bytegenau. [Neue Daten](placement) · [Auswahl und Prüfung](placement.py)

```sh
python3 -B research/token_ports/placement.py
python3 -B research/token_ports/placement.py --run /tmp/new-placement
```

## Bestätigung der Bild-Symbol-Assoziation

**474 von 480 richtigen Umkehrungen am Ausgang** auf 20 neuen Graphen. Dafür muss bei demselben Testbild in beiden getrennt gelernten Wörterbüchern die jeweils richtige der beiden Ausgangszellen strikter Sieger sein. Bei zufällig gewählten Quellen gelingt das 33-mal. Das gewählte Verfahren liegt auf allen 20 Graphen vor dieser Kontrolle und erfüllt die [vorab gesetzten Kriterien](exposure-protocol.md). 18 der 20 Graphen lösen alle 24 Bildpaare. Die beiden übrigen lösen 22 und 20.

| Dauer Bild | Symbolimpulse | Bis zu 4 Kontakte | Bis zu 8 Kontakte |
|---|---:|---:|---:|
| 24 ms | 6 | 136 | 186 |
| 24 ms | 9 | 163 | 223 |
| 48 ms | 6 | 136 | 174 |
| 48 ms | 9 | 171 | **225** |

Die Tabelle zeigt richtige Umkehrungen von 240 auf den zehn Entwicklungsgraphen. Mehr mögliche Kontakte helfen in allen vier Vergleichen. Die längere Bildphase bringt bei neun Impulsen und acht Kontakten nur zwei zusätzliche Fälle. Die längere Symbolphase erhöht auch die Zahl der Impulse. Ihre beiden Wirkungen lassen sich hier nicht trennen.

| Neue Graphen 15021–15040 | Neue Kanten | Richtige Umkehr /480 | Richtige Einzelantworten /960 | Stille /960 |
|---|---:|---:|---:|---:|
| Bisherige Referenz mit anatomischer Portwahl | 606 | 348 | 816 | 138 |
| Gewählte Variante 48 ms, 9 Impulse, 8 Kontakte | 1.066 | **474** | **954** | **6** |
| Gleiche Empfänger je Runde, zufällige Quellen | 1.066 | 33 | 345 | 309 |
| Abwechselnd beide Symbole | 332 | 0 | 260 | 428 |
| Bild allein im Training | 20 | 0 | 24 | 912 |
| Unverändert | 0 | 0 | 16 | 928 |

Mit der gewählten Variante sind auch an den **Eingängen** 469 Umkehrungen richtig. Die sechs Fehler der Ausgänge sind stille Antworten. Gegenüber der vorherigen Konfiguration steigt der Anteil korrekter Umkehrungen um 26,25 Prozentpunkte. Auf diesen neuen Seeds übertrifft auch die frühere Referenz mit 348 Umkehrungen die Schwelle 336. Ihre frühere Unterschreitung bleibt dokumentiert. Die Gruppierung nach Netzwerkstart ist für eine Einschätzung der Unsicherheit wichtig.

Der lokale Zusammenhang zwischen Bild und folgendem Symbol reicht in diesem Aufbau für das spätere Feuern separater Ausgangszellen. Die Kontakte sind bleibend, die einzelnen Episoden starten aus Ruhe und die Netze für die beiden Wörterbücher sind getrennt. Dies prüft eine eng begrenzte Form von H111 des gemeinsamen Plans. Neue Bildklassen, längere Ereignisfolgen, Umlernen, freie Sprache und ein allgemeiner Vorteil der Regel in NERVA Token bleiben offen. Die Anzahl unterschiedlicher Trainingsbilder, die Paare und die Beobachtungszeit im Test sind unverändert. Das Simulationsbudget pro Paarung steigt von 59 auf 98 ms. Die Laufzeit aller neun zusätzlichen Messungen auf einem CPU-Kern betrug zusammen 79,59 s bei höchstens 20.084 KiB RSS.

[Entwicklung](exposure/development) · [Bestätigung](exposure/exposure) · [Auswahl und Prüfung](exposure.py)

```sh
python3 -B research/token_ports/exposure.py
python3 -B research/token_ports/exposure.py --run /tmp/new-exposure
```

## Mathematische Kontrolle der einzelnen Kontakte

Wir prüfen die [in Lean hergeleitete Identität](https://github.com/SirGator/NERVA_Math/blob/f0e67fa/src/NERVA/Development/PairedEvidence.lean) auf den 20 Bestätigungsgraphen mit der gewählten Reizdauer. Für jede der acht unterschiedlichen Präsentationen eines Graphen lesen wir die frühe Spur einer Quelle als \(x_i\). Aus diesem Zustand verzweigt das Modell in die zwei möglichen Symbolreize. Die gemessene Differenz der späteren Empfängerspuren ist \(d_i\). Das Vorzeichen bleibt erhalten.

Die beiden festen Zuordnungen wiederholen ihre jeweils acht Präsentationen zweimal. Die neutrale Zuordnung enthält beide Antworten einmal pro Bild. Ihre zentrierten Produktsummen seien \(P,R,B\). Dann gilt

\[
P-B = B-R = \sum_{i=1}^{8}(x_i-\bar x)d_i.
\]

Eine bildunabhängige Antwortdifferenz liefert rechts null. Auch die neutrale Summe kann eine positive Kovarianz aufweisen, wenn das Bild selbst den Empfänger beeinflusst. Das erklärt, warum unter abwechselnden Symbolen Kontakte entstehen können. Die Gleichung garantiert keinen bestimmten Gewinner am Ausgang.

Der [passive Framework-Zugriff](https://github.com/SirGator/NERVA/commit/74895b0) liefert die Produktsummen vor der Rangfolge. Ein getrennter Durchgang berechnet die rechte Seite aus den Spike-Spuren. Die größte absolute Differenz der beiden Identitäten beträgt **7,11 × 10⁻¹⁵** über alle **1.715 Kandidaten**. 547 erreichen die Schwelle nur unter der ersten Zuordnung, 591 nur unter der umgekehrten und 577 unter keiner. Nach Rangfolge und Kontaktgrenze reproduziert die unabhängige Auszählung die Quellen aller 517 und 549 gebildeten Kontakte sowie 166 des neutralen Durchgangs. Die zweite neutrale Wiederholung aus der vollständigen Tabelle wird hier nicht nochmals gezählt.

Der zusätzliche CPU-Lauf dauerte 2,81 s bei 11.976 KiB Spitzen-RSS. Die formale Herleitung gilt in reeller Arithmetik. Die numerische Übereinstimmung betrifft diese Beobachtungen und setzt identische frühe Zustände voraus.

[Messdaten](evidence.tsv) · [Prüfung der Rangfolge](evidence.py) · [Gegenüberstellung der beiden Zweige](../../Modell/examples/token_binding/evidence.rs)

```sh
cd Modell
cargo run --locked --release --example token_binding -- --evidence > /tmp/paired.tsv
python3 -B ../research/token_ports/evidence.py /tmp/paired.tsv
```

## Alle Lern- und Testbilder ohne Zurücksetzen

Auf 20 neuen Graphen gelingen **449 von 480 Umkehrungen** direkt nacheinander. Jede Umkehrung verlangt zum selben Bild unter zwei getrennt gelernten Wörterbüchern jeweils das richtige Ausgangsneuron. Das sind 928 von 960 richtigen Einzelentscheidungen. Die Bestätigung erfüllt die [vorgegebenen Kriterien](continuous-protocol.md). Bei Wiederholung der Seite gelingen 238 von 240 Umkehrungen, bei einem Wechsel 211 von 240. Der nächste Engpass betrifft vor allem die Reaktion auf Veränderungen.

Je Graph, Wörterbuch und Bedingung läuft das Modell von der ersten Aufnahme bis zur letzten Antwort durch. Es verarbeitet 16 Bild-Symbol-Folgen, bildet einmal die ausgewählten Kontakte und verarbeitet anschließend 24 bisher ungesehene Bilder. Die Kontrollbedingungen ändern die Kopplung der Symbole oder die Auswahl der Kontakte. Die Uhr läuft über 2.768 ms simulierte Zeit je Durchgang ohne zusätzlichen Leerraum. Die Statistikerfassung berücksichtigt jeweils die Spur nach dem Bild und die Spur nach der Symbolphase. Die Eingrenzung dieses Messfensters setzt keinen Zustand des Netzwerks zurück.

| Bedingung | Strikte Umkehr /480 | Zusätzlich neues Feuern /480 | Abstand über 0,01 /480 | Kein Ausgangsspike /960 |
|---|---:|---:|---:|---:|
| Bild und Symbol gekoppelt | **449** | **447** | **449** | 7 |
| Gleiche Symbole, unveränderter Graph | 103 | 0 | 0 | 858 |
| Quellen zufällig, gleiche Zielzellen und Anzahl | 62 | 58 | 61 | 53 |
| Beide Symbole je Bild gleich oft | 102 | 77 | 94 | 87 |
| Ohne Symbolreiz | 0 | 0 | 0 | 732 |

Die letzten drei Spalten sind nachträgliche Kontrollen. Eine noch so kleine Restspur kann eine strikte Rangfolge erzeugen, selbst wenn während des Bildes keine der beiden Zellen feuert. In der zweiten Spalte für Umkehrungen muss der korrekte Gewinner auch während des Bildes neu feuern. In der dritten muss seine Spur in beiden Wörterbüchern um mehr als 0,01 über der anderen liegen. Am Eingang gelingen mit gekoppelten Reizen 418 Umkehrungen. Der getrennte Vergleich über die reine Anzahl neuer Ausgangsspikes ergibt 234 richtige Umkehrungen bei Wiederholung und 218 bei Wechsel.

### Was die Pausen verändern

Auf den zehn Entwicklungsgraphen prüften wir alle neun Kombinationen. Die Werte sind Umkehrungen von 240.

| Pause beim Lernen | Test ohne Pause | Test mit 50 ms Pause | Test mit 200 ms Pause |
|---|---:|---:|---:|
| Keine | 216 | 236 | 237 |
| 50 ms | 218 | 236 | 237 |
| 200 ms | 218 | 236 | 237 |

Ohne Pause erreicht das Modell genau die geforderte Untergrenze von 216. Deshalb wurde nach dem vorab definierten Zeitkriterium nur dieser Betrieb auf 20 neuen Graphen mit vertauschten Bildseiten bestätigt. Die längeren Pausen in der Tabelle sind explorativ. Ein direkter Vergleich der Bestätigungsquote mit den früheren 474 von 480 aus Ruhe enthält auch andere Ausgangsgraphen. Dies sind weiterhin zwei vereinfachte Bildklassen und zwei Symbole. Die übrigen Lernregeln sind zur Isolation des Kontaktschritts deaktiviert.

Die zehn CPU-Läufe benötigen zusammen 109,14 Prozesslaufsekunden bei höchstens 19.448 KiB Spitzen-RSS pro Prozess. Der isolierte Vorversuch ohne Pause reproduziert die beiden Tabellen für denselben Lauf. Die frühere Auswertung aus Ruhe für 48 ms, neun Impulse und acht Kontakte ist nach der Umstellung bytegenau reproduziert.

[Implementierung](../../Modell/examples/token_binding/continuous.rs) · [Tabellen einschließlich Zeitpunkten](continuous) · [Prüfung](continuous.py)

~~~bash
python3 -B research/token_ports/continuous.py
python3 -B research/token_ports/continuous.py --run /tmp/new-continuous --jobs 4
~~~

## Wie viele überlappende Bilder lassen sich unterscheiden?

Die [vorab festgelegte Prüfung](four-protocol.md) mit vier statt zwei Zeichen scheitert an der geforderten Zuverlässigkeit. Der Anteil vollständiger Zuordnungen auf zwanzig neuen Graphen beträgt **82 von 960 Bildern (8,54 %)**. Die Schwelle lag bei 70 %. Jedes der vier Ausgangsneuronen musste für dasselbe Bild unter der jeweils zugehörigen Lernerfahrung gewinnen und neu feuern. Die stärkste Kontrolle schafft ein vollständiges Bild.

Auf den zehn Entwicklungsgraphen gewannen acht Wachstumsrunden mit 50 ms Pause vor jedem Testbild. Bei 0 und 50 ms Pause waren es mit acht Runden 34 und 50 vollständige Bilder von 480, mit 16 Runden 31 und 46. Alle 30 Graphen lieferten die vier nötigen anatomischen Portpaare.

| Bedingung der Bestätigung | Neue Kontakte insgesamt | Einzelne aktive Treffer / 3.840 | Vier Maxima / 960 | Vier aktive Treffer / 960 |
|---|---:|---:|---:|---:|
| Gekoppelte Erfahrung | 4.342 | 2.150 | 83 | 82 |
| Zufällige Quellen, gleiche Ziele | 4.342 | 1.004 | 0 | 0 |
| Gleiche Erfahrung ohne Wachstum | 0 | 50 | 87 | 0 |
| Alle Beschriftungen pro Lernbild | 3.677 | 908 | 3 | 1 |

Bei den 1.685 fehlenden strikten Einzelmaxima der gekoppelten Variante entfallen 1.637 auf die beiden überlappenden Hälften, 43 auf die gegenüberliegende und fünf auf Gleichstand. Weitere fünf Maxima hatten keinen neuen Spike. Auf Einzelebene erkennt das Netz häufiger die richtige Klasse als unter allen Kontrollen. Bei einem Wechsel des Bildes sind 65/720, bei einer Wiederholung 17/240 vollständige Zuordnungen richtig. Je Graph gelingen zwischen null und zehn der 48 Bilder.

Eine reine Spurentscheidung würde die Kontrollgruppe ohne Wachstum mit 87/960 sogar über die gekoppelte Variante setzen. In allen vier Armen der Bestätigung zusammen blieben bei 4.424 Bildern alle Ausgänge still. Dabei änderte sich kein Gewinner. Bei allen 5.605 Überholvorgängen mit vorherigem Rückstand feuerte der neue Gewinner. Bei 50 ms Zeitkonstante und gleich langem Fenster liegt der frische Spurenanteil mit n Spikes zwischen n/e und n. Die größte numerische Grenzüberschreitung lag bei 1,02 · 10⁻⁷. Die [Lean-Rechnung](https://github.com/SirGator/NERVA_Math/blob/main/src/NERVA/Dynamics/SpikeDecision.lean) betrachtet dieselbe Beobachtung unter exakter reeller Arithmetik.

Fünf CPU-Läufe benötigen zusammen 300,68 s und maximal 24.744 KiB RSS je Prozess. Die vier Verschiebungen auf einem Graphen teilen sich denselben Startzustand. Die 3.840 Einzelentscheidungen sind deshalb keine unabhängigen Wiederholungen.

[Code](../../Modell/examples/token_binding/four.rs) · [Tabellen](four) · [Prüfung](four.py)

~~~bash
python3 -B research/token_ports/four.py
python3 -B research/token_ports/four.py --run /tmp/new-four --jobs 4
~~~

## Einfluss der Reichweite neuer Kontakte

Der [Radiusversuch](radius-protocol.md) zeigt eine Verlagerung der Fehler. Mit dem größeren Radius gelingen auf den zwanzig neuen Graphen **mehr Bilder unter allen vier Zuordnungen**. Zugleich scheitern mehr Bilder in jeder einzelnen Zuordnung. Beide Beobachtungen gehören zusammen.

| Radius und Budget | Kontakte | Einzelne aktive Treffer / 3.840 | 0 von 4 | 1 von 4 | 2 von 4 | 3 von 4 | 4 von 4 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0,25 Referenz | 4.328 | 2.260 | 32 | 164 | 315 | 330 | 119 |
| 1,0 gleiche Empfänger je Runde | 4.328 | 2.313 | 80 | 170 | 228 | 241 | 241 |
| 1,0 bis zu acht pro Empfänger | 5.120 | 2.224 | 166 | 152 | 165 | 166 | 311 |

Bei identischer Kontaktzahl pro Empfänger gewinnt der größere Radius auf 19 von 20 Graphen und verbessert die vollständigen Bilder um 12,71 Prozentpunkte. Mit zusätzlichen Kontakten sind es 20 von 20 und 20,00 Punkte. Damit erfüllen beide die Kriterien für einen Radius-Effekt. Die Gesamtanforderung von 70 % bleibt verfehlt. Der einzelne aktive Treffer wird im offenen Fall sogar etwas seltener. Die größere Übereinstimmung der vier Durchläufe kann richtige und falsche Entscheidungen gleichermaßen betreffen. Von den 1.616 fehlenden strikten Maxima im offenen Fall sind 1.603 Verwechslungen mit überlappenden Hälften. Die stärkste Kontrolle erreicht zwei vollständige Bilder.

Die zehn Entwicklungsgraphen erreichten bei den Radien 0,25 / 0,375 / 0,5 / 1,0 in der Reihenfolge **50 / 74 / 63 / 102** vollständige Bilder bei gleichen Empfängern und **50 / 77 / 70 / 129** bei offenem Budget. In den neun neuen Läufen betrug die Summe der Laufzeiten 572,77 s, die größte Prozess-RSS 30.764 KiB. Der vorhandene Entwicklungswert bei 0,25 wird wiederverwendet.

Die Konsistenzprüfung fand vier nahezu gleiche Maxima in der Entwicklung und eines in der Bestätigung, bei denen Rundung einen stillen Gleichstand auflöste, erzeugte oder die Reihenfolge wechselte. Sie zählt diese Fälle separat, wenn vor und nach dem Bild weniger als 0,000002 zwischen den höchsten Spuren liegen. Das ursprüngliche strikte Trefferkriterium mit neuem Spike bleibt unverändert. Alle Texteingaben sind künstliche Symbole, die Bilder laufen ausschließlich im Speicher.

[Messungen](radius) · [Prüfung](radius.py)

~~~bash
python3 -B research/token_ports/radius.py
python3 -B research/token_ports/radius.py --run /tmp/new-radius --jobs 4
~~~

## Viele schwächere Verbindungen

Von den 15 [vorab gewählten Einstellungen](strength-protocol.md) erzielte ein Budget von 32 neuen Synapsen pro Port mit Anfangsgewicht 0,046875 den höchsten Entwicklungswert. Für die Auswahl zählte die Zahl der vollständig gelösten Bilder abzüglich der Zahl der Bilder, die unter allen Zuordnungen scheiterten.

| Runden | Summe 0,5 | Summe 0,75 | Summe 1 | Summe 1,5 | Summe 2 |
|---|---:|---:|---:|---:|---:|
| 8 | −153 | 7 | 95 | 98 | 39 |
| 16 | −178 | 16 | 83 | 106 | 15 |
| 32 | −190 | 14 | 84 | **125** | −27 |

Die ausgewählte Konfiguration übertrifft auf 19 von 20 neuen Graphen die Ausgangseinstellung mit acht Kontakten und Gewicht 0,25. Die Differenz von 175 Punkten bei 960 Bildern und 355 zusätzlichen richtigen Einzelentscheidungen erfüllt alle drei Verbesserungskriterien. Beide Faktoren haben sich gegenüber dem Ausgangspunkt geändert. Die Ergebnisse für die einzelnen Gewichtssummen aus der Entwicklung sind explorativ.

| Bestätigung | Kontakte | Aktive Einzelentscheidungen / 3.840 | 0 von 4 | 1 | 2 | 3 | 4 von 4 | Punkte |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 8 mit 0,25 | 5.120 | 2.128 | 151 | 179 | 184 | 203 | 243 | 92 |
| 32 mit 0,046875 | 20.480 | 2.483 | 84 | 148 | 200 | 177 | 351 | 267 |

Mit 32 Kontakten blieben bei einem von 3.840 Bildern alle vier Ausgänge still, gegenüber null in der Referenz. 1.346 der 1.357 fehlenden Einzelmaxima verwechselten überlappende Bildteile. Die drei Kontrollen erzielten jeweils null vollständige Viererentscheidungen. Mit **351/960** liegt die Zuordnung weiter unter der Schwelle von 70 %. Die Summe der Laufzeiten der 16 neuen Prozesse betrug 996,72 s bei bis zu 32.440 KiB RSS je Prozess. Die Referenz aus der Entwicklung bei Radius 1,0 und acht Runden geht unverändert in den Vergleich ein.

[Messungen](strength) · [Prüfung](strength.py)

~~~bash
python3 -B research/token_ports/strength.py
python3 -B research/token_ports/strength.py --run /tmp/new-strength --jobs 4
~~~

## Frühe Ausgaben auf derselben Trajektorie

Die [neue Beobachtung innerhalb eines Bildes](../../Modell/src/model.rs)
verfolgt die vier Ausgabeneuronen alle 5 ms, bevor die späteren Ereignisse
eintreffen. Die Kontaktlisten und alle Endwerte der zehn Entwicklungsgraphen
stimmen mit dem archivierten Stärkeversuch überein. Nach dem
[Protokoll](timing-protocol.md) gewinnt unter den festen Zeiten die bisherige
Ablesung bei 50 ms mit 155 von 480 vollständigen Antworten. Eine adaptive
Ablesung ab einem Vorsprung von 0,25 unter den aktuellen Ausgangsspuren
erreicht dort 182 von 480.

| 20 neue Graphen | Zeit im Modell | Einzelne Treffer / 3.840 | 0 von 4 | 4 von 4 | Punkte |
|---|---:|---:|---:|---:|---:|
| Fest | 50 ms | 2.553 | 86 | 386 | 300 |
| Adaptiv | 29,23 ms | 2.600 | 74 | 398 | 324 |

Auf 2.946 von 3.840 Bildern lag die adaptive Entscheidung vor dem Ende
des Reizes. Die Simulation verarbeitete in allen Fällen das gesamte Bild.
Die frühere Ausgabe spart in diesem Aufbau keine Rechenzeit ein.
Der kleine Gewinn von 24 Punkten mit Vorsprung auf 10 der 20 Graphen
verfehlt beide vorab festgelegten Anforderungen von 96 Punkten und
15 Graphen. Auch 398 von 960 vollständigen Treffern liegen weiter unter
dem Ziel von 70 %. Keine der drei Kontrollen erzielte bei der Bestätigung
einen vollständigen Treffer. Der Prozess brauchte für die Auswahl 50,00 s
und für die Bestätigung 102,37 s bei höchstens 16.608 KiB RSS.

[Messungen](timing) · [Prüfung](timing.py)

~~~bash
python3 -B research/token_ports/timing.py
python3 -B research/token_ports/timing.py --run /tmp/new-timing
~~~

## Der Einfluss der Lücken im Lernbild

Die vorab gewählte Variante mit vier verteilten Lücken und 50 ms
Zusatzpause hat die Zahl vollständiger Fehler bei 960 Bildern von
110 auf 34 verringert. Die Zahl der vollständig richtigen Bilder
stieg dabei nur von 387 auf 388. Der [Versuch](appearance-protocol.md)
trennt die Wirkung der Lernreize und der Pausen bei unverändertem
Test auf vier Zuordnungen.

| Lernbild | Punkte ohne Pause | Mit 50 ms | Mit 200 ms |
|---|---:|---:|---:|
| Querlinie fehlt | 125 | 83 | 92 |
| Vier verteilte Pixel fehlen | 196 | **206** | **206** |
| Volle Hälfte | 138 | 112 | 119 |
| Gedimmte volle Hälfte | 152 | 81 | 69 |

Auf den zehn Entwicklungsgraphen gaben bei gleicher Punktzahl
1.491 gegenüber 1.489 richtigen Einzelentscheidungen den Ausschlag
für die kürzere der beiden Zusatzpausen. Die Simulationszeit für
64 Lernpaare betrug 6,272 s ohne Zusatzpause, 9,422 s bei 50 ms
und 18,872 s bei 200 ms. Die wiederholte ursprüngliche Bedingung
reproduzierte alle 7.680 Beobachtungen und 160 Kontaktpläne.

| 20 neue Graphen | Einzelne Treffer / 3.840 | 0 von 4 | 4 von 4 | Punkte |
|---|---:|---:|---:|---:|
| Querlinie, 0 ms | 2.466 | 110 | 387 | 277 |
| Verteilt, 0 ms | 2.900 | 14 | 392 | 378 |
| Querlinie, 50 ms | 2.340 | 149 | 388 | 239 |
| Verteilt, 50 ms | 2.808 | 34 | 388 | 354 |

Der ausgewählte Versuch erreicht 77 zusätzliche Punkte und gewinnt auf
12 von 20 Graphen. Damit verfehlt er die geforderten 96 Punkte und
15 Graphen. Der einzeln gemessene Wechsel der Bildform ohne Pause fällt
auf dieser Stichprobe günstiger aus. Die Verbesserung konzentriert sich
auf die Vermeidung vollständiger Fehler. Keine Variante erreicht 70 %
vollständige Treffer. Die unabhängige Beschriftung erzielte je nach
Variante ein bis vier vollständige Treffer, die beiden anderen Kontrollen
jeweils null. Die 15 neuen Prozesse brauchten zusammen 1.049,36 s
bei bis zu 27.864 KiB RSS je Prozess.

[Messungen](appearance) · [Prüfung](appearance.py)

~~~bash
python3 -B research/token_ports/appearance.py
python3 -B research/token_ports/appearance.py --run /tmp/new-appearance --jobs 3
~~~

## Bringen gleichmäßiger korrelierte Signalquellen einen Vorteil?

Die gemeinsame Bildung von Synapsen im [Framework](https://github.com/SirGator/NERVA/blob/51f4526/docs/research/shared-foundation.md)
kann für die Auswahl der Signalquellen auch die Korrelation
berücksichtigen. Im [Vergleich](correlation-protocol.md) erzielte die
bisherige Kovarianz sowohl auf den zehn Entwicklungsgraphen als auch
auf den 20 neuen Graphen das beste Ergebnis der geprüften Varianten.

| Auswahl | Einzelne Treffer | 0 von 4 | 4 von 4 | Punkte |
|---|---:|---:|---:|---:|
| Kovarianz, Entwicklung | 1.446 / 1.920 | 17 | 213 / 480 | 196 |
| Korrelation, Entwicklung | 1.402 / 1.920 | 11 | 174 / 480 | 163 |
| Produkt, Entwicklung | 1.436 / 1.920 | 15 | 203 / 480 | 188 |
| Kovarianz, neue Graphen | 2.955 / 3.840 | 18 | **411 / 960** | **393** |
| Produkt, neue Graphen | 2.913 / 3.840 | 16 | 391 / 960 | 375 |

Die ausgewählte Alternative verlor 18 Punkte und 42 Einzelentscheidungen
und erreichte auf neun der 20 Graphen mehr Punkte. Kein Verfahren löste
70 % der neuen Bilder unter allen Beschriftungen. Von 885 falschen
Einzelentscheidungen der Kovarianzregel entfielen 871 auf eine
überlappende Bildhälfte und nur 14 auf die gegenüberliegende. Die
Fehler bleiben stark von der räumlichen Ähnlichkeit abhängig.

Das vorherige Ergebnis mit verteilten Lücken ohne Lernpause ließ sich
einschließlich aller Kontaktpläne reproduzieren. In jedem Vergleich
blieben die Empfänger je Runde sowie die Antworten ohne Umbau und
mit zufälligen Quellen identisch. Bei unabhängigen Beschriftungen
gelangen auf den neuen Graphen ein bzw. sechs vollständige Treffer.
Die fünf Prozesse benötigten zusammen 441,86 s bei höchstens
48.020 KiB RSS je Prozess.

[Messungen](correlation) · [Prüfung](correlation.py)

~~~bash
python3 -B research/token_ports/correlation.py
python3 -B research/token_ports/correlation.py --run /tmp/new-correlation --jobs 2
~~~

## Reizstärke und Membranzeit

Das [Protokoll](integration-protocol.md) verändert zwei elektrische
Eigenschaften der vorhandenen Zellen und Synapsen. Die ursprüngliche
Zuordnung der acht Portneuronen blieb für jeden Graphen gleich.
Eine niedrigere Reizstärke kann dazu führen, dass die Kovarianz seltener
die Grenze für neue Kontakte erreicht. Bei Stärke 1 und 20 ms entstanden
auf den Entwicklungsgraphen nur 8.683 von maximal 10.240 Kontakten.
Dort löste das Netz keines der 480 Bilder unter allen Beschriftungen.

| Stärke | 20 ms | 35 ms | 55 ms | 80 ms |
|---|---:|---:|---:|---:|
| 1 | −476 | 3 | 178 | 59 |
| 1,5 | 73 | 185 | 187 | 166 |
| 2 | 84 | 196 | 153 | 101 |

Jeder Eintrag zählt vierfach richtige Bilder abzüglich vierfach
falscher auf den zehn Entwicklungsgraphen. Die Referenz bei
Stärke 2 und 35 ms lieferte alle früheren Antworten und
Synapsenpläne erneut. Sie blieb im gesamten Raster vorne. Wie
angekündigt haben wir die beste Alternative trotzdem auf 20 neuen
Graphen bei umgekehrter Bildfolge geprüft.

| Einstellung | Vierfach richtig / 960 | Vierfach falsch | Punkte | Einzelantworten / 3.840 |
|---|---:|---:|---:|---:|
| 2 und 35 ms | 417 | 9 | 408 | 2.967 |
| 1,5 und 55 ms | 384 | 1 | 383 | 2.948 |

Die Alternative erreicht auf acht von 20 Graphen mehr Punkte.
Bei beiden Einstellungen entstanden in der Lernbedingung alle
20.480 möglichen Kontakte. Auf 873 falsche Einzelantworten der
Referenz entfallen 866 Verwechslungen mit räumlich überlappenden
Flächen. Bei der Alternative sind es 876 von 892. Ein Vergleich
ohne Umbau oder mit zufälligen Quellen liefert jeweils null
vollständige Treffer, unabhängige Beschriftungen sechs bzw. sieben.
Die Grenze von 672 Bildern bleibt unerreicht. Die 14 Prozesse
benötigten zusammen 866,41 s und maximal 47.268 KiB RSS je Prozess.

[Messungen](integration) · [Prüfung](integration.py)

~~~bash
python3 -B research/token_ports/integration.py
python3 -B research/token_ports/integration.py --run /tmp/new-integration --jobs 2
~~~

Die [Zellbeobachtung](separation.md) lokalisiert einen Verlust zwischen
den Quellen der neu gebildeten Kontakte und der tatsächlichen Ausgabe.
Unter allen vier Benennungen führt die nachträgliche Summe der neuen
Quellspikes in 835 von 960 Bildern zum richtigen Rang. Die vollständige
neuronale Entscheidung erreicht 417. Die Summe ist ausschließlich eine
Diagnose für den Signalweg.

Die [Eingriffe an bestehenden Kontakten](competition.md) verbessern
die vollständigen Antworten auf 20 anderen Graphen von 398 auf 576
von 960. Die Unterbrechung erfolgt nach dem Lernen. Sie dient als
Kontrolle für die Entwicklung lokaler Regeln.
