# Eine Stunde lokales Lernen auf denselben Debian-Eingaben

Die elf [Varianten](INTRINSIC_PLAN.md) erhielten nach einem gemeinsamen
Start bei Fenster 2.853 weitere 72.000 Fenster zu 50 ms. Das ergibt
3.600 s zusätzliche Modellzeit und 3.742,65 s Gesamtalter. Die
gemeinsame Vorgeschichte enthält 142,65 s mit der bisherigen Paarregel.
Das ist eine einzelne Entwicklungsgeschichte. Die zwei separaten Starts
ohne solche Vorentwicklung liefen jeweils nur 50 s.

Die CPU-Wiedergabe benötigte über die sechs Etappen zusammen 3.356,30 s
real für alle elf parallelen Zweige. Die Summe enthält keine Pausen
zwischen Aufträgen, Wartezeiten auf den Gast oder Auslesetests. An
allen sechs Grenzen stimmt der unveränderte Zweig einschließlich
ausstehender Impulse bytegleich mit dem jeweiligen Gastmodell überein.
Für die experimentellen Regeln gehören `model.nvm` und `branch.bin`
zusammen. Sämtliche Anschlüsse verwenden beide Dateien.

Die ersten fünf Etappen stammen aus den vollständigen Abschnitten 2 bis 6.
Die sechste ist die [erneute Gastfortsetzung](FREE01_RECOVERY.md) ab
dem gemeinsam gesicherten Stand 62.853. Kein Fenster des abgebrochenen
Abschnitts 7 wurde eingefügt. Jeder Lernzweig sah dieselben Bilder und
Rückmeldungen der ausgeführten Aktionen. Nur die ursprüngliche Regel
interagierte mit Debian. Wie schnell sich zwei reagierende Umgebungen
trennen, zeigt der [Vergleich der Gäste](INTRINSIC_GUESTS.md).

## Aktivität und Struktur

Die Gewichte und Kontaktzahlen gelten am Ende der Stunde.
Die Impulszahlen und stillen Motorfenster beziehen sich auf die
**letzten zehn Minuten**. Ein stilles Fenster enthält keinen Impuls
der 105 Motorzellen. Der Anteil solcher Fenster misst weder die Zahl
versendeter Befehle noch den Handlungserfolg.

| Variante | Summe Sehgewichte | Sehgewichte < 0,01 | Kernkontakte E / I | Kernimpulse je 50 ms | Motorimpulse je 50 ms | Motor still /12.000 |
|---|---:|---:|---:|---:|---:|---:|
| A · Paar-STDP | 168,16 | 205 | 1.654 / 390 | 0,69 | 0,23 | 10.153 |
| B · ratenkorrigiert | 143,88 | 871 | 1.654 / 390 | 1.413,04 | 318,93 | 0 |
| C · feste Gewichte | 692,54 | 0 | 1.654 / 390 | 635,20 | 143,61 | 0 |
| D · zentriertes Produkt | 1.030,44 | 0 | 1.654 / 390 | 1.866,71 | 296,86 | 0 |
| E · mit Spur | 1.019,54 | 0 | 1.654 / 390 | 1.678,68 | 277,28 | 0 |
| F · mit Chemie | 975,18 | 0 | 1.654 / 390 | 1.474,84 | 258,97 | 0 |
| G · mit Chemie und Umbau | 978,93 | 0 | 1.641 / 390 | 1.462,83 | 255,29 | 0 |
| H · nur vorhandene Dynamik und Umbau | 692,54 | 0 | 1.628 / 390 | 633,25 | 143,15 | 0 |
| Cplain · C ohne Kurzzeitprofil | 692,54 | 0 | 1.654 / 390 | 870,03 | 181,83 | 0 |
| Epos · E ohne hemmendes Gewichtslernen | 998,36 | 0 | 1.654 / 390 | 1.652,46 | 271,60 | 0 |
| Unveränderte Referenz | 125,92 | 612 | 174 / 772 | 50,22 | 1,18 | 4.099 |

**Die Ratenkorrektur verhindert hier die motorische Stille, während
sich Gewichte an den Grenzen konzentrieren.** B hat 871 von 1.024
Sehgewichten unter 0,01. Die 105 Motorzuflüsse erreichen zusammen
209,9993 von maximal 210. Die erregenden Kerngewichte summieren sich auf
1.327,96 gegenüber 309,66 in A. Der [akute Tausch nach 30 Minuten](INTRINSIC_PEER.md)
zeigt die Wechselwirkung zwischen der Verteilung der Sehgewichte und
der rekurrenten Verstärkung. Der spätere Stand ist eine eigene Messung.

Über die ganze Stunde fehlen in A in 42.003 von 72.000 Fenstern alle
Motorimpulse, in der unveränderten Referenz in 12.570, in den übrigen
Varianten in keinem Fenster. Die Stille nimmt im letzten Abschnitt
gegenüber dem vorletzten sowohl in A als auch in der Referenz ab.
Der Abschnitt enthält eine andere Reizfolge. Eine selbständige Erholung
lässt sich daraus nicht ableiten.

**Freigeschaltete Strukturentwicklung garantiert keinen Zubau.**
Die ursprüngliche Referenz bildete 13.370 Kontakte und verlor 14.468.
Alle 382 neu gebildeten hemmenden Kontakte blieben erhalten.
Die absolute Zahl stieg von 390 auf 772. In G und H kam im gesamten
Zeitraum kein Kontakt hinzu. Es verschwanden 13 bzw. 26 erregende
Kontakte. Die Zahl neuer Kontakte allein gibt auch hier keine Auskunft
über die Entwicklung einer Fähigkeit. G und H unterscheiden sich von
der Referenz zusätzlich in der kurzfristigen Übertragung.

## Welche Information bleibt zugänglich?

Die [Helligkeitsauslese](INTRINSIC_RETENTION.md) verwendet dieselben
24 Testbilder und die Varianten mit vertauschten Hälften. Die ursprünglichen
Bilder gehören nach einer Stunde zur Erfahrung. „Fest“ behält die beiden
Klassenmittel vom Stand nach zehn Minuten. „Neu“ schätzt sie am späteren
Stand mit den gleichen separaten Kalibrierbildern. Während der Diagnose
blieben die Modelle eingefroren. Die Bitspalte schätzt die gegenseitige
Information zwischen der neu kalibrierten binären Entscheidung und der
helleren Seite. Mit nur 24 Bildpaaren kann die Schätzung zu hoch ausfallen.

Die drei letzten Spalten wiederholen die [Kamerakontrolle](INTRINSIC_EXPOSURE.md).
Sie prüfen Wiederholung gegen Wechsel mit der ursprünglichen bzw.
angeglichenen Kamera und die Seite des vorigen Bilds während eines
einheitlich grauen Folgefensters mit angeglichener Kamera.

| Variante | Hell 10 min /48 | 60 min fest /48 | 60 min neu /48 | Bit | Folge /96 | Angeglichen /96 | Auf Grau /48 |
|---|---:|---:|---:|---:|---:|---:|---:|
| A | 28 | 24 | 24 | 0,000 | 48 | 48 | 24 |
| B | 31 | 24 | 25 | 0,002 | 46 | 48 | 28 |
| C | 35 | 31 | 31 | 0,062 | 47 | 46 | 21 |
| D | 29 | 24 | 27 | 0,011 | 52 | 45 | 26 |
| E | 28 | 24 | 24 | 0,000 | 52 | 49 | 26 |
| F | 29 | 23 | 25 | 0,001 | 44 | 50 | 30 |
| G | 33 | 24 | 26 | 0,007 | 48 | 47 | 25 |
| H | 33 | 37 | 33 | 0,104 | 45 | 47 | 22 |
| Cplain | 32 | 35 | 37 | 0,238 | 46 | 49 | 24 |
| Epos | 30 | 27 | 23 | 0,001 | 43 | 49 | 26 |
| Unveränderte Referenz | 26 | 24 | 23 | 0,001 | 47 | 51 | 25 |

**Die integrierte Regel E erzeugte im letzten Abschnitt 2,64-mal so
viele Kernimpulse wie C.** Mit neu kalibrierter Auslese liegen ihre
Helligkeitstreffer sieben unter C. Über die Bildpaare liegt E dreimal
vorn und zehnmal zurück, mit einem zweiseitigen Tauschwert von 0,0923.
A und E treffen beide 24-mal. Bei A liegt das an einer konstanten Antwort,
bei E an gleich vielen richtigen und falschen Entscheidungen für jede Seite.
Eine Gleichwertigkeit der Regeln lässt sich daraus nicht ableiten.

**Die Auslesbarkeit sinkt im Mittel.** Über alle elf Varianten fällt die
Zahl der Helligkeitstreffer von 30,36 auf 27,00 mit fester Auslese und
auf 27,09 nach neuer Kalibrierung. Die Rezeptoren allein liefern weiterhin
43 bzw. 42 Treffer nach zuvor 42. Beim gemeinsamen Vertauschen der
Zeitpunkte je Bildpaar über alle Varianten ergeben sich 0,0247 und 0,0335.
Das ist ein explorativer Hinweis auf einen Verlust im Kern für dieses
Merkmal. Viele Vergleiche, ähnliche Bilder und die gemeinsame Vorgeschichte
begrenzen die Aussage. Die Messung belegt weder ein allgemeines Vergessen
noch eine einzelne verantwortliche Lernregel.

**Der Vorgänger beeinflusst den Kern.** Bei gleicher Kamera stimmen in
jedem Zweig sämtliche 144 Vergleiche von Kanalraten, Pulsen und Ankünften
überein. Auf Grau unterscheiden sich die nachfolgenden Kernmuster in A bei
2/24 Bildpaaren und sonst bei 24/24. Für Wiederholung gegen Wechsel
erreichen alle Zweige zwischen 45 und 51 von 96 Treffern bei einem
Erwartungswert von 48. A entscheidet immer auf Wechsel. H erzielt bei
gleichem Eingang noch einen Treffer mehr als C, G genau so viele wie H.
Beide gepaarten Tauschwerte betragen 1. Die Datenerhebung zur Kamera
dauerte 102,379 s mit vier Prozessen.

## Transfer auf einen anderen Debian-Gast

**Bei der vorhandenen Dynamik mit Strukturentwicklung H bleiben 40/48
Treffer nach zehn und nach 60 Minuten zugänglich, wenn die Auslese jeweils
neu kalibriert wird.** Mit den frühen Klassenmitteln sind es am Ende nur
35. Bei festen Gewichten C sind es 39 mit früherer Auslese und 37 nach
neuer Kalibrierung. Die Reihenfolge von H und C hängt also davon ab, wie
wir auslesen. Die integrierte Regel E erreicht nach einer Stunde 24 bzw.
29 Treffer. Das ist kein Nachweis für eine gelernte allgemeine Regel.

Die [zusätzliche Stichprobe](intrinsic-transfer-60.json.gz) verwendet den
ersten vollständigen Abschnitt von `free01-recovery`. Wir schlossen vor
der Bildauswahl beide exakten RGB-Orientierungen gegen die gesamte erfasste
Vorgeschichte einschließlich der gepaarten Gastfortsetzung aus. Auch die
vertauschten Kalibrierbilder blieben ausgeschlossen. Beide Altersstufen
erhielten genau dieselben neuen Bilder auf separaten eingefrorenen Kopien.
Die Auslese verwendete weiter die 24 Kalibrierpaare aus Abschnitt 2.
Der Test wurde nach Sichtung der Wiederholungsmessung ergänzt.

Mit der [bisherigen Auswahl](intrinsic_transfer.py) ab vier
Helligkeitseinheiten stammen zwölf Originale aus den Phasen 0, 1 und 3
mit einem Betrag der Helligkeitsdifferenz von 14,94 bis 35,04. Alle
übrigen stammen aus den Phasen 4 und 5 mit 93,85 bis 94,30. Jede
Stichprobe enthält für jedes Bild auch den Tausch der Hälften. Damit
sind in beiden Gruppen die richtigen Antworten ausgeglichen. Der
Kontrast bleibt mit dem Aufnahmezeitpunkt und Bildinhalt verknüpft.

| Variante | 10 min /48 | 60 min fest /48 | 60 min neu /48 | Davon Phasen 0, 1, 3 /24 | Davon Phasen 4, 5 /24 |
|---|---:|---:|---:|---:|---:|
| Rezeptoren | 41 | 40 | 43 | 19 | 24 |
| A | 30 | 24 | 24 | 12 | 12 |
| B | 36 | 24 | 30 | 12 | 18 |
| C | 39 | 39 | 37 | 14 | 23 |
| D | 25 | 24 | 25 | 12 | 13 |
| E | 30 | 24 | 29 | 13 | 16 |
| F | 41 | 32 | 26 | 13 | 13 |
| G | 36 | 26 | 28 | 12 | 16 |
| H | 40 | 35 | 40 | 16 | 24 |
| Cplain | 41 | 36 | 37 | 14 | 23 |
| Epos | 39 | 25 | 30 | 14 | 16 |
| Unveränderte Referenz | 35 | 24 | 30 | 13 | 17 |

Bei C und E entfallen sieben der acht Treffer Unterschied nach neuer
Kalibrierung auf die beiden kontrastreichen Phasen. F fällt mit neuer
Kalibrierung bei diesen Bildern von 23 auf 13, bei den anderen von 18
auf 13. Die kurzfristige chemische Dämpfung schützt das Merkmal in
diesem Versuch also nicht zuverlässig. Die kontrastreichen Szenen sind
einander sehr ähnlich. Für die fünf Aufnahmephasen berichten wir
deshalb beschreibende Trefferzahlen. Die zusätzliche Umgebung liefert
neue Reize, aber keine unabhängige Entwicklungslinie. Ein geeigneter
Folgetest variiert den Kontrast innerhalb derselben Szene.

## Folgerungen für den nächsten Test

Der höchste neu kalibrierte Helligkeitswert stammt aus Cplain. Der
Unterschied von sechs Treffern gegenüber C hat einen Tauschwert von
0,1094. Eine Gegenprobe kann auf Kopien beider Zustände die kurzfristige
Freisetzung erst bei der Auslese vertauschen. Folgt der Unterschied
dem aktuellen Profil, spricht das für einen unmittelbaren Effekt der
Übertragung. Bleibt er beim Entwicklungsverlauf, verdienen die langsameren
Zellzustände eine eigene Untersuchung. Für G und H sollten wir bei jedem
Entwicklungsschritt getrennt zählen, wie oft Bedarf entsteht, ein
passender Partner existiert und eine Verbindung zustande kommt.

Kein experimenteller Zweig hat bisher einen hinreichenden Funktionsgewinn
für die Übernahme in eine eigenständig handelnde VM gezeigt.

## Nachvollziehen

Aus dem Verzeichnis `research`. Die [Etappen](intrinsic-duration.json.gz),
[gepaarten Entscheidungen](intrinsic-retention-60.json.gz) und
[Kameramesswerte](intrinsic-exposure-60.json.gz) enthalten keine
Bildschirmaufnahmen. Die archivierten Etappen für 20 und 30 Minuten
stimmen mit dem früheren Archiv überein.

```sh
export OPENBLAS_NUM_THREADS=1
python3 -B -m observatory.intrinsic_duration
python3 -B -m observatory.intrinsic_retention --offset 74853
python3 -B -m observatory.intrinsic_transfer --hour
python3 -B -m unittest observatory.test_intrinsic_duration observatory.test_intrinsic_retention observatory.test_intrinsic_exposure
```

Eine vollständige Sammlung setzt die lokalen Bildarchive, die gepaarte
Gastfortsetzung, die neuronalen Zustände und die ursprünglichen
Diagnoseprogramme voraus.

```sh
root=../../.nerva-runs/free01
last=../../.nerva-runs/free01-paired/guarded/segment-0001
python3 -B -m observatory.intrinsic_duration --collect "$root" target/intrinsic-pilot --last-segment "$last" --archive target/intrinsic-hour.json.gz
python3 -B -m observatory.intrinsic_retention --collect "$root" target/intrinsic-pilot --offset 74853 --last-segment "$last" --duration target/intrinsic-hour.json.gz
python3 -B -m observatory.intrinsic_exposure "$root" --offset 74853 --last-segment "$last" --workers 4
python3 -B -m observatory.intrinsic_transfer --hour --collect "$root" target/intrinsic-pilot --guest "$last" ../../.nerva-runs/free01-recovery/guarded/segment-0001
```
