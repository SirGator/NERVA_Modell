# H109 · Kann der Kern die gezeigten Tasten überhaupt unterscheiden?

[Festlegung](H109.md) · [Optik](H109-optics.md) ·
[Rezeptoren](../examples/visibility.rs) · [Vergleiche](visibility.py) ·
[Lean](https://github.com/SirGator/NERVA_Math/blob/f1fab2fd0871aea90647800b24692e4584ab8afc/research/validation/CheckTerminalVisibility.lean)

**Bei 149 von 240 Buchstabeneinblendungen beeinflusste die Schrift
schon im ersten Bild mindestens einen Eingangsimpuls des Kerns.**
Bei den übrigen 91 zeigte sich der erste Unterschied später. Bis zur
Freigabe der Tastatur hatten alle 240 Gegenproben mindestens eine
unterschiedliche Kanalzahl in einem 10-ms-Takt. Das Experiment
variiert die Pixel bei gleichem Zustand des Zufallsgenerators.
[H111](H111.md) untersucht die andere Frage, wie gut sich aus
einer einzelnen Beobachtung bei unbekanntem Rauschen auf die
Buchstaben schließen ließe.

## Vom Bildschirm zum Kern

Echte Bilder, Aufnahmen und Modellzustände aus dem Debian-Terminal von
[H105](H105-results.md) und [H108](H108.md), keine neuen Eingaben an die VM.
Im Nachlauf fehlt jeweils der letzte hinzugekommene Buchstabe nur im
ersten betroffenen Bild. Der sichtbare Cursor bleibt erhalten.
In einer zweiten Serie fehlen jeweils alle bisher getippten Buchstaben
bis zum Ende der Vorführung. Zwei weitere Serien verdecken getrennt
das Ergebnis bzw. die Aufgabe.

| Verdeckt | Fälle | Anderer roher Zeitverlauf im ersten betroffenen Bild | Andere Kanalzahl im selben Bild | Andere Kanalzahl im ersten eigenen Fenster |
|---|---:|---:|---:|---:|
| L | 48 | 46 | 27 | 32 |
| S | 48 | 45 | 29 | 36 |
| P | 48 | 39 | 33 | 44 |
| W | 48 | 47 | 25 | 43 |
| D | 48 | 42 | 35 | 41 |
| Ein Buchstabe, gesamt | 240 | 219 | 149 | 196 |
| Eingetippter Befehl | 96 | 85 | 60 | 93 |
| Erste Ergebniszeile | 96 | 96 | 94 | 96 |
| Aufgabe | 96 | 96 | 96 | 96 |

Das erste Bild umfasst 320 ms Modellzeit. Die Rohmessung vergleicht
Zeit und Kanal vor dem Eingangsneuron. Die Kanalzahl zählt ausgegebene
Impulse des jeweiligen Eingangsneurons nach seiner Refraktärzeit,
getrennt nach Kanal und 10-ms-Takt. Ein Unterschied an einer einzigen
Stelle genügt. Die letzte Spalte zählt Unterschiede **in** Fenster 6,
obwohl beide Varianten dort wieder genau dasselbe Bild sehen.
Eine Restwartezeit oder Refraktärzeit kann frühere Änderungen weitertragen.
Diese Prüfung betrifft ausschließlich den Sensor. Die Bilder und
Handlungen nach einer möglichen anderen Motorwahl sind dort von der
Originalaufnahme vorgegeben.

Die 96 Episoden stammen von vier fortlaufenden Netzen mit gemeinsamem
Start. Je 24 Vorführungen stammen aus den ersten und letzten zwölf
Übungen der beiden alten Anschlussarten, 48 aus den beiden neu
angeschlossenen Netzen. Die entsprechenden Werte für ein sofort
verändertes Kanalsignal beim Einzelbuchstaben lauten 32/60, 42/60
und 75/120. Wiederholungen derselben fünf Schriftbilder und ihre
gemeinsame Vorgeschichte ergeben keine unabhängigen Lesetests.

## Kontrolle und Reproduktion

Die 16 archivierten Gruppen mit je 96 Fenstern ergaben 49 152
übereinstimmende Takte hinsichtlich der sensorischen Impulssumme und
ihrer Ankünfte im Kern. Alle 16 Endstände von Eingangsneuronen und
Poisson-Generator stimmten vollständig überein. Die [Lean-Sätze](https://github.com/SirGator/NERVA_Math/blob/f1fab2fd0871aea90647800b24692e4584ab8afc/research/validation/CheckTerminalVisibility.lean)
behandeln u. a. gleiche Impulse bei unterschiedlichen Restwartezeiten
und identische Wahlen bei vollständig gleicher Eingangsgeschichte.
Eine abweichende Eingangsfolge kann die Motorik beeinflussen.
[H110](H110.md) misst den Effekt bis zur ersten anderen Wahl.

Aus `NERVA_Modell/research`, mit dem gemeinsamen privaten Archivordner
`I`, separatem Ergebnisordner `D` und dem Pfad `SENSOR` zum gebauten
Programm. Es werden nur die abgeschlossenen, geprüften Aufnahmen gelesen.

```bash
umask 077
cargo test --locked --offline --release --example visibility
cargo build --locked --offline --release --example visibility
python3 -B -m intrinsic.letter_optics "$I/H105" "$D/optics.json"
for phase in prior classic balance; do
    python3 -B -m intrinsic.visibility "$I" "$phase" "$SENSOR" "$D/$phase.json"
done
```
