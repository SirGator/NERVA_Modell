# E8d · Gelungene Vorführung und eigenständiger Abruf

Mit 450 oder 600 µs Abstand passten **alle zwölf Antworten während
der Übung**. Ohne Vorführung blieben im Anschluss beide Zuordnungen
vertauscht. In der Kontrolle bei 300 µs gelangen während der Übung
nur sieben Antworten. Dort war x anschließend wieder richtig.
Die Übungsleistung allein würde hier zur falschen Auswahl eines
Unterrichtsverfahrens führen.

[Versuchsplan](E8d.md) · [Steuerung](spacing.py) ·
[Prüfung](spacing_audit.py) · [Erhalt](spacing_score.py) ·
[Fortsetzung bis 36 Beispiele](E8e.md)

## Warum wir den Abstand untersucht haben

Die [Nachrechnung](order_drive.py) der früheren [E8c-Aufnahmen](E8c-results.md)
trennt die Beiträge der beiden Bildänderungen. Bei xx mit d sprachen
je 80 Sensoren auf den Reiz und das Beispiel an. 19 gehörten zu beiden
Gruppen und feuerten nur beim Reiz. Bei x mit a waren es 52. Die
Refraktärzeit ließ anschließend bei d 61 und bei a 28 neue Impulse zu.

Über alle 96 Vorführungen von xx mit d überwog unter den 61 reinen
Reizsensoren der Beitrag zu a. Bei den 61 reinen Beispielsensoren
überwog der Beitrag zu d. Beim ersten xx wählten 14 der 16 Zweige d,
beim zweiten alle a. Die Differenz der Potenziale für d und a sank
zwischen den beiden Versuchen um 2,495 bis 4,003 Einheiten. Ein
wichtiger Anteil ging auf die letzte vertauschte xx-Vorführung
zurück. Die damals bestätigten Verstärkungen für a wurden erst beim
nächsten Eintreffen auf der jeweiligen Verbindung abgerechnet. Dieser
Impuls wurde noch mit dem alten Gewicht übertragen. Erst ein weiterer
Impuls übertrug das erhöhte Gewicht. Die getrennte Rechnung aus den
Spikes reproduzierte alle 384 Motorpotenziale der Übungsfenster exakt.

## Daten aus beiden Gästen

Jede Tabellenzeile gilt einzeln für beide Anfänge in beiden Gästen.
Die beiden Zeichen eines Antwortpaares stehen in der Reihenfolge
ein Zeichen, zwei Zeichen. Jede Blindantwort trat zweimal auf. Die
Antwortpaare waren nach 32 freien Fenstern im Nachlauf unverändert.

| Abstand in µs | Übung von 12 | Blind auf x und xx | Treffer von 4 | Blind auf o und oo | Verbindungen mit Lernregel |
|---:|---:|---|---:|---|---:|
| 50 | 0 | d, a | 0 | d, a | 280 |
| 150 | 6 | a, a | 2 | a, a | 287 |
| 300 | 7 | a, a | 2 | a, a | 345 |
| 450 | 12 | d, a | 0 | a, a | 338 |
| 600 | 12 | d, a | 0 | a, a | 338 |

Die eigenen Effekte a und d lösten durchgehend die passenden Tasten aus.
Das Ziel von vier richtigen Antworten auf x und xx erreichte kein
Abstand. Ohne Hilfe war xx auch in keiner der eingefrorenen Zwischenproben
nach einzelnen Beispielen richtig. Der Abruf von x gelang bei 150 und
300 µs ab der elften oder zwölften Vorführung. Bei o und oo ergab sich
kein Zugewinn gegenüber dem fehlerhaften Ausgangszustand mit zwei von
vier Treffern. Im kürzesten Abstand ging zudem die richtige Antwort
auf o verloren.

Die beiden Aufnahmen umfassen je 240 Fenster und je 1.969 Kamerabilder
ohne Wiederholungen. Die Prüfung reproduzierte alle 960 Motorpotenziale.
Die vier Kontrollzweige bei 300 µs entsprechen einschließlich Speicherstand
den beiden Einerfolgen pro Gast in E8c. Der reale Abstand der
Bildaufnahmen lag je nach Bedingung zwischen 189 und 746 ms. Die
Modelluhr bestimmt die neuronale Wirkung. Diese Versuche erlauben
keine Aussage über optimale Wartezeiten in Echtzeit.

In NERVA_Math prüft CheckEchoSpacing.lean für alle fünf Abstände
die Refraktärbedingung und die Zeit bis zur möglichen Kopplung an
die eigene Handlung. Bei gleichbleibenden Beiträgen fällt der Faktor
des Reizes mit längerem Abstand. Die Rangfolge zweier Potenziale kann
dadurch bei späteren zusätzlichen Eingängen wechseln. Diese Rechnung
verwendet reelle Zahlen. Die Messprüfung verwendet zusätzlich die
Rundung der Simulation.

## Reproduktion mit dem privaten Archiv

Ab `NERVA_Modell/research`. Für die ursprünglichen E8b- und E8c-Aufnahmen
bleibt `echo` die Referenz. `echo-space` ist der erweiterte Lernmodus
aus dem Quellstand 51d287b. Die Wiederholungen nutzen ausschließlich
die dokumentierten Bildfolgen und den Effekt der jeweils selbst
gewählten Taste. Der freie Nachlauf und die Zwischenproben sind
gesonderte Offline-Rechnungen. Die Filme zeigen die Übung und die
anschließenden zwölf Blindproben im jeweiligen Gast.

```bash
set -euo pipefail
umask 077
LAB=../../Messungen/Symbolerwerb/08
OUT=$(mktemp -d "$LAB/spacing-check-XXXXXXXX")
for name in 7811-normal 7813-reverse; do
  python3 -m echo.order_drive "$LAB/long/$name" "$LAB/order/$name" \
    --binary "$LAB/echo" > "$OUT/drive-$name.json"
  python3 -m echo.spacing_audit "$LAB" "$name" > "$OUT/audit-$name.json"
done
python3 -m echo.spacing_score "$LAB" "$OUT/retention"
python3 -m unittest echo.order_drive_test echo.spacing_test echo.cinema_spacing_test
```

Beispiel für einen neuen Versuch im [vorbereiteten Gast](E8-run.md).

```bash
python3 -m echo.spacing ../../VM/debian13/grounding-lab \
  "$LAB/long/7811-normal" "$OUT/7811-normal" \
  --binary "$LAB/echo-space" --original "$LAB/echo"
python3 -m echo.cinema_spacing "$OUT/7811-normal"
```
