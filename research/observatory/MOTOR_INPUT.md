# Wie stark hängen NERVAs Motorantworten von den Bildzuflüssen ab?

**In keinem der zwölf Starts brachte die niedrigere Eingangsgrenze
zusätzliche Ausgabefenster.** Bei 64 × 64 Sensoren mit verteilten
Projektionen gaben sieben Starts unter beiden Regeln bereits in allen
72 Fenstern einen Kanal aus. Trotzdem beteiligten sich im Median nur
49 der 105 Motorzellen mit mindestens einem Impuls. Nur 22 verschiedene
Kanäle kamen in der Auswahl vor. Die Zahl aktiver Fenster allein verdeckt
diese Unterschiede.

[Versuchsplan B und D](../sensory_model/SENSORY_DIAGNOSE_PLAN.md) ·
[Archiv B](motor-input.json.gz) · [Archiv D](motor-position.json.gz) ·
[Beobachtung](motor_input.py) · [Auswertung](audit_motor_input.py) ·
[Ortsvergleich](motor_position.py) · [Tests](test_motor_input.py)

## B. Eingangsgrenze und Eigenstrom

In einer [früheren Debian-Sitzung](../SENSORY_DESKTOP_RESEARCH.md#szenenwechsel-und-motorische-erregbarkeit-nach-längerer-stille)
brachte die Eingangsgrenze 35 beim gehaltenen Abmeldedialog die
Ausgabe in 62 von 72 Fenstern zurück. Bei Grenze 50 blieb sie aus.
Die lokale Eingangsschätzung lag damals bei allen Motorzellen
zwischen 39,88 und 47,53. Zur Prüfung der Übertragbarkeit verwenden
wir hier neue Netze und ein [anderes Gastbild](../sensory_model/results/visual-frame.ppm.xz).
Nur 2.176 seiner 256.000 Pixel sind ungleich Schwarz.

### Zwei Zeitpunkte im selben Modell

Die zwölf Startwerte 32100 bis 32111 kamen in jeder der vier
Konfigurationen vor. Jeweils 1.200 Fenster von 50 ms ergeben eine
Modellminute. Die 48 Verläufe umfassen zusammen 57.600 Fenster.
Die [kortikale Konfiguration](../examples/observe/protocol.rs#L67-L135)
verwendet 256 räumlich angeordnete Kernzellen, bis zu vier anfängliche
ausgehende Kernkontakte pro Zelle, Poisson-Eingang, 105 Motorzellen,
getrennte Desktop-Auslese, Richtungs- und Tastenregulation sowie
Helligkeitsanpassung. Die automatische Regelauswahl führt bei diesem
Profil ohne Modulationsfeld zur [Paarregel](../../Modell/src/model.rs#L447-L466).
Homöostase, Gewichtslernen und Kontaktumbau blieben in der Hauptlinie aktiv.

Der reguläre Beobachter sah dasselbe Bild und erhielt im nächsten
Fenster die gerade ausgewählten Kanäle als simulierte Aktionskopie.
Es lief kein Gast. Kein Befehl veränderte die Bilder. Eine parallele
Kontrollinstanz prüfte die Identität des Ablaufs in jedem Fenster.
Nach 200 Fenstern haben wir den vollständigen Modellstand gespeichert
und in einem neuen Beobachterprozess mit derselben offenen
Aktionskopie weitergerechnet. Das ist eine technische Abweichung
vom in B vorgesehenen Durchlauf ohne Neustart. **D prüft den
ununterbrochenen Durchlauf für die zwölf Starts des Hauptvergleichs.**

Die Tabelle zeigt Mediane über zwölf Starts. Die ersten beiden
Ausgabespalten zählen die Fenster mit mindestens einem ausgewählten
Kanal seit Beginn. Alle weiteren Spalten gelten für die ganze Minute.

| Sensoren und Projektionen | Ausgabe bis 10 s / 200 | Ausgabe bis 60 s / 1.200 | Kernimpulse | Motorimpulse | Neue Kontakte | Abgebaute Kontakte |
|---|---:|---:|---:|---:|---:|---:|
| 16 × 16, lokal | 11 | 34 | 453,5 | 40,5 | 79,5 | 897 |
| 16 × 16, verteilt | 23,5 | 66,5 | 1.387,5 | 86,5 | 85 | 67 |
| 64 × 64, lokal | 200 | 1.200 | 116.311,5 | 95.968 | 404 | 869 |
| 64 × 64, verteilt | 200 | 1.192,5 | 128.563 | 23.793,5 | 1.608 | 1.264 |

### Woran die lokale Regel ansetzen kann

Bei geringer Feuerrate kann die [Motorregel](../../Modell/src/model.rs#L1104-L1152)
den negativen Eigenstrom anheben, wenn die lokale gewichtete
Eingangsschätzung die Grenze erreicht. In der Spalte **im Bereich**
zählen wir Zellen mit negativem Strom, Feuerrate unter 8 Hz und
Eingangsschätzung ab 35 bis unter 50. Bei ihnen kann nur die
niedrigere Grenze die Erholung einleiten. Die Momentaufnahme
erfasst keine späteren Übertritte. Pro Start zählen wir die Zellen
aus 105 Motorzellen und summieren die Gewichte ihrer direkten
Zuflüsse. Die Tabelle zeigt für jede Größe den Median der zwölf Starts.

| Nach 60 s | Negativer Strom | Im Bereich | Eingang unter 35 | Strukturtrieb am Maximum | Summe der Zuflussgewichte am Anfang → nach 60 s |
|---|---:|---:|---:|---:|---:|
| 16 × 16, lokal | 3,5 | 0 | 105 | 105 | 1.007,41 → 1.007,43 |
| 16 × 16, verteilt | 10,5 | 0 | 105 | 105 | 126,62 → 126,63 |
| 64 × 64, lokal | 92,5 | 2 | 64 | 42 | 1.009,06 → 1.011,91 |
| 64 × 64, verteilt | 91 | 0 | 98,5 | 94,5 | 125,73 → 127,37 |

Im Hauptvergleich fiel nach 60 Sekunden **in keinem der zwölf Netze
eine Zelle** in den angegebenen Bereich. Im Median betrug der
Eigenstrom −10. Für die Hälfte oder mehr der Zellen war der
Strukturtrieb bereits maximal. Die [Entwicklung](../../Modell/src/model.rs#L1408-L1444)
sucht neue Verbindungen zwischen Kernzellen. Der Bedarf einer
Motorzelle kann dort keinen neuen direkten Motorzufluss erzeugen.
Das schließt Veränderungen der Aktivität ihrer Quellen nicht aus.

### Vier Bedingungen auf getrennten Kopien

Nach 10 und 60 Modellsekunden haben wir für jede Kopie das VGA-Bild
oder Schwarz 72 Fenster lang gehalten. Jede Probe dauerte 3,6
Modellsekunden. In B ergeben sich 55.296 ausgewertete Prüffenster.
Die [native Probe](../examples/motor_mass.rs#L145-L321) prüft
einen Scheineingriff mit identischen Gewichten gegen den
unveränderten Zweig. Beide Antworten mussten vollständig übereinstimmen.

* **Fest** hält Gewichte und Verschaltung konstant und schaltet die
  Homöostase ab. Die neuronale Dynamik läuft weiter.
* **50** und **35** aktivieren nur die lokale motorische Homöostase
  mit der jeweiligen Eingangsgrenze und Stromobergrenze null.
* **Freigabe** setzt einmalig die negativen Motorströme auf null
  und lässt die Anpassungsregeln ausgeschaltet.

Während dieser Proben bleiben neue externe Aktionskopien aus.
Die [internen Rückverbindungen von der Motorik zum Kern](../../Modell/src/model/topology.rs#L349-L375)
bleiben erhalten. Das erlaubt mittelbare Effekte über mehrere Fenster.

| VGA nach 60 s | Fest / 72 | 50 / 72 | 35 / 72 | Freigabe / 72 | Mehr / gleich / weniger bei 35 gegenüber 50 | Andere Kanalwahl / 864 |
|---|---:|---:|---:|---:|---:|---:|
| 16 × 16, lokal | 1 | 1 | 1 | 1,5 | 0 / 12 / 0 | 0 |
| 16 × 16, verteilt | 3 | 3 | 3 | 9 | 0 / 12 / 0 | 0 |
| 64 × 64, lokal | 72 | 72 | 72 | 72 | 0 / 11 / 1 | 250 |
| **64 × 64, verteilt** | **72** | **72** | **72** | **72** | **0 / 12 / 0** | **0** |

Die ersten vier Zahlenspalten geben je Arm den Median aktiver
Fenster an. Die nächste Spalte vergleicht jeden Start mit sich
selbst. Die letzte zählt abweichende Kanalmengen einschließlich
leerer Antworten in zwölf mal 72 Paaren je Konfiguration.

* **Hauptvergleich.** Die fünf Starts unterhalb der Sättigung
  ergaben unter beiden Regeln 64, 70, 68, 68 und 70 Ausgabefenster.
  Bei Start 32106 erzeugte Grenze 35 einen zusätzlichen Motorimpuls.
  Das war der einzige abweichende Motorvektor. Die Auswahl blieb
  gleich. Die erwartete Zunahme blieb aus. Die Messung kann bei
  bereits durchgehender Ausgabe keine weitere Steigerung erfassen.
* **Niedrige Aktivität.** Mit 16 × 16 Sensoren blieben in beiden
  Profilen jeweils drei Starts unter beiden Grenzwerten vollständig
  still. Bei verteilten Projektionen verbesserte die einmalige
  Freigabe gegenüber der festen Kopie die Zahl aktiver Fenster bei
  sieben Starts. Fünf blieben gleich. Damit können sich Freigabe
  und laufende Anpassung am selben Ausgangszustand deutlich unterscheiden.
* **Frühe Probe.** Nach zehn Sekunden ergaben sich bei allen vier
  Konfigurationen nur Gleichstände der Fensterzahlen zwischen 35 und
  50. Die Kanalwahl wich bei 64 × 64 lokal in 279 Fenstern und
  verteilt in einem Fenster ab, bei 16 × 16 in keinem.
* **Schwarz.** In den festen Kopien nach 60 Sekunden gab es unter
  Schwarz bei 64 × 64 lokal acht und verteilt drei Ausgaben von je
  864. Bei 16 × 16 blieb die Auswahl leer. Über beide Messpunkte und
  alle vier Arme lagen sämtliche Ausgaben auf Schwarz im ersten
  Übergangsfenster. Eine Nachwirkung des vorherigen Reizes bleibt möglich.

## D. Ortswechsel bei gleicher Helligkeitsverteilung

Die zwölf Netze mit 64 × 64 Sensoren und verteilten Projektionen
liefen erneut eine Minute **ohne den Zwischenhalt**. Für alle zwölf
stimmten die Fensterangaben, die 720 Prüfsummen der Detailpakete,
die Prüfsummen der abschließenden Modelldateien und die Referenzproben
auf VGA und Schwarz mit B überein. Das prüft die Fortsetzung dieses
Beobachters. Die Wiederherstellung eines laufenden Gastes ist eine
[eigene Prüfung](PARTITIONS.md).

Anschließend haben wir das Bild zyklisch um 320 Pixel in der Breite
(X), 200 Pixel in der Höhe (Y) oder beides (XY) verschoben. Die
vier Positionen haben je Helligkeitsstufe dasselbe Pixelhistogramm.
In der zweiten Stufe wurde jeder Farbkanal ganzzahlig durch zwei
geteilt. Je Eingabe und Arm gab es wieder 72 Fenster pro Start.

| Eingabe | Fest / 72 | 50 / 72 | 35 / 72 | Freigabe / 72 | Motorimpulse fest | Verschiedene Ausgaben fest | Andere Kanalwahl bei 35 gegenüber 50 / 864 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Ausgangsbild | 72 | 72 | 72 | 72 | 1.318 | 46,5 | 0 |
| X | 72 | 72 | 72 | 72 | 2.547,5 | 53,5 | 300 |
| Y | 72 | 72 | 72 | 72 | 2.416 | 56 | 321 |
| XY | 72 | 72 | 72 | 72 | 2.464 | 55 | 337 |
| Ausgangsbild halb | 70 | 70 | 70 | 72 | 1.074 | 42 | 0 |
| X halb | 71 | 70 | 70 | 71,5 | 642 | 37 | 67 |
| Y halb | 71 | 71 | 71 | 72 | 638,5 | 36,5 | 80 |
| XY halb | 71 | 69,5 | 69 | 71,5 | 708,5 | 44,5 | 69 |

Bis auf die letzte Spalte sind alle Angaben Mediane der zwölf
Starts. Als verschiedene Ausgaben zählen unterschiedliche nichtleere
Kanalmengen. Eine einzelne Ausgabe kann mehrere Kanäle enthalten.

**Primärer Ortsvergleich.** Bei XY mit voller Helligkeit nahm die
Ausgabe der festen Kopie in fünf Starts um zwei bis acht Fenster
zu. Sieben Starts blieben gleich. Der Median der gepaarten Differenz
war null. In 863 von 864 Fensterpaaren unterschieden sich die
konkreten Kanalmengen. Beim Vergleich 35 gegen 50 für XY kamen
die 337 geänderten Ausgaben trotz nur eines zusätzlichen
Ausgabefensters in einem einzigen Start zustande.

### Wie groß ist die Streuung bei unverändertem Bild?

Diese zusätzliche Auswertung entstand **nach** dem Ortsvergleich.
Wir vergleichen die ersten 36 mit den letzten 36 Fenstern. Innerhalb
der beiden Reize, Ausgangsbild und XY, unterschieden sich die
Ausgaben bereits in 846 von 864 zeitversetzten Paaren. Über Kreuz,
mit demselben Zeitversatz von 1,8 Modellsekunden, waren es 864 von 864.
Der bloße Wechsel einer Kanalkombination ist also wenig aussagekräftig.

Für jede Hälfte sei `p(k)` der Anteil der 36 Fenster, in denen Kanal
`k` ausgewählt wurde. Wir berechnen den Abstand zweier Hälften als
`Σₖ |p(k) − q(k)|`. Da mehrere Kanäle zugleich möglich sind, kann dieser
Wert größer als eins sein. Pro Start mitteln wir die beiden Abstände
innerhalb der Reize und separat die beiden gekreuzten Abstände.

| Ausgangsbild gegen | Median innerhalb desselben Reizes | Median über Kreuz | Größer über Kreuz, Starts / 12 |
|---|---:|---:|---:|
| X | 1,01 | 4,78 | 12 |
| Y | 1,17 | 5,43 | 12 |
| XY | 1,24 | 5,62 | 12 |
| Ausgangsbild halb | 1,08 | 1,10 | 7 |

Die Verteilung der ausgewählten Kanäle reagiert in diesen Kopien
auf die Lage der hellen Bildbereiche. Die halbe Helligkeit am
ursprünglichen Ort ergibt einen erheblich kleineren Unterschied.
[Lokale Helligkeitsanpassung](../../Modell/src/model/sensory/exposure.rs#L45-L68),
die Zuordnung von Poisson-Ereignissen und die gelernte Vorgeschichte
können dazu beitragen. Für eine Aussage über erlernte Ortserkennung
fehlen Gegenproben mit anderer Erfahrung und ein Verhalten mit
bekannter richtiger Konsequenz.

## Was der Vergleich für Regionen und Hemisphären bedeutet

**Wie viele unabhängige Zuflüsse kann jede Motorzelle bekommen?**
Im [verteilten Profil](../../Modell/src/model/topology.rs#L299-L349)
sind die Quellen der Motorzellen disjunkt. Von 256 Kernzellen sind
[51 hemmend](../../Modell/src/model/topology.rs#L46-L53). Je `m`
getrennte erregende Quellen für 105 Motorzellen benötigen daher
`105 × m ≤ 205`. Die größte ganze Lösung ist `m = 1`. Zwei Quellen
pro Kanal würden mindestens 210 erregende Zellen erfordern. Die
gespeicherten Messungen bestätigen exakt einen Zufluss pro Motorzelle.
Bei einem Ausfall dieser Quelle fehlt der betreffende direkte
Kernzufluss. Zusätzliche Hemisphären bei unverändertem Zellbudget
ändern diese Grenze nicht.

Im lokalen Profil kann dieselbe erregende Zelle mehrere Motorzellen
versorgen. Dort erhält jede Motorzelle acht Zuflüsse. Die Bezeichnung
„lokal“ beschreibt hier die Wahl visueller Ziele aus der Nachbarschaft.
Die Motorquellen werden aus dem erregenden Kern ausgelost. Mit dem
Profilwechsel ändern sich zugleich die
[visuelle Zuteilung](../../Modell/src/model/topology.rs#L185-L269),
die Auswahl der Motorquellen und die
[Längenskala der Distanzdämpfung](../../Modell/src/model/config.rs#L130-L143)
von 3 auf 12,175. Die höhere Auflösung verändert zudem die Zahl der
Bildkontakte von 1.024 auf 16.384. Der Profilvergleich kann den
Beitrag jedes einzelnen Faktors deshalb nicht isolieren.

Eine nachträgliche Zählung verdeutlicht die Bedeutung der Auslese.
Pro Start zählen wir für die feste VGA-Probe nach 60 Sekunden, wie
viele Zellen mindestens einmal feuerten und wie viele verschiedene
Kanäle mindestens einmal ausgewählt wurden. Die Tabelle gibt die
Mediane an.

| Sensoren und Projektionen | Aktive Motorzellen / 105 | Ausgewählte Einzelkanäle / 105 | Nichtleere Kanalmengen, verschieden |
|---|---:|---:|---:|
| 16 × 16, lokal | 1 | 1 | 1 |
| 16 × 16, verteilt | 2 | 1,5 | 1,5 |
| 64 × 64, lokal | 65 | 26,5 | 59,5 |
| 64 × 64, verteilt | 49 | 22 | 46,5 |

Hier lief der gewöhnliche räumliche Kern ohne eigens gewählte
Hemisphärenaufteilung. Seine [acht Beobachtungsbereiche](../examples/observe.rs#L47-L85)
sind räumliche Oktanten zur Messung. Aus ihrer Zahl lässt sich keine
funktionale Aufteilung ableiten.

Für einen Test der Arbeitsteilung sollten zwei oder mehr Hemisphären
zunächst dieselben Bild- und Motorprojektionen wie der Vergleichskern
behalten. Pro Kanal wären die Herkunft seiner direkten Quelle,
die erreichbaren Wege aus anderen Regionen und die Reaktion auf
eine selektiv unterbrochene Brücke zu prüfen. Ein zusätzlicher
zeitlicher Vorhersagepfad müsste unter gleichem Kontaktbudget die
passende Handlung zur richtigen Zeit wahrscheinlicher machen.
Die Anzahl aktiver Fenster wäre dafür allein ungeeignet.

## Speicher für die Langzeitforschung

Die Hochrechnung umfasst ausschließlich die ausgegebenen
[Fensterdetails](live.py#L505-L518) vor dem Schreiben auf den
Datenträger. Die Messung enthält weder das Hauptjournal noch Bilder,
Modellstände, Gastdaten oder Dateisystemkosten. Eine Ereignisliste
kann bereits im Beobachter begrenzt sein. Verlustfrei bezieht sich
auf die tatsächlich ausgegebenen Detailbytes.

Pro Modellminute wurden 60 Pakete zu je 20 Fenstern vermessen.
Verglichen werden die bisherigen einzelnen Gzip-Datenströme auf
Stufe 1 mit jeweils einem Gzip- oder Zstandard-Datenstrom für
20 durch Zeilenumbrüche getrennte JSON-Einträge. Die Tabelle gibt
hypothetische **GB je Netz für 30 Modelltage** an, dezimal mit
1 GB = 10⁹ Bytes. Die 60 Messsekunden jedes Starts werden dazu mit
43.200 multipliziert. Klammern zeigen Minimum und Maximum über
die zwölf Starts, die übrigen Angaben sind Mediane.

| Profil | Gzip einzeln | Gzip 20 Fenster | Zstandard Stufe 3, 20 Fenster |
|---|---:|---:|---:|
| 16 × 16, lokal | 271,9 | 210,9 | 151,7 (148,4–154,6) |
| 16 × 16, verteilt | 342,2 | 259,2 | 177,5 (170,4–181,6) |
| 64 × 64, lokal | 695,9 | 670,8 | 468,3 (397,8–551,8) |
| 64 × 64, verteilt | 867,1 | 861,4 | 544,8 (515,0–585,9) |

51.840.000 Fenster würden selbst gebündelt 2.592.000 Pakete ergeben.
Vor einer Änderung der Speicherung wären ein indizierter Container,
das Lesen einzelner Abschnitte und die Wiederherstellung nach
abgebrochenem Schreiben zu prüfen. Diese Größenmessung enthält
keinen Durchsatztest. Ein wechselnder Desktop und längere
Lernphasen können andere Datenmengen erzeugen.

## Nachrechnung und Reproduktion

Die folgenden Befehle beginnen in `NERVA_Modell/research`.
Für die Archivprüfung reicht die Python-Standardbibliothek.
`--starts` ergänzt die Ergebnisse jedes einzelnen Startwerts.

```bash
python3 -B -S -m observatory.audit_motor_input --starts
python3 -B -S -m observatory.motor_position --starts
python3 -B -S -m unittest observatory.test_motor_input
```

Die Archive enthalten je Hauptfenster Kern- und Motorimpulszahlen,
gewählte Kanäle und Kontaktänderungszahlen. Für jedes Detailpaket
stehen SHA-256 und Bytezahlen zur Verfügung. Für jede Probe sind
die Anfangswerte der Motorzellen und die vier ausgewerteten
Antwortreihen mit vollständigen Motorvektoren gespeichert.
Die Modelldateien und die Detailpakete selbst wurden nur temporär
verwendet. Die Archivprüfung kontrolliert die Paarung, Startwerte,
Zellzahlen, Kanalbelegungen und die Zuordnung der gespeicherten
Nachweise. Um die Prüfsummen und Kompressionsgrößen erneut zu
ermitteln oder den Scheineingriff erneut zu prüfen, ist eine
Simulation nötig.

Die Simulation nutzte Python 3.14.10 mit Pillow, zlib 1.4 und
Zstandard 1.6.0. Der [Bau](../sensory_model/build.py) benötigt
Rust, die lokal vorhandenen Cargo-Abhängigkeiten und das benachbarte
Repository `NERVA` mit Revision
`4f2a8de084ebab9c90eb8ce10b8d6f9ae9946d51`. Die Programme verwenden
den separaten Beobachter und schreiben die neue Messung in einen
eigenen Ordner. B und D müssen dieselben Programme und Codecs nutzen.

```bash
python3 -B -S -m sensory_model.build --offline --test --observer
python3 -B -S -m sensory_model.build --offline --test --motor-mass
export NERVA_OBSERVER_BINARY="$PWD/target/desktop-observer/release/examples/observe"
run=$(mktemp -d "$PWD/target/motor-replay.XXXXXXXX")
python3 -B -m observatory.motor_input "$run/b" "$run/b.json.gz" --jobs 4
python3 -B -S -m observatory.audit_motor_input "$run/b.json.gz"
python3 -B -m observatory.motor_position --source "$run/b.json.gz" \
  --simulate "$run/d" --archive "$run/d.json.gz" --jobs 3
```

Für eine direkte Gegenprobe der beiden Auswertungen im selben
System lassen sich die JSON-Berichte ohne die ausführbaren
Dateien und deren Fingerabdrücke vergleichen. Die Detailgrößen
in B können bei anderen Kompressionsbibliotheken abweichen.

```bash
python3 -B -S -m observatory.audit_motor_input > "$run/b-reference.json"
python3 -B -S -m observatory.audit_motor_input "$run/b.json.gz" | cmp "$run/b-reference.json" -
python3 -B -S -m observatory.motor_position --starts > "$run/d-reference.json"
python3 -B -S -m observatory.motor_position --starts --source "$run/b.json.gz" \
  --archive "$run/d.json.gz" | cmp "$run/d-reference.json" -
```
