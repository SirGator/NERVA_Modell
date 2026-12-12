# E8f · Ein Leerzeichen ändert die Antwort

Bei den vier in [E8e](E8e-results.md) erfolgreich korrigierten
Zuständen erklärte die Position der Schreibmarke **alle 26
Entscheidungen je Zustand**. Ein einzelnes x löste a aus. Stand
davor oder dahinter ein Leerzeichen, folgte d wie bei zwei x.
Dasselbe galt für alle fünf weiteren Formen. Sogar ein und zwei
Leerzeichen allein ergaben a und d.

[Plan](E8f.md) · [Blindprobe](cursor.py) · [Prüfung](cursor_audit.py) ·
[Auswertung](cursor_score.py) · [Anschließende Gegenbeispiele](E8g.md)

## Vier vorher ungesehene Formen

Die Tabelle zeigt i, m, v und u. Die beiden Startreihenfolgen
lieferten bei demselben Abstand gleiche Ergebnisse. Die Werte gelten
pro Zustand. Die vier Doppelbelegungen kommen in beiden Vergleichen vor.
Die letzte Spalte zählt jede Anzeige dieser vier Formen genau einmal.

| Stand | Gewöhnliche Paare von 8 | Gleiche Schreibmarke von 12 | Verschiedene Anzeigen von 16 |
|---|---:|---:|---:|
| Nach freier Exploration, beide Gäste | 7 | 5 | 8 |
| Nach falschen Beispielen, 7811 | 0 | 8 | 8 |
| Nach falschen Beispielen, 7813 | 1 | 8 | 9 |
| 24 richtige Beispiele, 300 µs | 4 | 8 | 12 |
| 24 richtige Beispiele, 450 µs | 8 | 4 | 8 |

Bei 450 µs gelangen alle Doppelbelegungen und kein einziges mit
Leerzeichen aufgefülltes Einzelzeichen. Bei 300 µs wählten die
Schaltungen durchgehend a. Weil zwei der drei Anzeigen in der
festen Spalte nur ein sichtbares Zeichen enthalten, erreicht diese
konstante Antwort acht von zwölf Treffern. Keine Bedingung erfüllte
das Transferkriterium. Auch für die beiden bekannten Formen x und o
lagen die vier korrigierten Zustände bei zwei von zwei für die
gewöhnlichen Paare und je einem von drei bei gleicher Schreibmarke.

## Wie weit die Erklärung reicht

Die Leerzeichenkontrollen erzeugten je 80 Eingangsspikes. Die
Bildprüfung bestätigte das leere Zeichenfeld und die verschobene
Schreibmarke in 35 Pixel breiten Zellen. In allen 24 reinen
Leerzeichenproben wählte das Netz eine Taste. Bei einer gesonderten
Wiederholung aller 312 Fenster mit unverändertem Leerbild blieb es
immer still. Die Verschiebung der Schreibmarke genügt hier, um eine
Reaktion auszulösen. Bei sichtbaren Buchstaben könnten weitere
Bildmerkmale zur Wahl beitragen.

CheckEchoCursor.lean zeigt, dass eine feste Regel allein anhand der
Spalte bei perfekten Standardpaaren nur vier der zwölf gleich breiten
neuen Anzeigen richtig beantworten kann. Eine andere Regel könnte bei
allen 24 gewerteten Anzeigen erfolgreich sein, indem sie nur die
Wiederholung eines identischen Buchstabens erkennt. Sie scheitert an
xo. Auch ein perfektes Ergebnis würde daher allgemeines Zählen offenlassen.

## Reproduktion mit dem privaten Archiv

Ab `NERVA_Modell/research`. In beiden Aufnahmen zusammen wurden
312 eingefrorene Entscheidungen, 624 Motorpotenziale und 2.952
Geräteereignisse geprüft. Kein Lernschritt, keine Rückmeldung und
keine Vorführung. Die realen Aufnahmen enthalten 970 und 969
Kamerabilder ohne Wiederholungen.

```bash
set -euo pipefail
umask 077
LAB=../../Messungen/Symbolerwerb/08
OUT=$(mktemp -d "$LAB/cursor-check-XXXXXXXX")
for name in 7811-normal 7813-reverse; do
  python3 -m echo.cursor_audit "$LAB" "$name" > "$OUT/audit-$name.json"
done
python3 -m echo.cursor_score "$LAB" "$OUT/score"
python3 -m unittest echo.cursor_test echo.cursor_score_test echo.cursor_audit_test
```

Für neue Aufnahmen in einem frischen Archiv mit E8b, E8d und E8e
erzeugt der folgende Befehl für den [vorbereiteten Gast](E8-run.md)
einen neuen Unterordner in `cursor/`. Ein bestehender Lauf bleibt erhalten.

```bash
python3 -m echo.cursor ../../VM/debian13/grounding-lab "$LAB" 7811-normal
python3 -m echo.cinema_cursor "$LAB/cursor/7811-normal"
```
