# Zwei Bildfelder helfen bei einzelnen Zeichen

Das zweite Bildfeld bringt beim fetten m **448 von 448**
richtige Bewegungen gegenüber zuvor keiner einzigen. Bei
ungeübten Zeichen gehen im selben Vergleich 364 stille Antworten
verloren. Von drei Zeichengruppen überschreitet eine den
[vorab festgelegten Zuwachs](DUAL_PLAN.md) im Mittel beider
Rollen. Damit ist der geforderte durchgängige Vorteil verfehlt.

[Native Schaltung][native] · [Versuch](dual_transfer.py) ·
[Archiv](results/dual-transfer.jsonl.xz) · [Einzelwerte](results/dual-transfer-estimates.json.gz) ·
[Nachrechnung](audit_dual_transfer.py)

## Eine gelernte Auswahl für zwei Bilder desselben Zeichens

Die erste Region erhält dieselben 24 Impulse wie bei der
[gemischten Messung](glyph_roles.md). Die zweite misst am gleichen
Bild die lokalen Nachbarschaften. Die erste treibt die gemeinsame
Auswahl und die Vorhersage an. Beide Regionen nehmen an der
Weiterleitung des ausgewählten Bildes teil. Die motorische
Zuordnung entsteht in beiden Feldern während der Übung. Die
Schaltung erhält keine Zeichennamen.

Jedes Netz besitzt 1.187 Zellen und 24.768 Kontakte. Gegenüber
einem einzelnen Feld kommen 512 Zellen und 4.608 feste Kontakte
hinzu. Die Anzahl lernender Verbindungen zur Motorik bleibt
bei 4.096. Jedes Bildfeld trägt 16 Kontakte pro innerer Zelle
bei. Die acht Motorzellen einer Bewegung haben von 0,260 bis
0,405 ansteigende Schwellen. Die gewählte Aufteilung verbindet
die lokale Messung mit den Zellen 1, 3, 5 und 7 und die gemischte
mit den übrigen. Im Gegenversuch tauschen die beiden Messungen
ihre Motorzellen. Die Kontrolle wiederholt die gemischte Messung
auf beiden Feldern.

## Was aus der Vorserie übrig bleibt

Wir messen auf den 28 in der Suche ausgelassenen Gruppen der
Desktopbilder und den beiden vollständigen Reihen von je 35
Gruppen neuer Buchstaben. Der Hauptvergleich ist die gewählte
Aufteilung gegen die doppelte Messung. Die Position eines
Zeichens wechselt zwischen den beiden Stellen der Folge.
Die Bedeutung der Frage variiert zwischen den beiden Netzen.
Beide Felder müssen das jeweilige Ziel exakt weiterleiten.

| Zeichen | Aufteilung | Geübte Bewegung | Stille bei ungeübten Zeichen | Mittel | Vollständige Fälle |
|---|---|---:|---:|---:|---:|
| imcxhry | Doppelt | 94,64 % | 99,60 % | 97,12 % | 451 / 504 |
| | Gewählt | 98,51 % | 94,44 % | 96,48 % | 489 / 504 |
| | Umgekehrt | 95,54 % | 96,03 % | 95,78 % | 460 / 504 |
| adklotv | Doppelt | 87,14 % | 76,51 % | 81,83 % | 479 / 630 |
| | Gewählt | 87,62 % | 89,52 % | 88,57 % | 483 / 630 |
| | Umgekehrt | 91,43 % | 76,51 % | 83,97 % | 523 / 630 |
| benpqsz | Doppelt | 99,52 % | 77,78 % | 88,65 % | 624 / 630 |
| | Gewählt | 100,00 % | 78,10 % | 89,05 % | 630 / 630 |
| | Umgekehrt | 98,33 % | 77,46 % | 87,90 % | 609 / 630 |

Der Unterschied beträgt in derselben Reihenfolge **−0,64**,
**+6,75** und **+0,40 Prozentpunkte**, jeweils vor dem Runden
der Einzelwerte berechnet. In der ersten Reihe steht den 448
gewonnenen Bewegungen beim m ein Nettozuwachs von 364 richtigen
Bewegungen bei allen geübten Zeichen gegenüber. Die 364 zusätzlich
auf ungeübte Zeichen entfallenden Reaktionen wiegen im Mittel
schwerer, weil diese Rolle auf weniger Entscheidungen beruht.
Beim [fetten k](glyph_release.md) liefern alle drei Varianten
weiterhin null von 560 richtigen Bewegungen.

Bei allen neun Kombinationen sind beide inneren Bildmuster
vollständig korrekt. Jede leere Zielposition bleibt leer
und motorisch still. Ein vollständiger Fall verlangt alle
24 Entscheidungen bei einem geübten Paar einschließlich
leerer Positionen. Deshalb können alle 630 Fälle gelingen,
während 1.932 von 8.820 Aufgaben mit ungeübtem Ziel weiterhin
zu Motoraktivität führen.

## Auswahl der Aufteilung

Die [offene Suche](dual_pilot.py) verwendet sieben der bisherigen
35 Desktopgruppen. In allen Varianten teilen sich die beiden
Messungen die gleichen 4.096 Kontakte. Die ersten vier Kontrollen
verdoppeln jeweils dieselbe Messung. Die übrigen Bedingungen
kombinieren die gemischte und die lokale Messung. Je zwei
benachbarte Motorzellen erhalten für jede Adresse komplementäre
Kontakte. In den Blockvarianten entscheidet die Adresshälfte,
beim Wechsel die gerade oder ungerade Adresse. Die Zufallsvariante
zieht je Motorzellenpaar eine Teilmenge von 64 Adressen.

| Verschaltung | Mittel bei 0,225 | Ausgewählte untere Schwelle | Mittel nach Kalibrierung |
|---|---:|---:|---:|
| Gemischt doppelt | 91,47 % | 0,260 | 97,02 % |
| Lokal doppelt | 88,29 % | 0,235 | 92,46 % |
| Einzelkarte doppelt | 84,13 % | 0,295 | 97,02 % |
| Schmale Karten doppelt | 94,44 % | 0,240 | 95,24 % |
| Ganze Zellen, gemischt zuerst | 90,28 % | 0,250 | 98,41 % |
| Ganze Zellen, lokal zuerst | 90,48 % | 0,260 | 99,21 % |
| Blöcke | 85,71 % | 0,245 | 90,67 % |
| Blöcke umgekehrt | 93,06 % | 0,260 | 93,85 % |
| Wechsel | 89,68 % | 0,260 | 92,86 % |
| Wechsel umgekehrt | 92,06 % | 0,255 | 94,64 % |
| Zufall | 89,29 % | 0,255 | 95,63 % |
| Zufall umgekehrt | 90,87 % | 0,265 | 93,85 % |

Die [Kalibrierung](results/dual-pilot-thresholds.json.gz)
verwendet 31 untere Schwellen von 0,175 bis 0,325. Die obere
liegt immer 0,145 höher. Die Vorserie misst 168 Netze mit
23.625.319 Impulsen. Ihre [Nachrechnung](audit_dual_pilot.py)
prüft 24.248 Folgen der vier doppelten Messungen gegen die
ursprünglichen Netze mit einem Bildfeld.

## Kontrollen und Reproduktion

Bei den folgenden 588 Netzen stimmen alle Gewichte und sämtliche
Impulse der ursprünglichen Zellen über 84.868 Folgen der doppelten
Kontrolle mit dem einzelnen Bildfeld überein. Für die beiden
Aufteilungen stimmen vor der Motorantwort alle Impulse bis
einschließlich der Weiterleitung bei 7.901 µs überein.
Die unabhängige Rekonstruktion erfasst 82.069.886 Impulse und
27.095.040 lokale Aktualisierungen.

[Vorserie](results/dual-pilot.jsonl.xz) ·
[Einzelwerte der Vorserie](results/dual-pilot-estimates.json.gz)

~~~sh
cd research
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/dual-pilot
python3 -B -m sensory_model.dual_pilot "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_dual_pilot "$p.jsonl.xz" "$p-estimates.json.gz"
python3 -B -m sensory_model.retinal_thresholds "$p.jsonl.xz" "$p-estimates.json.gz" "$p-thresholds.json.gz" --dual-pilot
p=sensory_model/results/dual-transfer
python3 -B -m sensory_model.dual_transfer "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_dual_transfer "$p.jsonl.xz" "$p-estimates.json.gz"
~~~

[native]: https://github.com/SirGator/NERVA_Modell/blob/9cb4c0f96555717323f29cd54c5fb724a1551278/research/examples/sensory_organization/timed_visual/dual.rs
