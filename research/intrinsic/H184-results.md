# H184 · Hilft eine andere Schwelle für die lokale Mehrheit?

[Auswertung](majority_threshold.py) · [Tests](test_majority_threshold.py) · [Gastversuch](H183.md) · [Vorzeichenrechnung](H182-results.md) · [Lean zur Vollständigkeit](https://github.com/SirGator/NERVA_Math/blob/a5be5da21d930d5616203fb3b0b0dca2c0f2b42c/research/validation/CheckPanelThreshold.lean)

**Keine feste Anteilsgrenze trennt bei diesen acht Bildern den
Kopierauftrag am Satzende vom Warteauftrag am Satzende.**
Das gilt für jede der beiden Zellen p und z einzeln. Selbst
getrennte feste Schwellen für diese beiden Zellen könnten die
vier vollständigen Gruppen auf diesem Weg nicht herstellen.

Das ist eine nachträgliche Rechnung. Fest stehen die 288
Beobachtungen des Unterrichts, die acht Abfragebilder aus
H183, die erlernten Musterkontakte, die verzögerten Bildeingänge
und die Auslese mit Vorzeichen. Wir variieren die Erregung, die
beim Lernen in die lokalen Kontextzähler eingegangen wäre.
In der VM liefen die ursprüngliche Zählung und die strikte
Mehrheit. Die übrigen Schwellen wurden nur rechnerisch untersucht.

## Warum der Vergleich alle Schwellen erfasst

Seien a die Zahl der momentan aktiven Muster und z die Zahl der
Treffer unter diesen Mustern für eine bestimmte Zelle. Für ein
gemeinsames θ zwischen null und eins wird genau dann eine Eins
verbucht, wenn z > θ · a. Bei Stille gilt a = z = 0. Bei
Gleichstand gilt die Bedingung ebenfalls nicht.

In Lean beweisen wir, dass der gesamte Verlauf der Erregung an
einem der endlich vielen linken Randwerte auftritt. Wir nehmen
null sowie alle beobachteten Brüche z/a mit positivem Nenner.
Zu jedem reellen θ gibt es unter den Kandidaten einen größten
Wert kleiner oder gleich θ. Er erhält jede strikte Entscheidung.
Am Randwert p/q genügt die ganzzahlige Prüfung p · a < z · q.
Das gilt für beliebige endliche Indexmengen, insbesondere für
Fenster und Zellen gemeinsam.

Hier ergeben sich nach dem Kürzen 25 Bereiche für die zwei
Zellen zusammen. Die Zahl ist eine Auswertung der Messdaten.
Wir vergleichen die ganzzahlige Erregungsfolge am linken Rand
mit einem zweiten Bruchvergleich in der Mitte. Zusätzlich
stimmen die Stromberechnung nach Fensterbeiträgen aus H182 und
die direkte Kontaktrechnung für jede Grenze überein. Für die
beiden realen Versuchsbedingungen sind alle gespeicherten
Kontextzähler und alle Vorhersagen für 29 Zellen reproduziert.

## Ergebnisse auf den Just- und Next-Bildern

Ein Plus steht für einen Strom ab null, also langsames Abklingen.
Ein Minus steht für schnelles Abklingen. Die Zielreihenfolge
lautet jeweils + − + −. Die ersten beiden Aufgaben stellen
den Auftrag voran, die anderen beiden ans Ende. Benachbarte
Schwellenbereiche mit gleichen Vorzeichen sind zusammengefasst.

| θ | Bereiche | p · Just | p · Next | z · Just | z · Next | Passend /16 |
|---|---:|---|---|---|---|---:|
| [0, 25/52) | 14 | −−−− | −−−− | −−−− | −−−− | 8 |
| [25/52, 50/93) | 1 | +−−− | +−−− | +−−− | +−−− | 12 |
| [50/93, 70/107) | 2 | ++++ | ++++ | ++++ | ++++ | 8 |
| [70/107, 2/3) | 1 | ++++ | ++++ | ++++ | −−−− | 8 |
| [2/3, 1] | 7 | ++++ | ++++ | ++++ | ++++ | 8 |

Die getestete Mehrheit ½ liegt im einzigen Bereich mit zwölf
passenden Raten. Seine beiden Grenzen sind die Anteile 50/104
und 50/93 beim Löschen von q und k. Wie in H182 ziehen wir
die Erregungsbeiträge der Löschungen einzeln ab, ohne die
Bildeingänge oder die Länge zu ändern. Ohne k-Löschungen sind
alle Raten langsam. Ohne n-Löschungen hat nur der erste
Just-Auftrag eine langsame Rate für beide Zeichen. Es bleiben
zehn passende Raten. Im Gegensatz zur Nachrechnung auf den
Now-Bildern bleibt hier also ein Unterschied bestehen.
Die b- und q-Löschungen tragen zur Mehrheit nichts bei.

## Erste freie Wahl bei den tatsächlichen Versuchen

Für die 32 Prüfungen aus H183 halten wir jeweils die vorhandenen
Motorzustände und gemessenen Ankünfte bis zur ersten freien Wahl
fest. Das [Verfahren H168](H168-results.md) zählt die möglichen
Ratenbelegungen exakt. Fixieren wir nur die Rate der Zelle des
vorgeführten Zeichens im Fenster seiner Anzeige, verbleiben
jeweils 2⁸⁶ Belegungen. In allen 32 Fällen führt langsamer
Abbau für sämtliche übrigen Belegungen zur richtigen
Buchstabentaste, schneller Abbau für alle zur Pause. Bei keiner
aktiven Ausgabe gab es Gleichstand. Der Wechsel dieser einen
Rate kehrt die erste Wahl 32-mal um.

Das ist eine getrennte Motorrechnung. Der Beweis über die
Schwellen macht keine Aussage darüber, welche Motorzustände
bei einem anderen Lernverlauf entstehen würden. Für einen
weiteren Versuch ist es sinnvoll, die Bildgeschichte und
die Darstellung der Satzstellung getrennt zu untersuchen.
Ein bloßes Nachstellen der Anteilsgrenze bei unveränderten
Beobachtungen reicht für die geforderte lokale Trennung nicht.

## Wiederholung

D bezeichnet H183 neben den geprüften Vorgängerarchiven.
OUT ist ein neuer Dateipfad außerhalb des Gastversuchs.

```bash
export OPENBLAS_NUM_THREADS=1
python -B -m intrinsic.majority_threshold "$D" "$OUT"
python -B -m unittest intrinsic.test_majority_threshold
cd ../../NERVA_Math
lake env lean -j2 -DwarningAsError=true research/validation/CheckPanelThreshold.lean
```

SHA-256 der lokalen Auswertung
`ffaffa73f05e1c3d17ca2607ef1e351c9de0d2b16d9e685f7945c8ab3388e8fe`.
