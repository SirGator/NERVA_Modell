# Gegentastentest nach vier erfolglosen Ausführungen

Der neue Regler zählt aufeinanderfolgende erfolglose
Ausführungen derselben Taste. Beim fünften gleichen
Vorschlag führt er einmal die Gegentaste aus. Nach einem
erfolglosen Test wartet er auf eine wirksame Aktion, bevor
er wieder eingreifen kann. Warten oder ein Wechsel der
ausgeführten Taste unterbricht die Fehlerserie. Der Regler
verwendet den nativen Vorschlag und die native
Effektrückmeldung.

Das native Replay reproduziert zuerst die aufgezeichneten
Kontroll- und Reglerläufe. Für den neuen Regler verwendet
es dieselben Netzstarts, tonischen Eingaben und zuvor
physisch vermessenen Folgen der Tastenaktionen.
Phasen und Belegung gehen nur in die Wiedergabe der
physischen Folgen ein. Ein Audit prüft für jede Phase,
dass genau eine Taste ein sichtbares Ergebnis erzeugt
und Warten keine sichtbare Wirkung hat. Damit entspricht
eine faire A/B-Wahl im Mittel einer sichtbaren Wirkung
bei jeder zweiten Gelegenheit.

| Zwei Netzstarts je Protokoll | Kontrolle | Global | Neuer Regler | Faire A/B-Wahl (Erwartungswert) |
| --- | ---: | ---: | ---: | ---: |
| Ursprüngliche Belegungswechsel | 39/48 | 45/48 | 45/48 | 24/48 |
| Belegungswechsel bei festem Bild | 32/48 | 48/48 | 48/48 | 24/48 |
| Gekreuzte Bild- und Belegungswechsel | 49/72 | 61/72 | 61/72 | 36/72 |

Gezählt werden wirksame eigene Vorschläge in den zweiten
Phasenhälften, einschließlich Wartegelegenheiten im
Nenner. Erzwungene Gegentastentests zählen nicht als
eigene Vorschläge. Der neue Regler und der globale
Regler liefern in allen sechs Netzstarts dieselbe
vollständige Folge aus Vorschlägen, Aktionen und
Rückmeldungen. Beide greifen insgesamt fünfmal ein.
Der Vergleich misst die Leistung in den vorhandenen
VM-Protokollen. Die Auswirkung eines Kaltstarts mit
anhaltend falschem Vorschlag vor der ersten wirksamen
Rückmeldung bleibt experimentell offen. Die neue Regel
für diesen Fall ist im Komponententest abgedeckt.

[Versuchsplan](PLAN.md) ·
[Einzelentscheidungen](results/observations.json.gz) ·
[Auswertung pro Phase und Protokoll](results/summary.json)

```sh
python3 -B -m unittest \
  action_effect.debian_goal_choice.adaptive_layout_miss_replay.test_recovery \
  action_effect.debian_goal_choice.adaptive_layout_miss_replay.test_results
python3 -B -m action_effect.debian_goal_choice.adaptive_layout_miss_replay.study \
  --binary "$PWD/target/release/nerva-contextual-motor"
```
