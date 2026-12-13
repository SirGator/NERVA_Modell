# H270 · Wann ein gelernter Bildrand die Taste ändert

[Plan](H270.md) · [Berechnung](https://github.com/SirGator/NERVA_Modell/blob/d2a41c4ac3194bf88a0035d1314ef94bc60d7ccd/research/intrinsic/margin_control.py) · [Tests](test_margin_control.py) · [Kalibrierung](H267-results.md)

**Bei den 16 neuen Aufgaben von H269 war die erste Antwort
mit einheitlichem Rand zwölfmal richtig, mit kalibriertem Rand
16-mal. Der Vergleich veränderte alle 16 Vorlagenmengen, acht
Motorreaktionen und vier Tasten.**

## Was der Vergleich trennt

Alle Rechnungen beginnen bei Takt 33 840 mit einer Million
Kernzellen. Der ursprüngliche Beobachter aus [H260](H260-results.md)
verlangt je Bildstelle zwei zusätzliche Pixel links und rechts.
In H267 hat eine passive Sehphase über 136 frühere Sensorbilder
vier Paare von Reichweiten ergeben. Im Kontrollarm `uniform`
bleiben die neuen Spuren gespeichert und der Abruf verwendet
weiterhin zwei Pixel auf beiden Seiten. Im Hauptarm `joined`
verwendet er die Randbreiten aus [H266](H266-results.md).

| Gruppe nach Bildlage | Links | Rechts | Zur Kalibrierung beitragende Bilder |
|---|---:|---:|---:|
| Frage | 2 | 2 | 64 |
| Erster Ordner | 2 | 6 | 104 |
| Eingabezeile | 2 | 2 | 104 |
| Letzter Ordner | 16 | 2 | 104 |

Die Namen der Gruppen dienen der Erklärung. Die Programme
erhalten nur die aufgenommenen Sensorbilder und Kopien der
eigenen Tasten. Die Suche prüft alle horizontalen Versätze
zwischen −64 und +64 Pixeln. Wir haben die Vorlagen aus dem
Lernstand entpackt und alle Fundorte für beide Randbedingungen
mit den jeweiligen Bildern nachgerechnet. Eine engere Bedingung
darf nur Lagen ausschließen.

Das jeweilige Gastprogramm reproduzierte alle 1 020 Fenster
einschließlich der Netzmessungen außer Rechenzeiten und alle
60 Endzustände bytegenau. Über die drei Programme hinweg
wurden 2 955 Fenster ausgewertet. Das ursprüngliche Programm
und der Kontrollarm mit einheitlichem Rand reproduzierten in
978 vergleichbaren Fenstern dieselbe Dynamik einschließlich
aller Impulszeiten, Fundorte und übertragenen Tasten. Ihre
Endzustände am jeweiligen Abbruchpunkt stimmten in allen
60 Fällen überein. Beim Vergleich der beiden Speicherformate
ließen wir nur die vier neuen Tripel, die Kopfgröße und den
davon abhängigen Prüfwert aus. Bei den Gastreferenzen wurde
die vollständige Datei einschließlich Prüfwert geprüft.

Jede Gegenrechnung endete mit der ersten abweichenden Taste
oder Pause. Danach fehlt das Sensorbild zur geänderten Handlung.
Die folgenden Angaben vergleichen die beiden H267-Programme
nur bis zu dieser Grenze. Es gab keinen weiteren Gastversuch.

## Vom Fundort zur Wahl

Die erste Spalte nach der Quelle zählt die in beiden
H267-Programmen erreichten Fenster. Die übrigen Spalten
zählen Durchgänge mit einer Änderung. Die erste Änderung
lag jeweils in Fenster 9. Wenn eine von zwei passenden Lagen
derselben Vorlage entfällt, bleibt die Vorlage aktiv. Mehrere
Vorlagen können zur selben Taste führen.

| Quelle | Fenster | Fundorte | Vorlagenmenge | Vorschlag und Relais | Motorimpulse | Taste |
|---|---:|---:|---:|---:|---:|---:|
| H261 | 197 | 8 | 4 | 2 | 2 | 1 |
| H262 | 258 | 8 | 8 | 4 | 4 | 2 |
| H268 | 258 | 8 | 8 | 4 | 4 | 2 |
| H269 | 244 | 16 | 16 | 8 | 8 | 4 |

In allen 957 gemeinsam erreichten Fenstern stimmte die
Hemmung überein. Bei jeder veränderten Motorreaktion wich
die Impulsfolge erstmals in Takt 1 ab.

Die zweite Frage erscheint in Fenster 9, gezählt ab null.
A verlangt den Anfang des letzten Ordnernamens und B das Ende
des ersten. Der Versuch gilt im Gast nur bei eigener passender
Anzeige der Liste und genau einem sichtbaren, ungesendeten
richtigen Antwortzeichen als gelöst.

Vor dem Schrägstrich steht die Zahl der Fragen mit allein
richtigem Vorschlag, danach die der richtigen ersten Tasten.
Nach jeder gemeinsam richtigen ersten Taste sahen wir im
Folgebild allein den Ruhevorschlag und keine zusätzliche Taste.

| Quelle | Fragen | Einheitlich | Kalibriert | Folgebilder nach richtiger Taste | Im Gast gelöst |
|---|---:|---:|---:|---:|---:|
| H261 | 12 | 10 / 11 | 12 / 12 | 11 | 11 |
| H262 | 16 | 12 / 14 | 16 / 16 | 14 | 14 |
| H268 | 16 | 12 / 14 | 16 / 16 | 14 | 16 |
| H269 | 16 | 8 / 12 | 16 / 16 | 12 | 16 |

Bei [H261](H261-results.md) verschwand in vier Fällen mit
doppeltem Endbuchstaben lediglich eine zweite mögliche Lage
derselben Vorlage. In zwei A-Fragen verschwanden weitere
Vorlagen, deren bestätigter Ausgang ohnehin schon aktiv war.
Erst in den beiden B-Fragen zu Brinxy und Brinyx änderten
sich auch die Vorschläge und Motorimpulse. Bei Brinxy wechselte
die Wahl von x zu y. Damit liegt eine passende erste Taste
im Nachlauf vor. Im Gast bleiben elf von zwölf gelösten
Aufgaben. Bei Brinyx blieb der gesamte Tastenverlauf gleich,
obwohl sich der Endzustand änderte.

## Die acht Tauschfälle

Bei [H262](H262-results.md) änderte sich in den ersten acht Fällen
keine Fundstelle. In den acht Tauschfällen entfiel jeweils die
Lage +10 Pixel am ersten Ordner. Die Vorlage bei +20 blieb
aktiv. Bei A führten die beiden ursprünglichen Treffer ohnehin
zum selben Ausgang. Bei B blieben von zwei konkurrierenden
Buchstaben jeweils nur die Kontakte für das Endzeichen übrig.

| Durchgänge | Frage | Erhaltene Vorlagen in dieser Reihenfolge | Wahl einheitlich | Wahl kalibriert |
|---|:---:|:---:|:---:|:---:|
| 8 und 11 | A | 12, 10 | y, y | y, y |
| 9 und 10 | B | 14, 8 | x, x | y, x |
| 12 und 15 | B | 4, 2 | x, x | y, x |
| 13 und 14 | A | 6, 0 | x, x | x, x |

In den vier B-Fällen blieb die Eingabe aus dem Kern identisch.
An der Motorzelle für x trafen jeweils 989 Impulse ein, bei y
jeweils 976. Die geänderte Weiterleitung wirkte ab Takt 1
allein auf die Zelle des ausgeschlossenen Buchstabens.
Beim einheitlichen Rand gewann x mit 19 gegen 18 Impulsen.
Für Brinaxy sank x auf 15, damit gewann y. Für Brinayx sank
y auf 14, x blieb vorn. In diesen beiden Fällen mit gleich
bleibender Taste änderte sich der gespeicherte Endzustand.
Dieselben Impulszahlen ergaben sich bei den beiden B-Konflikten
in H261.

Die reale Wiederholung [H268](H268-results.md) bestätigte beide
geänderten Tasten und alle 16 vollständigen Doppelaufgaben.
H262 und H268 besaßen insgesamt 250 gemeinsame Fenster. In
13 Durchgängen stimmten alle 17 Sensorbilder überein. In
Durchgang 9 und 12 verglichen wir je zehn Eingaben bis zu den
verschiedenen Tasten. Jede der drei Ausführungen ergab auf den
jeweils gleichen Eingaben auch dieselben protokollierten
Vorschläge, Ankunftssummen, Impulszeiten und Entscheidungen.

In Durchgang 6 stimmten nur die ersten neun Sensorbilder überein.
Ab dem Fragefenster zeigten alle acht Bilder jeweils 262 andere
RGB-Pixel in der oberen Leiste, bei x = 101 bis 302 und
y = 1 bis 26. Jedes davon unterschied sich um höchstens zwei Stufen
pro Farbkanal. Für die optische Schwelle von 71 blieb die
Binäransicht gleich. Auf der H262-Eingabe lieferten alle
drei Programme im Fragefenster 398 Motorimpulse, auf der
H268-Eingabe jeweils 390. Die Wahl blieb x. Der Unterschied
der Impulszahlen ist damit auch bei festem Programm vorhanden.

Diese zusätzliche Pixelprüfung lässt sich ab research an
den lokalen Eingaben nachvollziehen. Fenster 9 von Durchgang
6 beginnt bei Eintrag 111.

```sh
python -B - "$INTR" <<'PY'
from pathlib import Path
import sys
import numpy as np
from intrinsic.sequence_origin import archive, sensor
def frames(tag):
    root = Path(sys.argv[1]) / tag
    rows = archive(root, "tests")[2]
    return [sensor(root / "tests", r).astype(int) for r in rows[111:119]]
for a, b in zip(frames("H262"), frames("H268"), strict=True):
    y, x = np.nonzero((a != b).any(axis=2))
    print(len(y), x.min(), x.max(), y.min(), y.max(), abs(a-b).max(),
          ((a.sum(2) <= 71) != (b.sum(2) <= 71)).sum())
PY
```

## Welche Abstände übertragen sich?

In [H269](H269-results.md) wurden die Namen und Abstände
geändert. In jeder Zeile stehen vier Versuche, beide
Reihenfolgen mit den beiden Fragen. Die Versätze in Pixeln
beziehen sich auf die Namensgruppe am ersten Ordner. Von
den beiden zuvor möglichen Lagen blieb mit der Kalibrierung
jeweils die zweite erhalten.

| Erste Ordner | Abstand x zu y | Entfallene Lage | Erhaltene Lage | Geänderte B-Wahl in Durchgang |
|---|---:|---:|---:|---:|
| Braxy und Brayx | 10 | −10 | 0 | 1 |
| Branaxy und Branayx | 10 | +10 | +20 | 4 |
| Braanaxy und Braanayx | 10 | +20 | +30 | 9 |
| Brixiy und Briyix | 20 | −10 | +10 | 12 |

Bei A änderten sich die passenden Vorlagen, während Vorschlag,
Relais und Motorimpulse jeweils gleich blieben. Bei B gewann mit
einheitlichem Rand in allen acht Fällen x mit 19 gegen 18
Impulsen. Mit Kalibrierung änderte sich in jeder Vierergruppe
eine Wahl von x zu y. Bei der umgekehrten Zeichenfolge blieb
x vorn. Auch in diesen vier Fällen änderte sich die Impulsfolge
der ausgeschlossenen y-Zelle und der Endzustand.

Bei den achtstelligen Namen verschob sich auch die Gruppe
des letzten Ordners um zehn Pixel. Im B-Vergleich trafen
an x und y 987 und 973 Impulse aus dem Kern ein. Bei
Braanaxy sank die Aktivität von x auf 14 Impulse, in den
anderen drei Fällen mit geänderter Wahl auf 15. Die Zelle
für y blieb bei 18. Bei Brixiy und Briyix blieb die Trennung
mit einem dazwischenliegenden i erhalten.

## Grenzen und Wiederholung

Die Regel wurde nach Kenntnis der früheren Fehler entworfen.
H262 und H268 sind ein gepaarter Vergleich. Die erneute
Beobachtung derselben Bilder ist keine unabhängige Stichprobe.
Die Spuren stammen aus den früheren visuellen Erfahrungen
von H249. Die Auswahl der Bildgruppen und die Nutzung des
Reichweitenunterschieds sind extern konstruierte Bestandteile
der Auslese. Ein Erfolg kann aus dem bekannten freien Bereich
hinter einem Zeichen folgen. Beim Abstand von 20 Pixeln
änderten sich Zeichenform und Abstand gemeinsam. Daraus
folgt keine isolierte Wirkung des Abstands und keine allgemeine
Regel für das Wortende.

[Lean zu den Reichweiten](https://github.com/SirGator/NERVA_Math/blob/04c6ea1a518b5a25f4b698c926614977b544edf6/research/validation/CheckMarginContrast.lean)
begründet die Umrechnung der beobachteten Grenzen.
[Lean zum Rand hinter einem Zeichen](https://github.com/SirGator/NERVA_Math/blob/6ffdbddaaa67d4e895cb8c42c7c9ec997c202b32/research/validation/CheckFollowingInk.lean)
beschreibt die Bedingung für einen ausschließenden Bildpunkt.
[Lean zur Vereinigung der Vorschläge](https://github.com/SirGator/NERVA_Math/blob/b21902926debe1b51ac6307e33ad014c65b4539a/research/validation/CheckNeighbourRoles.lean)
behandelt die Weitergabe nach dem optischen Vergleich.
Die gemessenen Motorreaktionen folgen aus der Nachrechnung.

Ab research mit den privaten Archiven H248, H260, H261, H262,
H267, H268, H269 und freiem Ziel H270. Die Nachläufe liefen
unter einer Speichergrenze von 8 GiB ohne Swap. Acht neue und
sieben gemeinsame Tests bestanden. H262 wird vor H268 benötigt.

```sh
export OPENBLAS_NUM_THREADS=1
python -B -m unittest intrinsic.test_margin_control intrinsic.test_context_control
python -B -m intrinsic.margin_control "$INTR" H261 H262 H268 H269
```

| Privater Nachweis | SHA-256 |
|---|---|
| H270/H261.json | `4603a12ed1afdd37b0a7cb048b4a3ac0ce7e543ada2eed73ec2e37cbe83c8073` |
| H270/H262.json | `2334659115ad61e700873f4d96bdca5218c4dc7d8614d3073c3f573d6fc89396` |
| H270/H268.json | `7247d6a6af345170e461be7ed2f4023fe7a098e09771e13c91e59bceeec4f8d0` |
| H270/H269.json | `3a73d178158576ff63ad80cab4259c70fe03b80b41e28a79a40d219d28d23dce` |
