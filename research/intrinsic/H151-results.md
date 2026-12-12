# H151 · Die ursprüngliche Buchstabenform war für diese Wahl entbehrlich

[Plan](H151.md) · [Berechnung](context_raster.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/22fe6f5049b61d4b57365256ba4fde9213e53ca5/research/validation/CheckLocalRaster.lean) · [H149](H149-results.md)

Wir haben in Kopien der Sensorbilder die Pixel der Auftragszeile
innerhalb jedes Helligkeitsfelds nach Farbe geordnet. Das verschiebt
die ursprünglichen Buchstabenstriche. Die Helligkeitsverteilung
über die 4096 Felder bleibt weitgehend erhalten. **Alle 24 ersten
freien Wahlen blieben gleich.**

| Eingabe | Übereinstimmung mit der ursprünglichen Wahl | Mit der Wahl zum jeweiligen Gegenauftrag |
|---|---:|---:|
| Unverändert | 24/24 | 8/24 |
| Nach Farbe sortiert | 24/24 | 8/24 |
| Gegenauftrag nach Farbe sortiert | 8/24 | 24/24 |

Bei gleicher Vorlage W oder X unterschieden sich die ursprünglichen
Wahlen unter den beiden Aufträgen in 16 der 24 gerichteten Vergleiche.
In allen 16 wechselte die Entscheidung mit dem sortierten Gegenauftrag.
Bei den acht übrigen Vergleichen waren beide Wahlen schon vorher
gleich. Das waren die kurzen Formulierungen. Die beiden Richtungen
eines Paars gehören zusammen. Wir haben zwölf Paare aus zwei
verwandten Fortsetzungen des Netzes.

## Welche Messwerte sind gleich geblieben?

- Je Sensorbild änderten sich 4248 bis 9836 Pixel. Die RGB-Tripel
  blieben in jedem betroffenen Feld vollständig erhalten.
- In der tatsächlichen Gleitkommarechnung änderten sich je Bild
  42 bis 91 Grauwerte. Der größte Betrag war kleiner als 0,000000254.
  Nach der Ganzzahlumwandlung für die lokalen Kontakte änderte sich
  bei keinem der 72 sortierten Bilder auch nur ein Helligkeitswert.
- Die lokale Erregung an den Musterkontakten änderte sich beim
  ersten Bild in allen 24 Fällen. Beim Anzeigen und Entfernen der
  Vorlage stimmte sie wieder vollständig mit dem Original überein.
  Die Umordnung war also für einen Teil der Sensorik erkennbar.
- Die 29 Ablesewerte der neu gelernten Kontakte stimmten in allen
  drei Fenstern der 24 Folgen mit den Originalwerten überein. Für
  die sortierte Gegenanweisung stimmten sie mit denen des jeweiligen
  Gegenauftrags überein.

Die Rechnung in Lean zeigt, dass lokale Permutationen die exakte
Summe und den abgerundeten ganzzahligen Mittelwert jedes Felds
erhalten. Für ausschließlich davon abhängige deterministische
Leser folgt eine Grenze der Unterscheidbarkeit. Bei NERVA gibt
es zusätzlich ein Musterfeld für Änderungen auf dem gesamten
Bildschirm. Deshalb waren die Messungen am vollständigen Netz nötig.

## Aussage und Grenzen

Die passenden Antworten auf eine neue Formulierung in H149 sind
mit einem groben visuellen Zusammenhang vereinbar. Der Versuch
zeigt weder die alleinige Ursache der Wahl noch ein Verständnis
von Wörtern. Die geordnete Darstellung erhält positionsabhängige
Information über die Menge und Farbe der Schrift. Ein nächster
Test sollte die Zuordnung zwischen Bedeutung und sichtbarem
Muster gezielt variieren, etwa durch wechselnde Schriftgrößen,
Positionen und mehrere Beispiele derselben Bedeutung.

Wir rechneten die beiden passend unterrichteten Zweige ohne
Rückschreiben nach. Für 24 Originale und je zwei Eingriffe
wurden 216 Fenster berechnet. Die 72 unveränderten Fenster
reproduzierten alle protokollierten neuronalen Messwerte und
Wahlen. Der höchste gemessene Prozessbedarf war 430804992 Byte.
Die Gegenproben endeten mit der ersten freien Entscheidung.
Es gab keine neuen VM-Tasten oder neuen Kamerabilder. Die
Originale sind im H149-Film enthalten.

## Reproduktion

Mit dem geprüften [H149-Archiv](H149-reproduction.md) aus
NERVA_Modell/research aufrufen. Das Ziel muss neu sein.

```bash
systemd-run --user --scope -p MemoryMax=8G -p MemorySwapMax=0 -p CPUQuota=1000% \
    python -B -m intrinsic.context_raster "$ROOT/H149" "$ROOT/H151.json"
python -B -m unittest intrinsic.test_context_raster
```
