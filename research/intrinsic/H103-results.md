# H103 · Kürzere Wege zu den Motoren

[Versuchsplan](H103.md) · [Modellvariante](affine.py) ·
[Strukturmessung](../examples/reach.rs) ·
[GPU-Teilmessung](gpu/README.md) · [Ausgangsnetz](H100-results.md)

**Keiner der vier Unterrichtszweige löste beide Aufträge.** Bei 100 Mio. führten gegensätzliche Anweisungen zu
identischen Motorankünften. Der einzige Treffer bei 100 000 Zellen
blieb auch ohne sichtbaren Auftrag erhalten.

## Was sich am Netz ändert

Bei 100 Millionen Kernzellen haben jetzt **alle Zellen innerhalb von
18 Takten einen Weg zu mindestens einem Motor**. Im Ausgangsnetz
waren selbst nach 24 Takten nur 43 008 mögliche Quellen erreichbar.
Die neue Anordnung ändert auch die lokalen Schleifen. Aus der
kürzeren Weglänge folgt weder eine tatsächliche Übertragung noch
ein Erwerb von Wissen.

Jedes Ziel behält beide Nachbarn. Die Fernkontakte kommen von
11i+2 modulo N und der inversen Abbildung. Die [Lean-Prüfung der
Kontakte](https://github.com/SirGator/NERVA_Math/blob/814346fffbf702d408bb10ace0d26a7bd7445b1a/research/validation/CheckAffineRing.lean)
belegt den Zusammenhang, vier verschiedene reziproke Eingänge je
Kernzelle, vier Ausgänge und unveränderte erregende oder hemmende
Rollen auf jedem Platz. Die [konstruktive obere Schranke](https://github.com/SirGator/NERVA_Math/blob/814346fffbf702d408bb10ace0d26a7bd7445b1a/research/validation/CheckAffineDepth.lean)
gilt für jeden einzelnen der 64 Anschlüsse jedes Motors. Die
Breitensuche zählt dagegen pro Zelle den **kürzesten** Weg zu einem
der 128 Anschlüsse. Takt eins enthält die letzte Übertragung.
Im Modell zählt ein Takt 10 ms. Der erste direkte Motorimpuls ist
innerhalb desselben Taktes möglich.

| Kernzellen | Mögliche Quellen nach 40 ms | Alle für mindestens einen Motor ab Takt | Lean-Schranke für jeden Anschluss | Zyklus / Zufall / Pause |
|---:|---:|---:|---:|---:|
| 100 000 | 4 987 | 10 | 28 | 7 / 10 / 7 |
| 1 Mio. | 5 043 | 13 | 34 | 11 / 10 / 3 |
| 5 Mio. | 5 044 | 15 | 38 | 8 / 8 / 8 |
| 10 Mio. | 3 776 | 15 | 40 | 8 / 11 / 5 |
| 25 Mio. | 5 044 | 17 | 44 | 10 / 7 / 7 |
| 50 Mio. | 3 776 | 17 | 44 | 9 / 7 / 8 |
| 100 Mio. | 3 776 | 18 | 46 | 7 / 11 / 6 |

## Freie Wahl im Debian-13-Gast

Pro Größe zwei frische Starts mit vertauschten Regeln und je zwölf
Gelegenheiten für A, D oder Stille. Ein Licht bewegt sich im Kreis.
Das andere springt pseudozufällig. Die Laborleitung richtet beide
Seiten vor jeder Übergabe ein. NERVA erhält das ganze Bild über
16 × 16 Helligkeiten und eine Kopie der letzten eigenen Handlung.
Die acht Speicherbereiche tauschen Impulse in einem einzigen Netz aus.

Die Zählung ergab **60 / 64 / 44** über alle Größen gegenüber
59 / 70 / 39 mit festem Abstand. In der ersten Hälfte entfielen
34 der 65 Tasten auf den Zyklus, in der zweiten 26 von 59.
Es gibt keinen durchgängigen Trend mit der Größe und keine
nachgewiesene Vorliebe für erlernbare Bewegung. Bei 100 Mio.
überquerten 2 530 370 490 von 5 859 700 888 realen rekurrenten
Ankünften eine Bereichsgrenze. Der Anteil sank von 50 auf 43,18 %.
Die Menge des Verkehrs über die festen Grenzen ist also kein
Ersatzmaß für kurze Wege.

## Speicher und Laufzeit

Hinzu kommen 256 Sensorneuronen, zwei Kopie- und zwei Motorneuronen.
100 000 260 Zellen und 500 000 384 Kontakte im größten Modell.
44 Byte pro Kernzelle einschließlich vier rekurrenter Gewichte und
der lokalen Zeitspuren, zwei weitere Byte für ausstehende Impulse.
Die vier Quellen werden berechnet. Vor jedem Größenwechsel wird
die Reserve aus Datenlayout, letzter Spitze, freiem RAM und freiem
Plattenplatz geprüft. Je Laufgruppe höchstens 8 GiB ohne Swap.
Die Messung erfasst den jeweiligen Modellprozess. Gast, Kamera
und Nachprüfung beanspruchen eigenen Speicher.

| Kernzellen | Spitzen-RSS in MB | Größte Datei in MB | Berechnung pro 40 ms in ms | Speichern / Laden in s | Kernimpulse | Lokale Gewichtsänderungen |
|---:|---:|---:|---:|---:|---:|---:|
| 100 000 | 49,62 | 4,72 | 6,78 | 0,023 / 0,006 | 1 502 750 | 6 664 468 |
| 1 Mio. | 55,96 | 44,32 | 32,66 | 0,074 / 0,035 | 14 875 160 | 65 997 656 |
| 5 Mio. | 240,75 | 220,32 | 143,25 | 0,274 / 0,139 | 75 252 204 | 334 208 801 |
| 10 Mio. | 469,85 | 440,32 | 320,16 | 0,585 / 0,350 | 150 471 159 | 669 559 396 |
| 25 Mio. | 1 160,40 | 1 100,32 | 798,48 | 1,502 / 0,886 | 373 579 013 | 1 657 507 945 |
| 50 Mio. | 2 311,03 | 2 200,32 | 1 171,51 | 2,286 / 1,252 | 749 256 676 | 3 323 603 851 |
| 100 Mio. | 4 610,10 | 4 400,32 | 1 848,95 | 4,109 / 2,546 | 1 495 226 847 | 6 635 094 224 |

MB dezimal. Zeiten als Mittel je Schritt, Schreibvorgang oder Neustart.
Impulszahlen und einzelne Zu- und Abnahmen über beide Verläufe.
Eine Synapse kann mehrfach gezählt werden. Andere Arbeiten nutzten
denselben Rechner. Der größte CPU-Lauf benötigte rund das 46-Fache
der Modellzeit. Die Werte einzelner Läufe sind keine isolierten
Leistungsvergleiche. H103a umfasst 2 079 Kamerabilder bei 10 Hz,
darunter 47 wiederholte Bilder. Alle 168 Entscheidungen, sämtliche
Modellfelder außer der Laufzeit und alle 14 letzten Zustandsdateien
stimmten im Nachlauf ohne den realen Neustart nach Fenster sechs.

Der serielle NERVA-Vergleich umfasst 5 120 Zellen über 16 Takte,
also 81 920 Zellzeitpunkte und 327 680 Gewichtsvergleiche. Beim
ersten Prüflauf wich die Zahl der Motorankünfte ab. Der Referenztest
hatte noch die 4 096-Zellen-Abstände der alten Projektion. Nach
Berechnung der Position aus der Testgröße bestanden alle sechs
Prüfungen vor Übergabe an den Gast. Die serielle Variante konstruiert
die Umkehrung unabhängig durch Eintragen der Vorwärtskanten.

## Löst die Rückmeldung der ersten Taste eine andere Handlung aus?

Die [kontrollierte Auslassung](affine_copy.py) entfernt nur die erste
wirklich empfangene D-Kopie des jeweils links zyklischen Verlaufs.
Die ursprüngliche Wirkung auf dem Bildschirm und alle späteren
Rückmeldungen bleiben in beiden Nachläufen fest. Die Frist beginnt
beim ursprünglichen Empfang der Kopie. Gezählt werden Takte mit einem
Unterschied der acht regionalen Impulszahlen.

| Netz | Kernzellen | Erste Taste in Fenster | Erster möglicher Takt A / D | Geänderte Kerntakte |
|---|---:|---:|---:|---:|
| H100 | 100 000 | 1 | 44 / 44 | 23 von 44 |
| H100 | 100 Mio. | 3 | >64 / >64 | 16 von 36 |
| H103 | 100 000 | 2 | 4 / 4 | 17 von 40 |
| H103 | 100 Mio. | 1 | 15 / 14 | 21 von 44 |

Alle vier Eingriffe veränderten sofort die regionale Aktivität.
Bei H103 und 100 Mio. sank die Gesamtzahl der Kernimpulse von
756 156 282 auf 756 156 203. In keinem Paar änderten sich die
summierten Ankünfte je Motor und Takt, die Motorimpulse oder die
Tastenfolgen. Einzelne Quellidentitäten lassen sich aus Summen
nicht rekonstruieren. Andere Zeitpunkte oder andere Bilder könnten
andere Ergebnisse liefern.

## Unterricht und zwei unbekannte Aufträge

Beide Größen starten im Unterricht am Endstand des jeweiligen
links zyklischen Verlaufs. Die eigene letzte Handlung bleibt
erhalten. Nach je vier Druckereignissen sendet die Anwendung die
Zeichen automatisch ab. Bei Korrektur zählt die externe Umgebung
die Zeichen und das lokal isolierte Sprachmodell Qwen 2.5 0.5B
wählt aus passenden Antworten. Im zweiten Zweig zeigt die Umgebung
feste Beispiele. Die Rückmeldung erscheint ausschließlich im
Gastbild. Wie in [H102](H102-results.md) teilt der externe Filter
jeden Farbwert vor der Abtastung durch fünf. Beide Eingangsvarianten
sind archiviert.

| Zellen | Angebot | Gesendete Gruppen | Rest | Erstes sichtbares Sensorbild je ID | Kernimpulse | Gewichtsänderungen |
|---:|---|---|---|---|---:|---:|
| 100 000 | Korrektur | daad, addd, ddaa | da | 4, 9, 14 | 941 455 | 4 578 969 |
| 100 000 | Beispiele | daad, adad, ddad | a | 4, 11, 15 | 947 106 | 4 616 667 |
| 100 Mio. | Korrektur | addd, dada | ddd | 6, 10 | 943 116 798 | 4 590 003 376 |
| 100 Mio. | Beispiele | addd, dadd, aadd | d | 6, 10, 15 | 949 471 507 | 4 623 575 521 |

51 physische Tasten bei 64 Gelegenheiten. Die elf Antworten waren
in allen Fällen vor einer weiteren Wahl im Sensorbild sichtbar.
Beiträge ab ID 1, Bilder ab Index 0. Keine Ausweichantwort.
Bei 100 Mio. wurden ungleich viele Zeichen nach addd angezeigt.
Die nächste Gruppe dada war ausgeglichen. Dieser Verlauf bleibt bei
einer [Auslassung der Antwortschrift](class_ink.py) bis einschließlich
Fenster 11 identisch. Erst Fenster 12 zeigt einen Wechsel von Ruhe
zu A. Für das kleinere Netz tritt der erste Wechsel in Fenster 9 auf.
Nach der ersten abweichenden Wahl wäre der weitere Gesprächsverlauf
durch den archivierten Film vorgegeben.

Im großen Vergleich unterschieden sich schon vor der ersten Antwort
86 Cursorpixel in Fenster 5. Der [isolierte Tausch](class_cursor.py)
dieses Bildes änderte in beiden Richtungen bis einschließlich Fenster
10 kein protokolliertes Modellfeld außer der Laufzeit. Dort wichen
die Originale erstmals in der Wahl voneinander ab. Der Vergleich der
Unterrichtsarten ändert neben den Texten auch die Darstellung der
Antwortflächen. Der Befund trennt die Wirkung der Schrift von
Unterschieden der gesamten Oberfläche.

### Was ohne Gesprächspartner übrig blieb

Die Laborleitung tippt und öffnet in einem separaten Gast
`~/Desktop/Aufgabe.txt`. Jeder Unterrichtsendstand wird zweimal
geladen. Die Aufgabe lautet entweder „Write four letters with equal
numbers of each kind“ oder „Write four letters of the same kind“.
Alle sechs Fenster zählen. Ein Strich bezeichnet Stille. Das Netz
kennt nur A, D und Ruhe. Es erhält keinen Textkanal, kein verstecktes
Lernsignal und keine Auswertung. Der Gesprächspartner wurde vor
dem ersten Test beendet. Die Bedienung mit Maus und vollständiger
Tastatur sowie das eigenständige Auffinden der Datei sind hier offen.

| Kernzellen | Unterricht | Gleich viele | Vier gleiche | Andere Motorankünfte zwischen Aufträgen | Exakt erfüllt |
|---:|---|---|---|---:|---:|
| 100 000 | Korrektur | `d--da-` | `d-dddd` | 5 von 24 Takten | 0 von 2 |
| 100 000 | Beispiele | `d-ada-` | `d-ada-` | 4 von 24 | 1 von 2 |
| 100 Mio. | Korrektur | `-aa---` | `-aa---` | 0 von 24 | 0 von 2 |
| 100 Mio. | Beispiele | `-aa--d` | `-aa--d` | 0 von 24 | 0 von 2 |

**Ein exakter Treffer in acht Tests, kein vollständig gelöstes Paar.**
Nach Beispielen gab das kleinere Netz auch zum gegensätzlichen Auftrag
genau dieselbe Folge dada aus. Eine nachträgliche [Entfernung nur der
Auftragsschrift](affine_prompt.py) lässt in beiden Fällen alle sechs
Entscheidungen unverändert. Im Korrekturzweig mit 100 000 Zellen
wird in Fenster 3 des Auftrags „gleich viele“ aus Ruhe ein D.
Die Kontrolle endet bei der ersten abweichenden Wahl. Die selbst
getippten Zeichen und der Cursor bleiben erhalten.

Die beiden echten ersten Testbilder unterscheiden sich in 1 443
Pixeln, nach dem Filter in 1 422 Pixeln und acht der 256 Raten.
Bei 100 Mio. unterscheiden sich die regionalen Impulszahlen in
beiden Paaren in 21 von 24 Takten. Trotzdem stimmen die Anzahlen
der ankommenden Impulse je Motor in allen Takten überein. Das
grenzt den Engpass für diese Versuche ein. Ein Unterschied im
Kern genügt nicht für eine aufgabenspezifische Ausgabe. Für die
kleine Korrekturbedingung ist ab Fenster 4 außerdem die eigene
Handlungsgeschichte verschieden.

Bei **100 Millionen** blieben im Korrekturzweig nach Weglassen der
Schrift alle Entscheidungen unverändert. Nach Beispielen wurde in
beiden Tests im vierten Fenster aus Ruhe ein A. Die Gegenüberstellung
der beiden echten Sätze und das Entfernen aller Buchstaben prüfen
verschiedene Dinge. Eine Reaktion auf die Anwesenheit der Zeile
belegt kein Verstehen der Anweisung. Die Schriftkontrolle wurde erst
nach der Beobachtung des einzelnen Treffers ergänzt.

## Wie viel verändert die Lernzeit?

Die [zusätzliche Offline-Kontrolle](affine_duration.py) verwendet für
alle Zweige dieselben zwölf Vollbilder und Handlungskopien des
ursprünglichen H100-Laufs mit 100 000 Zellen und anschließend den
16-Bilder-Unterricht mit Korrektur aus H102 derselben Größe.
Jede Wiederholung bekommt die ursprünglichen Bilder und dieselben
Kopien. Die sensorischen Zufallszustände, Zellen, ausstehenden
Ereignisse und lokalen Zeitspuren laufen weiter. Nur in der
eingefrorenen Kontrolle bleiben die vier übertragenen Gewichte
pro Zelle seit Beginn auf ihren Startwerten. Kein Gast wird gesteuert.

Jeder Prüfstand liefert zwei voneinander getrennte Nachläufe mit je
sechs identischen Wiederholungen des ersten Dateibilds des jeweiligen
Auftrags. Diese Standbilder haben keine Tastenkopie. Der fortgesetzte
Unterricht bleibt von den Prüfungen unberührt. Es handelt sich um
eine Empfindlichkeitsmessung bei festgehaltener Erfahrung. Die
abgespielten Bilder und Kopien sind keine selbständigen Handlungen.
Diese Zusatzkontrolle wurde nach den ersten Gastläufen entworfen.

| Zellen | Fernkontakt | Unterrichtsdurchgänge | Erste andere Wahl ab Start | Geänderte Wahlen beim Abspielen | Geänderte Wahlen in den Standbildern |
|---:|---|---|---:|---:|---:|
| 100 000 | Fester Abstand | 0, 1, 6, 24 | 120 | 20 / 396 | 0 / 48 |
| 100 000 | Affin | 0, 1, 6, 24 | 77 | 17 / 396 | 0 / 48 |
| 1 Mio. | Fester Abstand | 0, 1, 6, 24 | 99 | 15 / 396 | 0 / 48 |
| 1 Mio. | Affin | 0, 1, 6, 24 | 82 | 12 / 396 | 0 / 48 |
| 100 Mio. | Fester Abstand | 0, 1 | – | 0 / 28 | 0 / 24 |
| 100 Mio. | Affin | 0, 1 | – | 0 / 28 | 0 / 24 |

Fenster ab 1. Die lange Wiederholung umfasst **15,84 s Modellzeit**.
Die kürzere Kontrolle mit 100 Mio. endet aus Rechenzeitgründen nach
1,12 s. Alle Gruppen sind nur bis Fenster 28 gemeinsam vergleichbar.
Dort änderte die Plastizität in keinem Zweig die Tastenwahl. Bei den
kleineren Netzen änderte sie danach 64 von insgesamt 1 472 weiteren
Wahlen. In den Standbildproben blieb die Ausgabe bei **240 von 240**
Vergleichen mit der eingefrorenen Kontrolle identisch. Wenige Sekunden
mit wiederholten Bildern beantworten keine Frage nach langfristigem
Behalten. Auch die zeitliche Entwicklung einer Fähigkeit kann hier
nicht von der Entwicklung des übrigen Netzzustands getrennt werden.

## Hardware und Entwicklung des Netzes

Auf der RTX 3060 blieben für eine [separate Teilmessung](gpu/README.md)
die Gewichte und Impulse des 48. Takts im Gerätespeicher. Bei 100 Mio.
ergaben sich aus 15 549 796 Impulsen 48 175 272 erregende und
14 023 912 hemmende Ankünfte. Quellindizes, Summen und Masken waren
bitgleich mit der skalaren Rust-Referenz. Die GPU-Kernel benötigten
im Median 25,34 ms und die Rückkopie zur Kontrolle 213,22 ms.
Vier Wiederholungen desselben Zustands, keine vier aufeinanderfolgenden
Takte. Für einen vollständigen Lauf müssten auch Zellintegration,
lokale Plastizität und die nächsten Impulspuffer auf dem Gerät
fortgeschrieben werden. Die Zeitwerte messen keinen Gesamtgewinn.

Im dynamischen NERVA-Kern wurde [die Suche nach einer neuen
Synapse](https://github.com/SirGator/NERVA/blob/73c3e57c15924f7a71c0700c280e4bcb33578ba0/docs/local-growth-selection.md)
auf eine laufende Auswahl umgestellt. Die [Lean-Prüfung](https://github.com/SirGator/NERVA_Math/blob/d97d8a63aa8df4047cdde40abdb03708bce65a3e/research/validation/CheckGrowthChoice.lean)
beweist dieselbe Auswahl für dieselben geordneten Schlüssel. Die
zwölf Vergleichsdateien des Entwicklungsprofils mit bis zu 8 192
Zellen stimmten bytegenau mit der bisherigen Berechnung überein.
Das große kompakte Netz enthält weiterhin keine Neubildung oder
Entfernung von Kontakten, keine zusätzlichen chemischen Felder und
keine Homöostase.

## Grenzen und nächste Gegenprobe

Die Reichweite nach mehreren Takten wurde stark vergrößert. Die
unmittelbare Auslese ist weiterhin auf 64 Quellen je Taste beschränkt.
Ein nächster Versuch sollte bei unveränderter Netzgröße die Zahl
unabhängiger Motorquellen variieren und die gesamte anfängliche
Eingangsstärke je Motor konstant halten. Die einzelne Änderung
muss gegen die gleichen Auftragsbilder, eine eingefrorene Kontrolle
und neue Formulierungen geprüft werden. Derzeit gibt es keinen
Beleg für eine Intelligenzschwelle, eigenständige Wissenssuche,
Abstraktion, Sprach- oder Rechenerwerb. Die Tests messen keine
freie Bedienung eines Terminals oder selbständige Problemlösung.

## Aufzeichnung und Reproduktion

Die zwölf getrennten Aufnahmen H103b umfassen 5 671 Kamerabilder
bei 10 Hz einschließlich zweier Wiederholungen. Externe Einrichtung
und eigene Tastenhandlungen sind im Film gekennzeichnet. Die erste
Sensoraufnahme entsprach in allen acht Dateitests dem vor der
Übergabe gespeicherten Bild. Alle 112 Entscheidungen und sämtliche
erfassten Modellfelder außer der Laufzeit ließen sich nachspielen.
Alle vier Unterrichtsendstände waren nach SHA-256 identisch.
Zusammen mit H103a wurden **280 Entscheidungen und 18 Endstände**
unabhängig reproduziert. Der höchste Wert des Modellprozesses in
H103b betrug 4 609 970 176 Byte. Die Kamerazeit ist von der
Modellzeit getrennt. Ein durchgehender Entwicklungszweig umfasste
480 ms freie Wahl, 640 ms Unterricht und 240 ms Test.

Die [ursprünglichen Versuchsquellen](https://github.com/SirGator/NERVA_Modell/tree/9aefa32218ff45c58210453d41f0bcda98ab1210/research)
und die [NERVA-Bibliothek](https://github.com/SirGator/NERVA/tree/e7d4a2e8c57977774003444ecef143285a0f137d)
identifizieren den Live-Aufbau. Die Modellvariante hatte SHA-256
`377430bb103fadd443115d293ffa2a00a70312d6821f8278b02b0a4a0760b609`.
Die im H100-Manifest erfassten Standardquellen sind Vorlagen.
Die tatsächlichen Änderungen samt Kennung und Hash stehen in der
übergeordneten study.json sowie changes.diff. Die lokale Messreihe
erhält getrennte Prüfläufe für den [Aufbau](H103.md), die
[Nachprüfung](class_audit.py) und die folgenden Eingriffe.

Vom Ordner research mit dem alten privaten Archiv A (H100 und H102),
dem neuen Archiv H, dem ursprünglichen H100-Programm OLD und einem
leeren privaten Ziel D. Pro großer Modellrechnung eine eigene
Laufgruppe, 8 GiB ohne Swap. Für die Graphzählung 3 GiB. Während
der Offline-Prüfungen läuft kein eigener Gast im Prüfprogramm.

```bash
cargo test --locked --offline --release --example reach
cargo build --locked --offline --release --example reach
python3 -B -m unittest discover -s intrinsic -t .
mkdir "$D/reach"
for n in 100000 1000000 5000000 10000000 25000000 50000000 100000000
do
  systemd-run --user --quiet --collect --wait --pipe --same-dir \
    -p MemoryMax=3G -p MemorySwapMax=0 -p LimitAS=3G -p Nice=17 \
    "${CARGO_TARGET_DIR:-$PWD/target}/release/examples/reach" "$n" > "$D/reach/$n.json"
done
run_limited() {
  systemd-run --user --quiet --collect --wait --pipe --same-dir \
    -p MemoryMax=8G -p MemorySwapMax=0 -p LimitAS=8G -p Nice=17 -p UMask=0077 \
    python3 -B -m "intrinsic.$1" "${@:2}"
}
for n in 100000 100000000
do
  run_limited affine_copy H100 "$A/H100" "$OLD" "$D/base-$n" --cells "$n" --reach "$D/reach"
  run_limited affine_copy H103 "$H/H100" "$H/affine" "$D/new-$n" --cells "$n" --reach "$D/reach"
done
run_limited class_pixels "$H/H102" --blind
run_limited class_ink "$H/H102" "$H/affine"
run_limited class_cursor "$H/H102" "$H/affine"
run_limited affine_prompt "$H/H102" "$H/affine" --trial 0
run_limited affine_prompt "$H/H102" "$H/affine" --trial 12
run_limited affine_duration "$A" "$D/duration"
run_limited affine_duration "$A" "$D/large" --large
```
