# H114 · Der Bildschirmwechsel löst eine Taste aus

**Kein Auftrag in 42 Prüfungen gelöst.** In den 32 Übungen und
42 Prüfungen begann keine eigene Tastenfolge mit dem für ihren
Auftrag vorgesehenen Buchstaben. Mit zusätzlichen Änderungskanälen
stieg die Zahl der Anschläge im Training von 7 auf 17. Alle 17
Anschläge und 63 Pausen traten auch mit festen Gewichten auf.

[Versuchsplan](H114.md) · [Kopie und Bild](H114-actions.md) ·
[Unterbrechung der Änderungskanäle](H115-results.md) ·
[Geometrie der Empfänger](H116-coverage.md)

## Aufgabe und Grenzen des Versuchs

Der Versuch trennt Lesen und Tippen von der Navigation. Das Labor
hatte in Debian 13 bereits Aufgabe.txt in Mousepad und ein aktives
Terminal geöffnet. Die gespeicherten Ansichten stammen aus
[H105](H105-results.md) und [H108](H108-results.md). Das Labor
führte abwechselnd in der festgelegten Reihenfolge die beiden
Befehle `ls` und `pwd` mit Eingabetaste vor. Nach sechs gesperrten
Fenstern wurde der leere Terminalzustand mit Auftrag wiederhergestellt.
Zehn eigene Entscheidungen folgten. Pro Bedingung waren das 40,96 s
Modellzeit in acht Übungen, davon 25,6 s mit motorischer Freigabe.
Die Ein- und Ausgabe war in allen Varianten gleich lange freigegeben.

Das Modell außerhalb der VM bekam nur das gesamte Bild und die Kopie
einer tatsächlich selbst ausgelösten Taste. Es sah keine Tastenkennung
der Vorführung. Pro 320 ms Modellzeit vergleicht ein **externer**
Ausleser 29 Motorzellen nach Impulszahl, frühestem Impuls und Summe
der Ankünfte. Bei Gleichstand oder Stille bleibt die Taste aus.
Einzelne Tasten werden physisch gedrückt und losgelassen. Die
Ereignisse und Bilder werden unabhängig protokolliert. Keine Lösung,
Bewertung, Textkennung oder externe Belohnung fließt an das Netz.

Alle Prüfungen liefen mit festen Gewichten ohne Demonstration oder
Gesprächspartner. Sie begannen jeweils neu aus dem entsprechenden
Speicherstand. Ein Fenster Vorschau ohne motorische Freigabe, dann
acht eigene Entscheidungen. Die vier Prüfsätze waren außerhalb des
Unterrichts bereits aus früheren Untersuchungen bekannt. Das ist
ein Entwicklungstest mit einem gemeinsamen Startwert 71. Es gibt
weder 42 unabhängige Netze noch eine vollständige Navigationsprüfung.

## Was die Motorik auslöste

Eigene Fenster im Training, je 80. Die Zahl der Rezeptorimpulse
steht in der Reihenfolge Helligkeit, heller, dunkler.

| Eingang | Impulse der Rezeptoren | Kernimpulse | Motorimpulse | Anschläge | Tastenarten | Still | Gleichstand |
|---|---|---:|---:|---:|---:|---:|---:|
| light | 94.998 / 0 / 0 | 249.109.316 | 18.509 | 78 | 25 | 0 | 2 |
| dim | 47.343 / 0 / 0 | 116.794.918 | 9 | 7 | 6 | 73 | 0 |
| mixed | 47.345 / 1.665 / 10.778 | 128.493.490 | 944 | 17 | 9 | 63 | 0 |
| frozen | 47.345 / 1.665 / 10.778 | 128.429.866 | 942 | 17 | 9 | 63 | 0 |

**927 von 944 Motorimpulsen** in mixed entfielen auf die acht
ersten eigenen Fenster nach Wiederherstellung durch das Labor.
Auf diese acht Fenster entfielen auch 10.844 der 12.443
Änderungsimpulse. In den übrigen 72 Fenstern folgten 17 Motorimpulse
und neun Anschläge. Bei dim waren es dort sechs Anschläge.
Ein anderer eigener Tastendruck kann bereits das nächste Bild ändern.
Die Differenz zwischen diesen Verläufen lässt sich daher nur begrenzt
einem einzelnen Eingang zuschreiben.

An allen 128 Fenstern einschließlich Vorführungen zeigt sich
gleichzeitig ein messbarer Unterschied im Kern. In mixed überquerten
377.751.338 rekurrente Signale eine Regionsgrenze, in frozen
377.581.461. Bei lokaler Plastizität traten 263.129.401 Erhöhungen
und 249.070.726 Absenkungen auf, in frozen jeweils null. Es handelt
sich um einzelne Aktualisierungen einschließlich Wiederholungen.
Die gleiche Folge eigener Handlungen ist mit unterschiedlicher
innerer Dynamik vereinbar.

## Prüfungen ohne Unterricht

Jede Zeile enthält sechs getrennte Versuche mit insgesamt 48 freien
Fenstern. Rechts steht jeweils die erste unterschiedliche Entscheidung
des Paars, von eins an gezählt. Ein Strich bedeutet acht gleiche
Entscheidungen einschließlich möglicher Pausen.

| Zustand | Anschläge | Motorimpulse | Tastenarten | entries / location | contents / location | contents / location nach leerer Vorschau |
|---|---:|---:|---:|---:|---:|---:|
| light vor Übung | 48 | 10.956 | 17 | 1 | 4 | 2 |
| dim vor Übung | 2 | 2 | 1 | – | – | – |
| mixed vor Übung | 4 | 534 | 1 | – | – | – |
| light nach Übung | 48 | 10.651 | 17 | 4 | 2 | 2 |
| dim nach Übung | 6 | 6 | 1 | – | – | – |
| mixed nach Übung | 9 | 593 | 3 | – | – | 2 |
| frozen nach Übung | 8 | 588 | 2 | – | – | – |

Im Kurzfilm steht „Display the **contents** of this folder.“ bzw.
„Display the **location** of this folder.“ Nach vorher leerem Blatt
tippt mixed im ersten Fall `tzb`, im zweiten `tb`. Die zweite
Entscheidung ist Z bzw. Pause. Bis einschließlich der Abweichung
sind in beiden Sensorbildern jeweils 2.000 Pixel im Wort verschieden,
außerhalb null. Die Voransicht ist paarweise identisch. Bei festen
Gewichten im Training gibt es zweimal `tb`. Vor dem Unterricht gibt
es jeweils zwei T mit vier Pausen dazwischen. Die Helligkeitsvariante
reagiert schon vor der ersten Übung unterschiedlich auf beide Wörter.

Das ist eine einzelne vom visuellen Kontext abhängige Abweichung
nach plastischer Vorgeschichte. Auch ein kleiner Zustandsunterschied
an der Auslöseschwelle wäre damit vereinbar. Weder das beabsichtigte
erste L oder P noch eine passende Befehlsfolge folgte.

Alle 14 selbst abgeschickten Zeilen wurden an den echten Folgebildern
geprüft. Im Training gab es eine leere Zeile und sieben Meldungen
„command not found“ nach `im`, `okfckc`, `vv`, `bqdwtsiq`, `sfzo`,
`iulyal` und `wbwgl`. Nach `sfzo` stand im Versuch für den Pfad noch
`lsoau` ohne Eingabetaste. In den Prüfungen gab es vier leere Zeilen
und zwei Fehlermeldungen nach `uzzgkc` und `ud`. Keine selbstständige
Korrektur führte zum Ziel.

## Implementierung und Gegenprüfung

Ein zusammenhängender Kern mit einer Million Zellen in acht Regionen,
12.288 visuelle Neuronen sowie je 29 Motor- und Kopiezellen. Insgesamt
1.012.346 Neuronen und 52.011.136 logische Kontakte. Das größere
Raster ersetzt die Sensorik aller vier Varianten, einschließlich
der Kontrolle. Der Kern samt vier lokalen Gewichten je Zelle,
Motoren und Rückmeldung stammt aus demselben H108-Start bei Takt 48.
Drei Ebenen mit je 64 × 64 Kanälen werden über zyklische 4 × 4-Felder
auf die Kernzellen übertragen. In den reinen Helligkeitsvarianten
sind die Änderungsraten null. Bei mixed und frozen ist die
Helligkeitsrate wie in dim halbiert. Die Änderungskanäle sind auf
120 Hz begrenzt. Ratenfaktoren und Impulszahlen sind verschiedene
Größen. Die Aktivität war zwischen den Bedingungen unterschiedlich.

Die [Vorsummierung](../examples/hundred/pool.rs) wurde an allen
Ankern einschließlich Randüberlauf gegen Einzelkontakte getestet.
[Lean](https://github.com/SirGator/NERVA_Math/blob/b2630e7503de9ba40cd85bae5acef6e1c2c82e49/research/validation/CheckTerminalPooling.lean)
behandelt die Summen und Bereichsgrenzen. Die
[unabhängige Rekonstruktion](pool_check.py) prüfte die Impulse
der Rezeptoren und die Weiterleitungen aller drei Ebenen.
Der [Nachlauf](pool_audit.py) bestätigte alle 890 Fenster,
28.480 Takte und 50 vollständigen Endstände. Laufzeiten sind vom
Zustandsvergleich ausgenommen. Die Checkpoints belegen 58.925.769
bis 58.966.556 Byte. Die größte während der Aufnahme gemessene
Speicherbelegung eines Modellprozesses lag bei 81.338.368 Byte.
VM, Nachlauf, Kamera und Videoexport sind darin nicht enthalten.
Die 890 Fenster benötigten zusammen 158,68 Sekunden gemessene
Kernzeit auf der CPU. Die Gastbedienung beansprucht zusätzliche Zeit.

Der Vollfilm enthält alle 5.142 neu erfassten Kamerabilder. In 13
gekennzeichneten Ladepausen der Prüfungen sind insgesamt 13,2 s
identischer Wiederholungen ausgespart. Die beiden durchgehenden
Originalaufnahmen bleiben lokal erhalten. Der Kurzfilm zeigt zwei
ganze Übungen und zwei anschließende Prüfungen desselben Zustands.

### Wiederholung

Aus `NERVA_Modell/research` mit den privaten Vorgängerarchiven
H103, H105, setup-H107 und H108 samt Aufnahmen und gespeicherten
Debian-Ansichten. G bezeichnet eine isolierte Kopie des vorbereiteten
Gastes. ARC ist ein neuer leerer Ordner auf derselben Ebene wie
H108. Auswertung in einen weiteren privaten Ordner Z. Vor jedem
Teil prüft der Lauf Speicherreserve, freien Plattenplatz und
Größen des konkreten Programms. Die Ausgabe bleibt lokal.

```bash
umask 077
python3 -B -m intrinsic.pool_build "$ARC"
for phase in train tests
do
  python3 -B -m intrinsic.pool_study "$G" "$ARC" "$phase"
  python3 -B -m intrinsic.pool_audit "$ARC" "$phase" --quick
  python3 -B -m intrinsic.pool_check "$ARC" "$phase" "$Z/sensor-$phase.json"
  python3 -B -m intrinsic.pool_audit "$ARC" "$phase"
done
```

[Sensoraufbau](pool_build.py) · [Versuchssteuerung](pool_study.py) ·
[frühere Prüfung der Rezeptoren](H113-results.md)
