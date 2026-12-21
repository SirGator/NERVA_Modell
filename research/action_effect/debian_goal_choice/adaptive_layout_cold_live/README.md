# Erste wirksame Aktion nach einem Sensory-Kaltstart

Die native Vorprüfung umfasste 128 Kombinationen aus
Netzstart und A/B-Belegung. Sie simulierte ausschließlich
die zuvor physisch vermessenen Folgen und endete bei der
ersten nativen Effektrückmeldung. Die längste Serie
gleicher fehlgeschlagener Tasten vor diesem Effekt
bestand aus vier Ausführungen. In zehn Kombinationen
wechselte der Host nach vier anfänglich gleichen Fehlern
selbstständig zur wirksamen Taste.

Der Live-Versuch verwendet aus diesen zehn Fällen den
kleinsten Seed je Belegung. Das sind 94613 mit vertauschter
und 94615 mit regulärer Belegung. Pro Seed startet ein
frischer Offline-Gast. Die vier Motorhosts beginnen mit
demselben neuronalen Zustand und erhalten jeweils die
physischen Bildrückmeldungen zu ihren eigenen Aktionen.
Das RGB-Ausgangsbild bleibt über die zwölf Gelegenheiten
jedes Gastes gleich. Die gezielte Auswahl ist eine
Funktionsprüfung am Schwellwert des Reglers.

[Versuchsplan](PLAN.md) · [Native Vorprüfung](results/screen.jsonl)

Die Befehle verwenden das Arbeitsverzeichnis `research`.
`CAPTURE` bezeichnet einen neuen lokalen Pfad für
VM-Protokolle und Rohbilder.

```sh
python3 -B -m action_effect.debian_goal_choice.adaptive_layout_cold_live.screen
python3 -B -m action_effect.debian_goal_choice.adaptive_layout_cold_live.study \
  --binary target/release/nerva-contextual-motor --private "$CAPTURE"
python3 -B -m action_effect.debian_goal_choice.adaptive_layout_cold_live.verify \
  "$CAPTURE/observations.json.gz" --binary target/release/nerva-contextual-motor \
  --private "$CAPTURE"
```

| Arm | Erster sichtbarer Effekt je Seed | Erster eigener wirksamer Vorschlag je Seed | Sichtbare Effekte gesamt | Eigene wirksame Vorschläge in der zweiten Hälfte |
| --- | ---: | ---: | ---: | ---: |
| Kontrolle | 5 / 5 | 5 / 5 | 16/24 | 12/12 |
| Globaler Regler | 5 / 5 | 5 / 5 | 16/24 | 12/12 |
| Vier Fehlversuche | 5 / 5 | 5 / 5 | 16/24 | 12/12 |
| Drei Fehlversuche | 4 / 4 | 5 / 6 | 16/24 | 12/12 |

Die Seeds stehen in der Reihenfolge 94613 und 94615.
Der Regler mit drei Fehlversuchen greift in beiden
Gästen genau bei Gelegenheit vier ein. Seine
Gegentaste erzeugt einen sichtbaren Effekt, der im
Motorhost als physische Rückmeldung ankommt. Je Gast
tritt anschließend eine weitere erfolglose eigene
Aktion auf. Die Zahl der sichtbaren Effekte und der
wirksamen eigenen Vorschläge in der zweiten Hälfte
ändert sich dadurch nicht. Der Vier-Fehlversuche-
Regler greift in keinem der beiden Gäste ein.

[Protokoll der 96 physischen Entscheidungen](results/observations.json.gz) ·
[Auswertung je Netzstart](results/summary.json)
