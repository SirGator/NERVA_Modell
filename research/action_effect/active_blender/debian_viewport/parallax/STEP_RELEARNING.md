# Selektives Umlernen nach geänderter Wirkung zweier Aktionen

Das native Gewebe änderte seine Vorhersage nach der Vertauschung der beiden
Rechtswirkungen. Auf der getrennt aufgenommenen Bestätigungsfamilie sagte
es bei **7/7** streng gematchten Rechtspaaren die neue Schrittweitenordnung
voraus. Alle **8/8** Linkspaare behielten die zuvor erworbene Erwartung. Ein
weiteres Rechtspaar mit drei abweichenden Feinimpulsen bleibt als
Beobachtungsfall getrennt im Archiv. [Vorabplan](STEP_RELEARNING_PLAN.md) · [Einzelantworten](step_confirmation/results/relearning.json)

| Fortsetzung ab gleichem Checkpoint | Alte Rechtsordnung | Neue Rechtsordnung | Erhaltene Linksordnung |
| --- | ---: | ---: | ---: |
| Vor weiteren Erfahrungen | 7/7 | 0/7 | 8/8 |
| 96 Erfahrungen mit unveränderter Zuordnung | 7/7 | 0/7 | 8/8 |
| 96 Erfahrungen mit vertauschten Rechtswirkungen | 0/7 | 7/7 | 8/8 |

In der veränderten Bedingung wurde bei jeweils identischem A und B die
aufgezeichnete nächste Bildfolge der beiden für rechts vorgesehenen
Motoranschlüsse vertauscht. Links erhielt der Graph dieselben Bildfolgen und
Motoranschlüsse wie in der chronologischen Kontrolle. Beide fortgesetzten
Arme begannen mit demselben gespeicherten Zustand. In den 96 zusätzlichen
Episoden protokollierte der Graph **4.801** Gewichtsänderungen nach dem Tausch
und **4.434** im unveränderten Vergleich. Die
erneute Prüfung blieb vollständig eingefroren und zurückgehaltenes Bild C
fehlte bei allen 32 Proben pro Arm.

Der Versuch belegt selektives Umlernen in diesem nativen Modell auf einem
Replay real aufgezeichneter Blender-Wirkungen. Beide Folgen des veränderten
Ports wurden extern als kontrollierte Umweltvariante zugespielt. Im
Vorhersagegraphen gab es keine Information darüber, welcher Port geändert
worden war. Damit ist eine veränderte Wirkungserwartung gemessen. Die
selbstständige Anwendung bei frei gewählten nächsten Handlungen bleibt eine
weitere Prüfung. [Geprüfte Speicherung des Modellzustands](FORECAST_RESTART.md) · [Echte live vor dem Tastendruck erfasste Vorhersage](step_live/README.md)

## Fortgesetzter Erwerb im laufenden Blender-Gast

Ein anschließender Live-Lauf vertauschte die beiden Rechtswirkungen in
einem frischen isolierten Gast. Alle acht Erfahrungen gingen unmittelbar nach
der tatsächlich quittierten Taste und der frischen Bildaufnahme in den
nativen Graphen ein. Nach sechs Erfahrungen kehrte sich bei demselben
Rohbildpräfix die Vorhersage der Schrittweiten um. Die unbeeinflusste
Linksordnung blieb erhalten. Die acht gespeicherten Zustände nach Episode
96 bis 104 enthielten **431** protokollierte Gewichtsänderungen. Bei der
vollständigen Wiederholung stimmten native Antworten und Checkpoints exakt
überein. Dieser Versuch betrifft einen bekannten visuellen Kontext mit
vorab festgelegter Tastenfolge. [Live-Erwerb mit physischer Rückmeldung](step_live_learning/README.md)

## Wiederholung

Das Prüfskript verwendet den bytegenau reproduzierten Zustand nach 96
Erwerbsepisoden. Nach 96 zusätzlichen Episoden liegen beide fortgesetzten
Zustände bei Episode **192**. Ein vollständiger zweiter Lauf erzeugte exakt
dieselben Antworten und Checkpoints. Die privaten Checkpoints werden vom
Skript erzeugt. [Zustand und Hash des nativen Programms](step_transfer/results/restart.json)

```bash
lab=action_effect/active_blender/debian_viewport/parallax
python3 -B -m action_effect.active_blender.debian_viewport.parallax.step_relearn \
  --binary /pfad/zum/nerva-active-blender-parallax-forecast \
  --checkpoint /pfad/zum/trainierten/continuous.nerva \
  --archive "$lab/step_transfer/results/observations.json.gz" \
  --confirmation "$lab/step_confirmation/results/observations.json.gz" \
  --confirmation-sha256 5549113bf2539f918c796fb0cea913ed67050532c7eacdf37e061b253016f9f0 \
  --reference "$lab/step_transfer/results/restart.json" \
  --work /pfad/zum/neuen/privaten/umlern-lauf \
  --verify-against "$lab/step_confirmation/results/relearning.json"
```
