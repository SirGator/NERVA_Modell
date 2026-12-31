# Macht ein stärkeres Gewicht den Kontakt einflussreicher?

**Ein größeres Gewicht erhöht den kurzfristigen Einfluss häufig. Es liefert keine verlässliche Rangfolge der Kontakte.**

Explorative Gegenprobe zum [Versuchsplan](INTRINSIC_PLAN.md). C behält die Gewichte des gemeinsamen
Ausgangszustands. E lernt mit der 200-ms-Spur. Beide verwenden dieselbe kurzzeitige Freisetzung der
Sehkontakte. Ein Vergleich der beiden Netze vermischt Änderungen der untersuchten Synapse mit den
übrigen Gewichten und der neuronalen Vorgeschichte.

## Drei Vergleiche

* **Blockade in C und E**. Für dieselben Kontakt-IDs jeweils die intakte Antwort mit der blockierten
  vergleichen. Der Eingriff sperrt neue Übertragungen und entfernt bereits unterwegs befindliche
  Impulse der ausgewählten Kontakte. Eine leere Blockade muss die Referenz exakt reproduzieren.
* **Altes Gewicht in E**. In einer weiteren E-Kopie nur den Betrag des ausgewählten Gewichts auf
  seinen C-Wert setzen. Unterwegs befindliche Impulse behalten ihre ursprüngliche Amplitude.
  Beide E-Versionen gegen dieselbe blockierte E-Kopie messen. Die Differenz der Abstände zeigt,
  wie sich der Einfluss bei ansonsten gleichem Anfangszustand mit dem Gewicht ändert.
* **Direkter Gewichtstausch**. Den Abstand zwischen E und E mit dem alten Betrag messen.
  Die Antwort kann sich ändern, obwohl der Abstand zur blockierten Variante gleich bleibt.

Jede Probe umfasst 32 aufeinanderfolgende Fenster zu 50 ms. Im ersten Durchlauf bleibt der Eingriff
1,6 s bestehen. Weil sich in der Rückkopplung frühe Unterschiede fortsetzen können, prüft eine
zweite Auswertung jedes Fenster separat. Sie verzweigt vor jedem Fenster erneut aus dem jeweiligen
ungestörten Verlauf. Auf den Kopien sind Lernen, Strukturentwicklung und Homöostase ausgeschaltet.
Aufgezeichnete Bilder, Handlungskopien und Zeigergrenzen bleiben vorgegeben. Alle externen neuronalen
Ereignisse werden nach Zeitpunkt, Ziel und Amplitude abgeglichen. Der Gast bleibt unberührt.

Je Polarität und Änderungsrichtung wählen wir bis zu sechs Kernkontakte mit dem größten Betrag von
`Δw = w_E − w_C`. Für jede Auswahl stammen die Kontrollen aus der schwächer veränderten Hälfte
derselben Polarität. Jede Kontrolle wird nur einmal verwendet. Beginnend mit den stärksten Zunahmen
minimieren wir paarweise `(Δw₀ / 0,05)² + (Δn / 20)²`. Hier vergleichen wir das Ausgangsgewicht
und die Impulszahl der Quelle auf den 32 intakten C-Fenstern. Gleichstände entscheidet die kleinere ID.
Aktivität im E-Netz, Zielzelle, Verzögerung und räumliche Lage können abweichen.

Der Abstand ist die Summe der absoluten Zählunterschiede je Zelle und Fenster. Wir trennen die
256 Kernzellen von den 105 motorischen Ausgabekanälen. Gleiche Summen über zwei Zellen können
eine Umverteilung verdecken. Eine Verschiebung innerhalb eines Fensters kann unentdeckt bleiben.
Die Messung erfasst Einfluss auf die Aktivität. Für den Nutzen einer Handlung fehlen Sollwerte.

## Zwei Frühstarts nach 50 s

Die Netze 33025 und 33026 sahen je 1.000 Fenster aus Abschnitt 2 von `free01`. Der Test verwendet
die direkt folgenden Fenster 1000–1031, darunter 31 verschiedene Bilder. In beiden Netzen stiegen
**alle 820 erregenden und alle 204 hemmenden Kerngewichte**. Daher entfällt der Vergleich mit
abgeschwächten Kontakten. Auch die Kontrollen haben zugelegt. Die mittleren absoluten Unterschiede
zwischen den 24 Paaren betragen 0,0091 beim Ausgangsgewicht und 7,7 Impulse bei der Quellaktivität.

Die ersten vier Messspalten summieren pro Zeile sechs Einzelblockaden über die 32 separat untersuchten Fenster.
Jedes Zahlenpaar nennt **Kern / Motor**. „Alt“ bezeichnet E mit dem C-Gewicht. „Abgleich“ zeigt
den Abstand zur Blockade in E bei den sechs passenden Kontrollkontakten.

| Start | Polarität | C | E | Alt | Abgleich | E bei gemeinsamer Blockade der sechs Extremkontakte |
|---|---|---:|---:|---:|---:|---:|
| 33025 | erregend | 265 / 63 | 489 / 122 | 419 / 105 | 481 / 127 | 413 / 115 |
| 33025 | hemmend | 227 / 56 | 385 / 92 | 358 / 83 | 479 / 146 | 328 / 86 |
| 33026 | erregend | 294 / 94 | 553 / 145 | 472 / 132 | 529 / 148 | 484 / 135 |
| 33026 | hemmend | 312 / 94 | 349 / 97 | 305 / 82 | 381 / 119 | 297 / 84 |

* Beim isolierten Gewichtsvergleich **E gegen Alt** stieg der Abstand zur Blockade im Kern bei
  21 von 24 Extremkontakten, blieb zweimal gleich und sank einmal. Motorisch waren es 16, 5 und 3.
  Bei den abgeglichenen Kontrollen stieg er im Kern in 17 und motorisch in 9 Fällen.
* Kontakt 1106 in Start 33025 gewann 0,0490 an Gewicht. Sein Kernabstand zur Blockade sank von
  141 auf 137. Beim hemmenden Kontakt 1269 in Start 33026 blieb der Abstand trotz eines Zuwachses
  von 0,0556 bei 38. Der direkte Tausch veränderte dort die Kernzählungen um 16.
* Die Gruppen mit den größten hemmenden Zunahmen wirkten in beiden E-Netzen schwächer als die
  Kontrollen. Im Motor gilt das auch für beide erregenden Gruppen. Die gleichzeitige Blockade aller
  sechs Kontakte blieb in allen vier Fällen unter der Summe der sechs Einzelwirkungen.
* Bei **durchgehender Blockade über 1,6 s** vergrößerte das neue Gewicht den Kernabstand in 7/24
  Fällen, den Motorabstand in 15/24. Über alle 24 Kontakte war die Kerndifferenz trotzdem positiv
  (+280), weil ein einzelner Kontakt +620 beitrug. Über 1,6 s beeinflusst auch die veränderte
  rekurrente Dynamik den Abstand. Ein solcher Abstand ist keine Messung der Gedächtnisdauer.

Die Kontakte teilen sich Netze und teils sogar dieselbe Quelle. Die 32 Fenster folgen aufeinander.
Beide Frühstarts verwenden dieselbe Bildfolge. Weder Kontakte noch Bilder sind unabhängige
Wiederholungen. Die separat verzweigten Fenster wurden nach Sichtung der durchgehenden Läufe ergänzt.

## Fortsetzung von `free01` nach 600 s zusätzlichem Lernen

Der Start 33024 hatte vor der Aufteilung schon 142,65 s Erfahrung. Nach Abschnitt 2 testen
wir die ersten 32 Fenster aus Abschnitt 3 mit 30 verschiedenen Bildern. Von 1.654 erregenden
Kernkontakten legten 1.644 zu, zehn blieben gleich. Alle 390 hemmenden Kontakte legten zu.
Es gibt auch hier keine Gruppe mit einem Gewichtsverlust.

| Polarität | C | E | Alt | Abgleich | E bei gemeinsamer Blockade der sechs Extremkontakte |
|---|---:|---:|---:|---:|---:|
| erregend | 306 / 70 | 6.746 / 1.870 | 2.726 / 723 | 7.753 / 2.103 | 2.937 / 841 |
| hemmend | 342 / 79 | 5.970 / 1.699 | 3.291 / 896 | 4.731 / 1.310 | 2.597 / 762 |

Im isolierten Vergleich stieg der Abstand zur Blockade in den separaten Fenstern bei **allen
zwölf Extremkontakten und allen zwölf Kontrollkontakten**, sowohl im Kern als auch motorisch.
Bei durchgehender Blockade blieb das für 10/12 Extremkontakte im Kern und 11/12 im Motor so.
Im E-Netz lagen die erregenden Extremkontakte im Gesamtvergleich unter ihren Kontrollen,
die hemmenden darüber. Der Abgleich gelang hier schlechter. Pro Paar betrugen die mittleren
absoluten Unterschiede 0,0326 beim Ausgangsgewicht und 54,25 Impulse bei der Quellaktivität.

Auch der Hintergrund änderte sich stark. Ohne Eingriff zählten wir in C 25.221 und in E 40.145
Kernimpulse. Selbst bei lokal zurückgestelltem Gewicht liegen die Abstände in „Alt“ deutlich über C.
Diese Unterschiede umfassen die Wirkung des übrigen Netzes und seiner bisherigen Aktivität.
Der spätere Zustand hat eine andere Vorgeschichte, mehr Kernkontakte und eine andere Bildfolge
als die Frühstarts. Aus diesem Vergleich lässt sich kein reiner Effekt der Lerndauer bestimmen.

## Reproduktion

Vorausgesetzt sind das private versiegelte Archiv, die C- und E-Zustände aus
[`intrinsic_line.py`](intrinsic_line.py) mit `summary.json` und ein lokaler Framework-Checkout am
genannten Stand. Die [Auswertung](intrinsic_lesions.py) prüft Journal- und Bildprüfsummen,
Anschluss der Handlungskopien, Gewichts- und Strukturkontrollen sowie Modellprüfsummen.
Das [Rust-Beispiel](../examples/intrinsic_lesions.rs) prüft für alle Kontakte die Zuordnung nach
ID, Endpunkten, Verzögerung, Polarität, Aktivierung und Plastizität. Die Ergebnisdateien enthalten
die gemessenen Abstände und Kontaktdaten ohne Bilder. Aus `research/` mit neuen Ausgabepfaden ausführen.

```sh
export NERVA_OBSERVER_FRAMEWORK=2b5264e670ad6496bb074e954208c9d256ff0e41
for action in build test
do
  cargo --config 'paths=["../../.nerva-runs/intrinsic-framework"]' "$action" \
    --offline --locked --release --example intrinsic_lesions --target-dir target/intrinsic-lesions
done
for seed in 33025 33026
do
  python3 -m observatory.intrinsic_lesions ../../.nerva-runs/free01 \
    "target/intrinsic-seed-$seed/1000" "target/intrinsic-lesions/report-$seed.json"
done
python3 -m observatory.intrinsic_lesions ../../.nerva-runs/free01 \
  target/intrinsic-pilot/14853 target/intrinsic-lesions/report-33024.json
python3 - <<'CHECK'
import json
from pathlib import Path
from observatory.intrinsic_lesions import comparison
for seeds in ((33025, 33026), (33024,)):
    files = [Path(f"target/intrinsic-lesions/report-{s}.json") for s in seeds]
    print(comparison(json.loads(f.read_text()) for f in files))
CHECK
```
