# E8c · Reihenfolge beeinflusste Verbindungen und Übungsantworten

**Alle acht Reihenfolgen endeten im selben Antwortmuster.** Auf x,
xx, o und oo wählten beide Netze immer a. Die beiden eigenen
Buchstabeneffekte a und d kopierten sie richtig. Die Reaktion auf x
war damit wieder richtig, die auf xx blieb falsch. Keine Blocklänge
erfüllte das [vorab festgelegte Kriterium](E8c.md).

## Was sich während der Demonstration änderte

Jede Gruppe sah genau sechsmal x mit a und sechsmal xx mit d.
Die Zahl gilt für jeden Gast. Der Startzustand war je Gast in allen
acht Gruppen identisch. Bei xN standen N gleiche Beispiele am Anfang,
beginnend mit x, bei yN entsprechend mit xx. Die Zahlen in der Tabelle
gelten jeweils für beide Gäste einzeln.

| Reihenfolge | Eigene Antworten in der Übung | Passend von 12 | Gelernte Verbindungen | Blind x und xx von 4 | Nach freier Übung von 4 |
|---|---|---:|---:|---:|---:|
| x1 | adaaaaaaaaaa | 7 | 345 | 2 | 2 |
| y1 | daaaaaaaaaaa | 7 | 345 | 2 | 2 |
| x2 | aadaaaaaaaaa | 7 | 345 | 2 | 2 |
| y2 | daaaaaaaaaaa | 7 | 345 | 2 | 2 |
| x3 | aaadaaaaaaaa | 7 | 345 | 2 | 2 |
| y3 | daaaaaaaaaaa | 7 | 345 | 2 | 2 |
| x6 | aaaaaaaaaaaa | 6 | 287 | 2 | 2 |
| y6 | daaaaaaaaaaa | 7 | 345 | 2 | 2 |

In sieben Reihenfolgen reagierte das Netz beim ersten Beispiel für
xx mit d. In x6 erschien dieses Beispiel nach sechs Übungen mit x.
Dann blieb selbst die erste Reaktion auf xx bei a. Die vier mit xx
beginnenden Reihenfolgen hatten je Gast dieselben Gewichte an allen
gelernten Verbindungen. Bei x6 gegenüber jedem der sieben übrigen
Zweige waren 58 Verbindungen nur auf einer Seite vorhanden. Insgesamt
unterschieden sich 119 Gewichtswerte, wenn fehlende Verbindungen mit
null angesetzt werden. Gleiche Blindantworten verdecken hier messbare
Unterschiede in der Entwicklung.

In NERVA_Math prüft CheckEchoOrder.lean den gleichen Umfang und die
acht unterschiedlichen Folgen. Außerdem zeigt es, dass globale
Unabhängigkeit von der Reihenfolge bei deterministischen Übergängen
deren Vertauschbarkeit für jeden Zustand voraussetzt und umgekehrt.
Die acht Versuche erfassen nur einen Teil aller ausgeglichenen
Reihenfolgen. Sie erlauben keine Aussage über beliebige Lernverläufe.

## Welche Ergebnisse direkt im Gast entstanden

Die [Aufnahme](order.py) umfasst zwölf Übungen und zwölf sofortige
Blindproben je Zweig. Die [Kontrolle](order_audit.py) bestätigte die
16 gespeicherten Zustände, alle 768 Motorpotenziale und sämtliche
384 Eingabebilder für die Reize. In den zwei Aufnahmen gab es 1.290
und 1.294 Kamerabilder ohne Wiederholungen. Die Referenzen x1 in 7811
und y1 in 7813 reproduzierten den jeweiligen Zweig D aus [E8b](E8-results.md)
einschließlich der vollständigen neuronalen Messwerte und Speicherstände.

Für die letzte Spalte führte der [Nachlauf](order_score.py) jeden
gespeicherten Lernstand mit 32 weiteren freien Entscheidungen fort.
Für die neue motorische Wahl wurde jeweils das zugehörige Bild aus
der ursprünglichen Kalibrierung eingesetzt. Alle Zweige desselben
Gastes erhielten die gleichen Hintergrundimpulse. Die Referenzzweige
reproduzierten die tatsächlichen freien Übungen einschließlich ihrer
Endzustände und anschließenden Blindantworten. Die übrigen späteren
Proben sind Offline-Ergebnisse. In allen Fällen ergaben sich bei o
und oo sofort und später zwei von vier, bei a und d vier von vier
Treffern.

## Reproduktion

Unter `NERVA_Modell/research` mit dem privaten Messarchiv. Zur erneuten
Aufnahme werden die [vorbereiteten Gäste](E8-run.md) benötigt. Für die
Prüfung genügen die gespeicherten Aufnahmen. Das Ausgabeverzeichnis für
die Nachläufe muss neu sein.

```bash
set -euo pipefail
umask 077
LAB=../../Messungen/Symbolerwerb/08
OUT=$(mktemp -d "$LAB/order-check-XXXXXXXX")
for name in 7811-normal 7813-reverse; do
  python3 -m echo.order_audit "$LAB/long/$name" "$LAB/order/$name" \
    --binary "$LAB/echo" > "$OUT/audit-$name.json"
done
python3 -m echo.order_score "$LAB" "$OUT/retention"
python3 -m unittest echo.order_test echo.order_audit_test
```

Beispiel für eine neue Aufnahme und den anschließenden privaten
Filmexport auf dem vorbereiteten ersten Gast.

```bash
python3 -m echo.order ../../VM/debian13/grounding-lab \
  "$LAB/long/7811-normal" "$OUT/7811-normal" --binary "$LAB/echo"
python3 -m echo.cinema_order "$OUT/7811-normal"
```
