# Begrenzte Erkundung in neuen Debian-Gästen

Zwei neue Netzstarts prüfen die im Archiv entwickelte
[Gegentasten-Erkundung](../adaptive_layout_replay/README.md)
mit echten Aktionen in isolierten Offline-Gästen. Pro Gast
vergleichen wir zwei lokal plastische Hosts gleicher
Initialisierung. Der Regler darf nach vier erfolglosen
Wiederholungen einer zuvor wirksamen Taste einen einmaligen
Versuch mit der Gegentaste auslösen. Seine Eingaben sind der
native Vorschlag und die native Wirkungsrückmeldung.
Der Gast wechselt bei identischem Startbild die
Tastaturbelegung und stellt sie anschließend wieder her.

[Versuchsplan und Kriterium](PLAN.md) · [Aufnahme](study.py) · [Prüfung](verify.py)

## Ergebnisse

Das vorab festgelegte Kriterium wurde erfüllt. In der
zweiten Hälfte der getauschten Belegung erzielte der
Reglerarm 16/16 wirksame native Entscheidungen und der
Kontrollarm 8/16. Nach Rückstellung waren es erneut
16/16 und 8/16. Die Tests der Gegentaste zählen dabei
als verbrauchte Gelegenheiten und nicht als Treffer.

| Belegung | Wirkung insgesamt, Kontrolle | Wirkung aus nativen Vorschlägen, Regler | Wirksame native Vorschläge in der zweiten Hälfte, Kontrolle / Regler |
| --- | ---: | ---: | ---: |
| Normal | 24/32 | 24/32 | 16/16 · 16/16 |
| Getauscht | 12/32 | 22/32 | 8/16 · 16/16 |
| Wiederhergestellt | 16/32 | 22/32 | 8/16 · 16/16 |

Seed 94541 benötigte in der getauschten Phase einen
Test bei Gelegenheit 5. Seed 94542 passte sich im
getauschten Abschnitt in beiden Armen an und benötigte
den Test bei Gelegenheit 5 nach der Rückstellung.
Der Regler griff im ersten Abschnitt nicht ein.
An beiden Eingriffsstellen wurde die Gegentaste
physisch quittiert und hatte die erwartete RGB-Wirkung.
In der zweiten Hälfte beider Abschnitte bestanden die
Entscheidungen des Reglerarms ausschließlich aus
nativen Vorschlägen.

Die Beobachtungen stammen aus zwei Netzstarts mit je
einem festen visuellen Kontext und einer binären
Wahl. Der Schwellenwert war durch die frühere
Replay-Studie festgelegt. Die Ergebnisse prüfen
diesen begrenzten Wechsel der Wirkung.

[192 physische Entscheidungen](results/observations.json.gz) ·
[Auswertung pro Netzstart und Phase](results/summary.json)

## Reproduktion

Aus `NERVA_Modell/research` mit der vorhandenen
`nerva-contextual-motor`-Binary aus `adaptive_motor`.
Die private Ausgabe muss in einem neuen Verzeichnis außerhalb
des Repositorys liegen. Das Replay nutzt die archivierten
Eingaben und kann zusätzlich die privaten RGB-Bilder prüfen.

```sh
python3 -B -m action_effect.debian_goal_choice.adaptive_layout_recovery_live.study \
  --binary "$PWD/target/release/nerva-contextual-motor" --private "$PRIVATE_LAB"
python3 -B -m action_effect.debian_goal_choice.adaptive_layout_recovery_live.verify \
  "$PRIVATE_LAB/observations.json.gz" --binary "$PWD/target/release/nerva-contextual-motor" \
  --private "$PRIVATE_LAB"
python3 -B -m unittest action_effect.debian_goal_choice.adaptive_layout_recovery_live.test_study
```
