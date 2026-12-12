# E9a · Die kurze Korrektur tritt erneut auf

Nach dem fünften aufgefüllten Einzelzeichen gelangen in beiden
Debian-Gästen und beiden Startreihenfolgen **24 von 24 früheren
Anzeigen und 23 von 28 neuen**. Das bestätigt den früher nur
nachgerechneten Zwischenstand in einer Aufnahme am echten Gast.
Beim anschließenden Unterricht gingen die richtigen Antworten auf
alle vier neuen Doppelzeichen und die zwölf Mischpaare verloren.

[Vorabfestlegung](E9a.md) · [Aufnahme](mixed.py) ·
[Kontrolle](mixed_audit.py) · [Freier Nachlauf](mixed_score.py) ·
[Größenvergleich](E9b.md)

## Unterschiedliche Buchstaben

Die zwölf Mischpaare sind alle geordneten Folgen aus zwei verschiedenen
Buchstaben aus b, e, k und w. Sie sollen dieselbe Taste wie bb oder ee
auslösen. Die Einzelpositionen umfassen den Buchstaben allein und
beide Möglichkeiten, eine zweite Stelle mit einem Leerzeichen zu füllen.

| Aufgefüllte Einzelzeichen im Unterricht | Neue Einzelpositionen | Neue Doppelzeichen | Ungleiche Paare | Frühere Anzeigen | Eigene Effekte |
|---:|---:|---:|---:|---:|---:|
| 5 | 10/12 | 3/4 | 10/12 | 24/24 | 2/2 |
| 12 | 12/12 | 0/4 | 0/12 | 19/24 | 2/2 |

Jede Zeile gilt für jeden der vier Verläufe einzeln. Nach fünf
Einzelbeispielen waren b, b gefolgt von b, k mit folgender Leerstelle,
be und bk falsch. Bei eb und kb gelang die Reaktion. Beim Vertauschen
der beiden Buchstaben bleiben je nach Paar 48 bis 56 der 80
Eingangskanäle gleich. Alle 56 Anzeigen hatten unterschiedliche
sensorische Muster. Die zwei reinen Leerzeichenproben sind unbewertet.

CheckEchoMixed.lean in NERVA_Math grenzt zwei Erklärungen ein. Eine
Wahl allein nach der Spaltenzahl erreicht höchstens 20 der 28 Treffer.
Auch wer bei zwei Stellen nur die Gleichheit der beiden Inhalte
unterscheidet, kann selbst bei beliebiger Antwort auf eine einzelne
Stelle höchstens 20 erreichen. Der frühe Stand überschreitet diese
Grenzen. Die Ergebnisse reichen für das Kriterium 28/28 nicht aus.
Andere visuelle Merkmale können die Aufgabe weiterhin erleichtern.

## Was freie Übung veränderte

Im Nachlauf erhielt das Netz ausschließlich die aufgezeichnete Wirkung
der jeweils selbst gewählten Taste. In allen vier frühen Zweigen war
nach 32 weiteren Fenstern noch jede Antwort gleich. Nach 128 war be
richtig, nach 512 blieb es dabei. Die 24 früheren Treffer blieben
erhalten. Die späten Zweige reagierten bis 128 unverändert. Nach 512
gelang zusätzlich ke in beiden Gästen sowie kw in 7811.

| Zeitpunkt ab dem jeweiligen Lernstand | 7811 früh | 7813 früh | 7811 spät | 7813 spät |
|---|---:|---:|---:|---:|
| Im Gast | 23 | 23 | 12 | 12 |
| Nach 32 freien Fenstern | 23 | 23 | 12 | 12 |
| Nach 128 | 24 | 24 | 12 | 12 |
| Nach 512 | 24 | 24 | 14 | 13 |

Werte von 28 je Anfang. Bei Beginn mit einem Einzelzeichen lag der
erste Prüfpunkt nach neun Vorführungen, bei Beginn mit xx nach zehn.
Die spätere Prüfung lag jeweils nach 24. Alle freien Intervalle gehören
zu einem getrennten Offline-Nachlauf. Die freie Folge wurde jeweils
ohne Einfluss der eingefrorenen Proben fortgesetzt. Ein Fenster zählt
auch bei fehlender Taste oder fehlendem neuem Hintergrundimpuls.

## Technische Kontrolle und Grenzen

Die 544 realen Entscheidungen umfassen 448 Blindproben und 96
Vorführungen. Die Prüfung umfasst die 1.088 Motorpotenziale,
5.424 Geräteereignisse und 3.843 Kamerabilder. Beide Trainingsfolgen
reproduzierten die Lernverläufe aus [E8g](E8g-results.md) samt
Zwischenständen und endgültigen Speicherständen. Die früheren
Blindbilder wurden auch in der neuen Reihenfolge geprüft.
Die zusätzlichen Formen wurden erstmals hier verwendet. Die beiden
Ausgangsnetze und die Auswahl der frühen Dosis liegen schon in der
Vorgeschichte der Studie. Der Nachweis betrifft diese konkreten
Ausgangszustände.

## Reproduktion mit dem privaten Archiv

Ab `NERVA_Modell/research`. Das Programm für die beiden Aufnahmen
ist die archivierte Version `08/echo-space` aus 51d287b. Die
Steuerung stammt aus 5d60e14. Für eine neue Aufnahme muss der
[vorbereitete Gast](E8-run.md) laufen. Das Archiv mit den früheren
Versuchen braucht dafür einen freien Ausgabepfad unter `09/`.

```bash
set -euo pipefail
umask 077
LAB=../../Messungen/Symbolerwerb
OUT=$(mktemp -d "$LAB/mixed-check-XXXXXXXX")
for name in 7811-normal 7813-reverse; do
  python3 -m echo.mixed_audit "$LAB" "$name" > "$OUT/audit-$name.json"
done
python3 -m echo.mixed_score "$LAB" "$OUT/retention"
python3 -m unittest echo.mixed_test echo.mixed_audit_test
```

Aufnahme und anschließender lokaler Filmexport für den ersten Gast.

```bash
python3 -m echo.mixed ../../VM/debian13/grounding-lab "$LAB" 7811-normal
python3 -m echo.cinema_mixed "$LAB/09/7811-normal"
```
