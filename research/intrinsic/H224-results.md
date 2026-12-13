# H224 · Die alte Ausgabe hemmt die nächste Tastenvorhersage

[Plan](H224.md) · [Nachrechnung](retained_codes.py) · [Tests](test_retained_codes.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/f4f70f1593181595e773ea2f86bd7db650816234/research/validation/CheckRetainedCodes.lean)

**Alle Bildmuster, die nur bei sichtbarer alter Ausgabe vorkamen,
hemmten die Vorhersage des benötigten ersten Buchstabens und
erregten die Ruhezelle.** Sie waren bereits vor dem Auftragswechsel
aktiv. Als wir nur neu hinzugekommene Muster auswerteten, blieb
in keinem der 24 Fälle eine eindeutig richtige Vorhersage übrig.

## Welche Muster den Unterschied machten

Wir verglichen in [H223](H223.md) das erste Bild des zweiten
Auftrags mit und ohne vorherige Terminalausgabe. Innerhalb jedes
der acht Paare stimmten die neun vorausgehenden Fenster samt
Sensorbildern, Tasten und neuronalen Messungen überein. Beim
Wechsel unterschieden sich nur Pixel im Terminal. Die ersten
Verläufe mit sichtbarer Ausgabe waren bei der Planung dieser
Nachprüfung bereits bekannt.

Ein 8 × 8 Pixel großes Muster zählt pro Bild einmal, unabhängig
von seinem Ort. Die Tabelle summiert über acht Paare. Ein
gemeinsames Muster zählt pro Paar einmal. Ab zwei Beobachtungen
im Unterricht gilt ein Muster als vertraut. Folgte ihm dort
mindestens zweimal die betreffende Reaktion, erregt es die
zugehörige Bahn. Sonst hemmt es sie.

| Muster je Paar | Vertraut | Erregen die Solltaste | Hemmen die Solltaste | Erregen Ruhe | Hemmen Ruhe |
|---|---:|---:|---:|---:|---:|
| In beiden Ansichten | 139 116 | 138 398 | 718 | 139 116 | 0 |
| Nur mit Ausgabe | 21 620 | 0 | 21 620 | 21 620 | 0 |
| Nur bei leerem Terminal | 664 | 664 | 0 | 0 | 664 |

Die 21 620 Vorkommen verteilen sich auf **5 203 verschiedene
Muster**. Je nach Auftrag kamen zwischen 1 639 und 3 764 davon
hinzu. Bei leerem Terminal waren es in jedem Paar **dieselben
83 Muster**. Alle 83 fehlten im unmittelbar vorherigen Netzbild.

Die Tastenvorhersage benötigt mindestens eine Erregung und
verträgt bis zu acht Hemmungen. Bereits die gemeinsamen Muster
lieferten in der Reihenfolge der Aufgaben 18 bis 25 jeweils
0, 4, 336, 0, 15, 13, 340 und 10 Hemmungen der Solltaste.
Nur bei 18, 19 und 21 lag die Zahl innerhalb der Toleranz.
Die Ruhezelle verträgt keine Hemmung. Die 83 Muster des leeren
Terminals genügten deshalb jedes Mal, um ihre Antwort aufzuheben.

## Was bei ausschließlicher Neuigkeit verloren ging

Wir entfernten für die Gegenrechnung alle Muster, die irgendwo
im unmittelbar vorherigen Bild vorkamen. Von den 718 gemeinsamen
Hemmungen der Solltaste blieben 682 erhalten. Für einen Treffer
musste unter allen 29 Vorhersagezellen allein diejenige für den
benötigten ersten Buchstaben feuern.

| Erstes freies Bild | Vollbild, Treffer | Nur neu, Treffer | Nur neu, mehrere Tasten | Nur neu, Ruhe aktiv |
|---|---:|---:|---:|---:|
| H223 mit Ausgabe | 0/8 | 0/8 | 7/8 | 7/8 |
| H223 nach externem Zurücksetzen | 3/8 | 0/8 | 8/8 | 0/8 |
| [H220](H220-results.md) nach Vorschau | 8/8 | 0/8 | 0/8 | 0/8 |

Bei H220 wiederholte sich das Bild der Vorschau. Kein Muster
blieb übrig. Lean zeigt allgemein, dass diese Auslese bei einer
vollständig wiederholten Mustermenge verstummt. Der Beweis
zerlegt außerdem die erregenden und hemmenden Beiträge und
bestimmt, wann zusätzliche Hemmungen die verbleibende Toleranz
überschreiten. Die konkreten Zahlen stammen aus den Aufnahmen.
Wir änderten weder Gewichte noch Motorik und berechneten keine
alternative Tastenwahl.

## Wiederholung

Ab `research/` mit den privaten H220- und H223-Archiven in einer
auf 8 GiB begrenzten Gruppe ohne Swap. Für die Ergebnisdatei
einen freien Pfad verwenden.

```sh
python -B -m unittest intrinsic.test_retained_codes
python -B -m intrinsic.retained_codes "$INTR" "$INTR/setup-H224/results.json"
```

Für die Zahl verschiedener Muster bilden wir zuerst je Paar die
Differenzen und vereinigen sie anschließend über die acht Paare.
Die Zusatzprüfung ergibt 5 203, 83 und für die Schnittmenge
der acht Mengen bei leerem Terminal ebenfalls 83.

```sh
python -B - "$INTR" <<'PY'
import sys
from pathlib import Path
from intrinsic.retained_codes import anticipate, archive, raster
root = Path(sys.argv[1]) / "H223"
_, _, rows = archive(root, "tests")
sets = [set(anticipate.features(raster(root / "tests", r), "pooled"))
        for r in rows if r["slot"] == 9]
pairs = list(zip(sets[:8], sets[8:], strict=True))
keep = [k - r for k, r in pairs]
reset = [r - k for k, r in pairs]
print(len(set.union(*keep)), len(set.union(*reset)), len(set.intersection(*reset)))
PY
```

SHA-256 der Auswertung
`3ce85212bacd04328a617ed844c5c182fc386d9f72fd9ade253a525fdb2ea213`.
