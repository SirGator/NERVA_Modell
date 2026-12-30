# Erklärt die kurzfristige Freisetzung den Unterschied bei gleichen Gewichten?

**Nach dem Eingriff weichen 220 statt 219 von 1.152 Bildantworten im Kern ab.**
Das Zurücksetzen der Freisetzung an den Synapsen beeinflusste
viele einzelne Antworten. Die Abweichung zwischen zwei gleich
verdrahteten Modellen mit verschiedener Lerngeschichte blieb
aber fast gleich groß. Von ursprünglich 219 abweichenden
Kernimpulsfolgen verschwanden 19. Bei 200 Bildern blieb ein
Unterschied bestehen, bei 20 kam einer hinzu.

[Plan](VISUAL_RELEASE_PLAN.md) · [Ursprünglicher Vergleich](visual_placement.md) ·
[Versuch](visual_release.py) · [Zusätzliche Messungen](results/visual-release.jsonl.xz) ·
[Zahlen je Start](results/visual-release-estimates.json.gz) · [Nachrechnung](audit_visual_release.py)

## Wie wir die beiden Seiten vergleichen

Wir verwenden [dieselben Bilder und dieselben 24 Netzstarts](VISUAL_PLACEMENT_PLAN.md)
wie im ursprünglichen Versuch. Jedes Netz sieht die identische
Übung einmal mit, einmal ohne Gewichtslernen. Im ersten Verlauf
setzen wir die Gewichte nach der Übung wieder auf ihre genauen
Anfangswerte zurück. So bleiben Unterschiede der Dynamik messbar.
Die Kopie mit beibehaltenen Lerngewichten wird separat untersucht.

In der hippocampalen Schaltung haben einige erregende Kontakte
ein Kurzzeitprofil. Wie stark sie den nächsten Impuls übertragen,
hängt dort davon ab, wann die Quelle zuletzt aktiv war und wie
viel der verfügbaren Ressourcen sie eingesetzt hat. Über die
24 Starts haben 3.744 Kontakte ein solches Profil. In jedem
Verlauf haben 735 dieser Kontakte mindestens eine Freisetzung
hinter sich. Bei 316 unterscheiden sich die Zustände der beiden
Verläufe.

Wir setzen auf **beiden** Seiten auf einer Kopie die Ressourcen
auf voll und die Ausnutzung auf ihren individuellen Startwert.
Dabei entfernen wir auch den gespeicherten Freisetzungszeitpunkt.
Die [ursprünglichen Parameter](../../Modell/src/model/area.rs)
und die Gewichte bleiben erhalten. Die Freisetzung beim nächsten
Impuls folgt weiter den bisherigen Regeln. Auch eine Kopie ohne
Gewichtsänderungen kann nach diesem Eingriff anders reagieren.

## Wirkung auf die einzelnen Verläufe

Die Zahlen geben an, bei wie vielen von 1.152 Bildern die
Kernimpulsfolge im hippocampalen Profil nach dem Eingriff von der
**eigenen** unbehandelten Kopie abweicht.

| Verlauf | 100 ms | 1 s | 5 s |
|---|---:|---:|---:|
| Ohne Gewichtslernen | 580 | 324 | 0 |
| Gelernt, Gewichte zurückgesetzt | 584 | 324 | 0 |
| Gelernt, Gewichte beibehalten | 589 | 322 | 1 |

Nach 100 ms ändern sich auch die gewählten Tasten bei 28, 28
und 21 Bildern. Im kortikalen Profil besitzt kein Kontakt diese
Kurzzeitdynamik. Dort bleibt der leere Eingriff für sämtliche
Bilder, Impulsfolgen und Tasten ohne Wirkung.

## Wirkung auf den Abstand der beiden Verläufe

Hier vergleichen wir die Reaktion **zwischen** dem Netz mit
Lernerfahrung und der gleich lange geübten Kontrolle ohne
Gewichtslernen. Die Gewichte stimmen bei jedem Kontakt überein.

| Nach 100 ms | Vorher | Verschwunden | Weiterhin verschieden | Neu | Nachher |
|---|---:|---:|---:|---:|---:|
| Impulsfolge im Kern | 219 | 19 | 200 | 20 | 220 |
| Impulsfolge der Motorik | 143 | 12 | 131 | 12 | 143 |
| Gewählte Tasten | 11 | 1 | 10 | 1 | 11 |

Auf fünf Starts gibt es nach dem Eingriff weniger Unterschiede
im Kern, auf vier mehr, auf 15 gleich viele. Damit sind beide
vorher festgelegten Anforderungen verfehlt. Wir hatten mindestens
eine Halbierung und einen Rückgang auf 16 Starts verlangt.
Nach einer Sekunde verschwindet mit dem Eingriff der letzte
Unterschied im Kern. Nach fünf Sekunden zeigen beide Varianten
ohnehin keine Abweichungen mehr.

Behalten wir die Lerngewichte stattdessen bei, ändern sich die
Zahlen im Kern nach 100 ms von 676 auf 684, nach einer Sekunde
von 655 auf 655 und nach fünf Sekunden von 658 auf 657.
Das ist ein Befund zu diesen Schaltungen und Bildfolgen.
Kurzzeitige Freisetzung kann trotz ähnlicher Gesamtzahlen für
einzelne Reaktionen entscheidend sein. Die 24 Starts sind dieselben
wie bei der Entdeckung des Unterschieds.

Im [nächsten Versuch](visual_cell.md) übertragen wir
Spannungen, kurzzeitige Ströme und Schwellenanpassung
zwischen den entsprechenden Zellen beider Verläufe.

## Wiederholen

Im Verzeichnis `research` zeigt `--reset-release` zusätzlich
unter `release` die einseitigen und gepaarten Vergleiche.
Für das ausgewählte Bild enthält `fresh_sample` die neuen
Impulszahlen, Tasten und die Zahl der geänderten Kurzzeitzustände.

```sh
python3 -B -S -m sensory_model.build --offline --test --visual-placement
python3 -B -S -m sensory_model placement --seed 31620 --reset-release
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/visual-release
python3 -B -m sensory_model.visual_release "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_visual_release "$p.jsonl.xz" "$p-estimates.json.gz" --binary target/release/examples/visual_placement
```

Der Zusatz enthält die neuen Zustände, Gewichte und Antworten
sowie die Prüfsumme jeder unveränderten Messung. Die Nachrechnung
verwendet auch das [erste Archiv](results/visual-placement.jsonl.xz).
Alle 48 erneuten Läufe sind reproduzierbar. Die getrennte Prüfung
umfasst 21.168 zusätzliche Bildfenster, 2.717.314 Kernimpulse
und 2.370.671 Motorimpulse. Sämtliche schwarzen Prüfbilder
blieben still.
