# Wenn die richtige Bewegung unter der Schwelle bleibt

Beim fetten k der [beiden neuen Zeichengruppen](glyph_roles.md)
bleibt das Netz bei allen 560 Aufgaben mit geübtem Ziel still.
Trotzdem erhält in jeder dieser Aufgaben gerade die passende
Motorgruppe den stärksten Reiz. Senken wir die unteren und oberen
Schwellen von 0,260 und 0,405 auf 0,220 und 0,365, gelingen alle
560 Entscheidungen. Bei ungeübtem fettem k bleiben mit beiden
Schwellen alle 420 Antworten still.

[Versuch](glyph_release.py) · [Daten](results/glyph-release.jsonl.xz) ·
[Auswertung](results/glyph-release-estimates.json.gz) ·
[Nachrechnung](audit_glyph_release.py)

## Wie wir den Zugriff prüfen

Der Versuch ist eine nachträgliche Diagnose. Wir wählen die
untere Schwelle anhand der Spannungen beim fetten k. Sie ist
deshalb kein unabhängig ermittelter Leistungswert. Aus den
gelernten Gewichten, den Abständen und den Impulsen der
Bildauswahl berechnen wir für jede Motorzelle ihre Erregung.
Bei der Zelle mit der niedrigsten Schwelle im richtigen
Bewegungsfeld liegt sie zwischen 0,22248 und 0,23300.
Das stärkste entsprechende Signal einer anderen Gruppe erreicht
höchstens 0,18348.

Für beide Zeichengruppen wiederholen wir alle 70 Starts mit
beiden Fragebedeutungen im nativen Netz. Die Schwellen sind
hier bereits beim ersten Lernschritt verändert. Die
Lernimpulse, alle gespeicherten Gewichte, die Protokolle der
Gewichtsbegrenzung und die innere Auswahl zum Zeitpunkt der
Weiterleitung sind exakt dieselben wie im Ausgangsversuch.
Die aus dessen Gewichten berechneten Entscheidungen bei der
niedrigeren Schwelle stimmen in **47.040 von 47.040** Fällen mit
der neuen Messung überein.

## Der Preis der niedrigeren Schwelle

| Zeichen | Untere Schwelle | Bewegung / 11.760 | Stille / 8.820 | Gleichstände bei ungeübten Zielen | Fälle / 630 | Mittel |
|---|---:|---:|---:|---:|---:|---:|
| adklotv | 0,260 | 10.248 | 6.748 | 0 | 479 | 81,83 % |
| adklotv | 0,220 | 11.396 | 4.116 | 532 | 591 | 71,79 % |
| benpqsz | 0,260 | 11.704 | 6.860 | 84 | 624 | 88,65 % |
| benpqsz | 0,220 | 11.620 | 4.172 | 336 | 615 | 73,06 % |

Bei ungeübtem Ziel gilt jeder Impuls als Fehler, auch ein
Gleichstand. In der ersten Gruppe verlieren wir 2.632 Fälle
von Stille, während 1.148 richtige Bewegungen hinzukommen.
In der zweiten Gruppe sinkt auch die Zahl richtiger Bewegungen.
Eine pauschale Absenkung eignet sich hier nicht.

Die Diagnose belegt eine abrufbare Zuordnung für diese
Prüfvorlage bei identischem gelerntem Zustand. Die fette
Ansicht wurde nie geübt. Eine frühere erfolgreiche Antwort
auf genau dieses Bild vor einer Lernstörung ist daher nicht
nachgewiesen. Den Einfluss von **Weiterlernen** auf das
Wiederfinden früherer Antworten untersucht der
[gezielte Tausch von Kontakten](exchange_confirmation.md).

~~~sh
cd research
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/glyph-release
python3 -B -m sensory_model.glyph_release "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_glyph_release "$p.jsonl.xz" "$p-estimates.json.gz"
~~~
