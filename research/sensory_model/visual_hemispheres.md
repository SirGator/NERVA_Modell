# Schützen Hemisphären die erste Bildreaktion beim Weiterlernen?

**Keiner der vier vorab festgelegten Vergleiche erreichte die
geforderte Verbesserung.** Im kortikalen Profil blieben bei
vier Teilen 17 von 288 Kernantworten eindeutig der ersten
Übung zuordenbar, bei einem Teil waren es elf. Im hippocampalen
Profil waren es 18 gegenüber 15. Zellgruppen innerhalb jedes
der vier Teile halfen in einem Profil und schadeten im anderen.
Die räumliche Verdrahtung bleibt im [regulären Modell](../../Modell/README.md#hemisphären-und-innere-verschaltung)
die Voreinstellung.

[Plan](VISUAL_HEMISPHERES_PLAN.md) · [Aufbau](../../Modell/src/model/hemispheres.rs) ·
[Ablauf](../examples/visual_placement/interference.rs) ·
[Messdaten](results/visual-hemispheres.jsonl.xz) · [Werte je Start](results/visual-hemispheres-estimates.json.gz) ·
[Nachrechnung](audit_visual_hemispheres.py)

![Erhalt der ersten und zweiten Bildreaktion für beide Profile und alle vierzehn Schaltungen](../sensory_organization/figures/visual-hemispheres.svg)

## Wie wir den Einfluss der ersten Übung isolieren

Alle vier Kopien einer Schaltung sehen dieselben Bilder. Ein
Block enthält i und m, der andere c und x. Wir zeigen die
Blöcke in beiden Reihenfolgen. Die Gewichte dürfen sich in
keinem, nur im ersten, nur im zweiten oder in beiden Blöcken
ändern. Nach fünf Sekunden Bildpause prüfen wir für jedes
Zeichen drei während der Übung ausgelassene Ansichten.
Für jeden Block ergeben sich je Schaltung und Profil 24 Starts
mal zwei Reihenfolgen mal sechs Bilder. Die 288 Fälle verwenden
dieselben Bildvorlagen wiederholt.

Bei einem Bild des ersten Blocks zählen wir zuerst, ob sich die
Impulsfolge im Kern allein durch das Lernen im ersten Block
gegenüber der Kopie mit festen Gewichten verändert hat
(`changed`). Dann prüfen wir, ob sie auch von der Kopie abweicht,
die nur im zweiten Block lernte (`eligible`). Nur in diesen Fällen
können wir eine Antwort der ersten Übung zuordnen. Bleibt die
gesamte Folge aus Zellkennungen und Zeitpunkten nach dem Lernen
in beiden Blöcken identisch zur ersten Übung allein, zählt das als
eindeutiger Erhalt (`exact`). Für Bilder des zweiten Blocks
tauschen wir die Rollen. Unveränderte oder mehrdeutige Antworten
werden dadurch von Beginn an getrennt erfasst.

| Profil und Aufbau | Erste Übung verändert die Antwort | Unterscheidbar von beiden Kontrollen | Nach beiden Übungen exakt erhalten | Zweite Übung exakt übernommen |
|---|---:|---:|---:|---:|
| Kortikal, räumlicher Kern | 161 | 74 | 26 | 26 |
| Kortikal, ein Teil | 69 | 21 | 11 | 13 |
| Kortikal, vier Teile | 59 | 28 | 17 | 14 |
| Kortikal, vier Teile mit Zellgruppen | 72 | 35 | 22 | 15 |
| Hippocampal, räumlicher Kern | 83 | 38 | 16 | 24 |
| Hippocampal, ein Teil | 68 | 23 | 15 | 15 |
| Hippocampal, vier Teile | 70 | 27 | 18 | 13 |
| Hippocampal, vier Teile mit Zellgruppen | 60 | 21 | 12 | 16 |

Beispielsweise erzeugt die erste Übung bei vier kortikalen
Teilen 28 eindeutige Unterschiede. Nach beiden Übungen entsprechen
17 Antworten der ersten, zwei der zweiten und neun keiner der
beiden Einzelübungen. Von 181 einzelnen hinzugekommenen oder
fehlenden Kernimpulsen bleiben 81 mit derselben Richtung
gegenüber der jeweiligen Kontrolle erhalten. In der Motorik
bleiben 21 von 288 Impulsfolgen und eine von 288 Tastenauswahlen
eindeutig der ersten Übung zuordenbar.

## Die vier geplanten Vergleiche

| Profil und Änderung | Zusätzliche Erhalte der ersten Übung | Starts mit Gewinn / Gleichstand / Verlust | Änderung der ersten Reaktion¹ | Änderung der Übernahme der zweiten Übung |
|---|---:|---:|---:|---:|
| Kortikal, vier statt einem Teil | +6 | 9 / 12 / 3 | −10 | +1 |
| Kortikal, Zellgruppen in vier Teilen | +5 | 8 / 9 / 7 | +13 | +1 |
| Hippocampal, vier statt einem Teil | +3 | 7 / 13 / 4 | +2 | −2 |
| Hippocampal, Zellgruppen in vier Teilen | −6 | 3 / 12 / 9 | −10 | +3 |

¹ Differenz der Anzahl an Fällen mit `changed` nach Lernen nur
im ersten Block. Alle Differenzen beziehen sich auf je 288
Fälle. Wir forderten mindestens 15 zusätzliche Erhalte und einen
Vorsprung auf mindestens zwölf Starts. Die beiden letzten Größen
durften jeweils um höchstens acht Fälle zurückgehen. Die übrigen
Schaltungen in der Abbildung dienen der Beschreibung. Sechs
Teile erreichen 21 beziehungsweise 20 Erhalte. Eine Rangfolge
aus diesen Ergebnissen braucht eine Prüfung mit neuen Starts.

## Warum ein Teil und die räumliche Schaltung getrennt stehen

Beim Aufteilen bleiben alle 3.072 visuellen und 840 motorischen
Kontakte gleich. Auch die 256 Kernzellen behalten je vier
plastische Kontakte mit gleichen Quellen, Anfangsgewichten und
Laufzeiten. Wir ändern deren Ziele. Schon ein einzelner Teil
nutzt eine gemischte Rangfolge. Damit ändern sich auch die
Kontaktlängen und die entfernungsabhängige Signalstärke. Die
hippocampalen Freisetzungsprofile folgen den neuen Endpunkten.

Bei der räumlichen Schaltung ändern sich im kortikalen Profil
über 24 Starts und beide Reihenfolgen hinweg 5.248 von 49.152
inneren Gewichten. Bei einer einzigen gemischten Gruppe sind
es 1.744. Bei vier Gruppen mit je einer Brücke pro Zelle sind
es 1.469 von 36.864 lokalen Gewichten und 433 von 12.288
Brückengewichten. Für den Vergleich der Teilung verwenden wir
daher die ebenfalls gemischte Einzelgruppe als Referenz.

Wir prüfen hier bei fester Topologie mit [Paarregel](visual_rules.md),
ohne Neuromodulation, Rückmeldung und Homöostase. Impulsfolgen
können auch dann auseinanderlaufen, wenn dieselbe Bewegung
möglich bleibt. In diesem Versuch fehlt eine Solltaste.
Die [Sensory-Auswahlaufgabe](../sensory_organization/confirmation.md)
prüft separat den Erhalt einer richtigen Zuordnung.

## Einzelne Schaltungen ausprobieren

Im Verzeichnis `research` baut der erste Befehl den regulären
Modellkern und den Versuch. Die weiteren Aufrufe verwenden
dieselbe Bildfolge. Weder ein Gast noch eine echte Tastatur
sind dafür erforderlich.

```sh
python3 -B -S -m sensory_model.build --offline --test --visual-placement
python3 -B -S -m sensory_model hemispheres --native
python3 -B -S -m sensory_model hemispheres --hemispheres 1
python3 -B -S -m sensory_model hemispheres --hemispheres 4 --layers 4
python3 -B -S -m sensory_model hemispheres --hemispheres 4 --clusters 4 --bridges 1
python3 -B -S -m sensory_model hemispheres --architecture hippocampal --hemisphere-sizes 64,192
```

Der Versuch verwendet ohne weitere Angaben Start 31720, das
kortikale Profil und vier gemischte Teile. Bei vier Schichten
bleibt eine der zwölf ersten Kernantworten exakt erhalten.
`parts.ab` und `parts.ba` zeigen die Änderungen ausgehender
Gewichte und die Kernimpulse der zwölf Prüfbilder pro Teil.
Bei `ab` und Lernen in beiden Blöcken sind es hier 498, 309,
514 und 344 Impulse. `counts.contacts.local` und `bridge` zählen
Kontakte der einmal gebauten Schaltung. `local_changed` und
`bridge_changed` summieren die Änderungen der beiden getrennten
Lernverläufe.

## Vollständige Prüfung

Die unabhängige Auswertung rekonstruiert die gerichteten
Verbindungen, die Eingangssignale und die ausgewählten Tasten.
Sie kontrolliert 672 Schaltungen, 3.316.992 Kontakte, 5.376
Lernverläufe und 69.888 Bildprüfungen einschließlich der
schwarzen Kontrollen. Alle 672 erneuten Simulationen stimmen
mit den gespeicherten Beobachtungen überein. Mit `--binary`
lässt sich jede Schaltung erneut simulieren.

```sh
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/visual-hemispheres
python3 -B -m sensory_model.visual_hemispheres "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_visual_hemispheres "$p.jsonl.xz" "$p-estimates.json.gz" --binary target/release/examples/visual_placement
python3 -B -m sensory_organization.visual_hemispheres_figure
```
