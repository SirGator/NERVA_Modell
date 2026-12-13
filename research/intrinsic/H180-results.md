# H180 · Alle Unterrichtsfolgen von einem bis zu 64 Blöcken

[Fragestellung](H180.md) · [Vorwärtszählung](panel_order.py) · [Unabhängige Zählung](panel_runs.py) · [Tests](test_panel_order.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/1dd1ff2283cfd7812bf3d0922580ea803188a3ca/research/validation/CheckPanelOrder.lean)

**Selbst bei nachträglich optimal gewählter Reihenfolge erreicht
die lokale Regel höchstens sechs von acht passenden Abklingraten
je Menü.** Das gilt auch für unregelmäßige Folgen, bei denen
die Anzeige im Unterricht zwischen „Applications“ und „Apps“
wechselt. Beide Menüs zeigen dieselben Aufgaben mit denselben
Vorführtasten. Die Testansicht „Programs“ fehlt im Unterricht.

Wir erweitern die Rechnung aus [H179](H179-results.md) nach deren
Auswertung. Von den beobachteten Übergängen ausgehend prüfen wir
sämtliche 36 893 488 147 419 103 230 binären Folgen mit einer
Länge von 1 bis 64 Blöcken. Das ist die Größe des mathematischen
Suchraums. Im Gast wurden nur die in [H176](H176.md) beschriebenen
Blöcke ausgeführt. Die Testantworten gehen nicht in die Rechnung ein.

| Prüfmenü | Höchstens passende Raten | Erste Blockzahl mit diesem Wert | Eine Folge dafür |
|---|---:|---:|---|
| Applications | 6/8 | 16 | 16-mal Apps |
| Apps | 6/8 | 4 | dreimal Applications, einmal Apps |
| Programs | 6/8 | 2 | zweimal Apps |
| Alle drei zusammen | 18/24 | 20 | 20-mal Applications |

Bei „Programs“ liegt das Maximum bei fünf von acht für Länge 1
und Längen 10 bis 18. Bei 2 bis 9 und 19 bis 64 liegt es bei
sechs. Für z gibt es nur 72 Folgen, die alle vier Raten treffen.
Sie haben zwei bis neun Blöcke. Für p genügen in keiner der
Folgen weniger als 19 Blöcke. Ein solcher Konflikt spricht gegen
die Annahme, in diesem Lernstand fehle lediglich Übungszeit.

## Wie lässt sich dieser Suchraum vollständig zählen?

Zu Beginn zählt je nach erstem Menü entweder der A- oder der
B-Block am gemeinsamen H171-Stand. Danach verwenden wir die
gemessenen 48 Paare des jeweiligen Übergangs AA, AB, BA oder BB.
[H177](H177-results.md) beschreibt die Voraussetzungen. Bei
festen Übergängen genügt für die lokalen Summen das erste Menü
mit den vier Anzahlen. Die letzte Leiste ergibt sich aus der
Bilanz der Wechsel. Lean zeigt die Gleichheit der lokalen Ströme
unter diesen Voraussetzungen und die Erreichbarkeit der Klassen
durch schrittweises Anhängen beider Menüs.

Wir beginnen mit A und B und hängen an jede Klasse einmal A und
einmal B an. Beim Zusammentreffen gleicher Klassen werden deren
Häufigkeiten addiert. Die Zählung hält die Anzahl der Folgen als
unbeschränkte ganze Zahl fest. Die Auswertung nutzt 87 488 Klassen.
Die Signale einer Klasse werden einmal ausgewertet. Gleichheit
der Eingangssummen bei gemeinsamer Berechnung der Vorzeichen
wird direkt an den Zahlen geprüft.

Die unabhängige Rechnung betrachtet aufeinanderfolgende
Abschnitte gleicher Leiste. Gibt es m Vorkommen einer Leiste in
r solchen Abschnitten, dann wählen wir r−1 Trennstellen unter
m−1 möglichen Zwischenräumen. Bei einer fehlenden Leiste gibt
es genau eine leere Aufteilung. Das Produkt für beide Leisten
gibt bei festem Beginn und fester Abschnittszahl die Anzahl
der Folgen. Bis Länge 12 stimmt jede Klassenhäufigkeit mit
einer direkten Auflistung überein. Alle 256 Verteilungen der
Trefferzahlen beider Verfahren stimmen exakt überein.

Die Rechnung gilt für die lokale Wahl langsam oder schnell.
Über Erregungszeitpunkte, die Aktivität des gesamten Kerns
oder sichtbare Reaktionen nach längerem Lernen entscheidet
sie nicht. [H181](H181-results.md) behandelt die beliebig langen
Folgen ab 65 Blöcken.

## Nachrechnung

Aus `research` mit H176-Archiv D und privatem Ausgabeordner OUT

```bash
export OPENBLAS_NUM_THREADS=1
python -B -m intrinsic.panel_order "$D" "$OUT/order.json"
python -B -m intrinsic.panel_runs "$D" "$OUT/run-count.json"
python -B -m unittest intrinsic.test_panel_order
```

| Lokales Ergebnis | SHA-256 |
|---|---|
| order.json | `481c7c3bd91a6f37410eddd00715c0e47c58f2f49a763eacf7fdfa23897702f4` |
| run-count.csv | `98e20476694eac046d1cb0b92aebf48f724b50933bc70358661fcbe50247dd17` |
