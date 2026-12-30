# Wie viel bringt die Motorschwelle auf bekannten Bildern?

Die kalibrierte gemischte Messung trifft auf geübten Zeichen
11.116 von 11.760 Entscheidungen und bleibt bei ungeübten Zeichen
8.792 von 8.820 Mal still. Mit der vorherigen gemeinsamen Schwelle
lag sie bei 11.060 und 7.224. Die Änderung betrifft hier vor
allem die falschen Bewegungen bei unbekannten Zeichen.

[Plan](GLYPH_PLAN.md) · [Berechnung der Schwellen](GLYPH_THRESHOLDS.md) ·
[Versuch](retinal_calibrated.py) · [Messdaten](results/retinal-calibrated.jsonl.xz) ·
[Auswertung](results/retinal-calibrated-estimates.json.gz) ·
[Nachrechnung](audit_retinal_calibrated.py)

## Der Rang hängt von der Einstellung ab

Wir rotieren alle 35 Möglichkeiten, vier von sieben Zeichen
zu üben. Eine neue Größe, ein Wechsel von Größe und Schrift
sowie ein fetter Schnitt liefern die Prüfungen. Je Zeichen und
Ansicht gibt es 28 Aufgaben mit beiden Reihenfolgen, beiden
Fragen und beiden Bedeutungen. Das Mittel gewichtet richtige
Bewegungen und korrektes Schweigen bei ungeübten Zeichen gleich.
Eine uneindeutige Bewegung ist in beiden Rollen ein Fehler.

| Messung | Mittel bei 0,225 bis 0,370 | Eigene Schwellen | Bewegung | Stille | Neues Mittel | Vollständige Fälle / 630 |
|---|---:|---|---:|---:|---:|---:|
| Lokal | 86,71 % | 0,235 bis 0,380 | 91,43 % | 86,98 % | 89,21 % | 526 |
| Eine Karte | 77,14 % | 0,295 bis 0,440 | 93,57 % | 99,68 % | 96,63 % | 550 |
| Zwei breite Karten | 68,61 % | 0,290 bis 0,435 | 82,62 % | 86,67 % | 84,64 % | 439 |
| Zwei schmale Karten | 93,89 % | 0,240 bis 0,385 | 90,48 % | 100,00 % | 95,24 % | 510 |
| Gemischte Karten | 87,98 % | 0,260 bis 0,405 | 94,52 % | 99,68 % | 97,10 % | 562 |

Die beiden schmalen Karten führten bei der gemeinsamen Schwelle.
Mit eigener Schwelle bleiben sie bei allen ungeübten Zeichen still,
verlieren aber 504 richtige Bewegungen gegenüber der gemeinsamen
Einstellung. Ein vollständiger Fall verlangt alle 24 richtigen
Entscheidungen eines geübten Paars mit seinen Leerpositionen.
Alle fünf Netze leiten den ausgewählten Eingang bei geübten und
ungeübten Zeichen vollständig weiter und bleiben in allen
2.940 Fällen einer leeren Zielposition pro Messung still.

## Prüfung im Netz

In 175 Durchläufen mit zwei Bedeutungen trainieren wir jede
Schaltung neu mit den vorher ausgewählten Schwellen. Die
Lernimpulse, Gewichtsgrenzen und drei Gruppen gelernter
Verbindungen sind mit der [Ausgangsserie](results/retinal-roles.jsonl.xz)
identisch. Dasselbe gilt für die interne Bildauswahl beim Abruf.
Alle 117.600 motorischen Entscheidungen einschließlich Gleichstand
und Schweigen stimmen mit der [Vorhersage aus den Reizstärken](retinal_thresholds.py)
überein. Die Nachrechnung prüft zusätzlich 34.026.841 Impulse und
16.128.000 lokale Aktualisierungen.

Für die Kalibrierung und die Wiederholung im Netz wurden dieselben
Bilder und Starts verwendet. Die Übertragung der festgelegten
Schwellen prüfen wir getrennt an zwei Gruppen neuer Buchstaben.

~~~sh
cd research
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/retinal-calibrated
python3 -B -m sensory_model.retinal_calibrated "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_retinal_calibrated "$p.jsonl.xz" "$p-estimates.json.gz"
~~~
