# Gezielte Erfahrung nach dem Tausch der Tastenwirkung

Im [VM-Versuch](../adaptive_layout_live/README.md) fand ein
Netzstart die neue wirksame Taste, der andere führte sie
im getauschten Abschnitt nie aus. Das Replay setzt deshalb
bei beiden Netzstarts unmittelbar nach den ersten 16
unveränderten Gelegenheiten an. Bis dahin reproduziert
jeder Zweig alle ursprünglichen Vorschläge und Rückmeldungen.

Für die ersten 1, 2, 4 oder 8 Gelegenheiten nach dem Tausch
setzt das Labor dieselbe wirksame HID-Taste in zwei
gepaarten Zweigen. Ein Zweig erhält die aus den echten
Gastbildern gewonnenen Effektpulse. Der andere erhält die
gleiche Motorkopie mit stummgeschaltetem Effektkanal.
Ab Ende des Eingriffs entscheidet der native Host selbst,
und beide Zweige erhalten die gemessene Wirkung ihrer
jeweils gewählten Taste aus dem physischen Referenzarchiv.
Die erzwungenen Erfahrungen gehen nicht in die Zahl
selbst gewählter wirksamer Handlungen ein. Die
zweite Hälfte des getauschten Abschnitts verwendet in
allen Zweigen autonome Entscheidungen.

Das Replay verwendet feste Bildpaare und zwei bereits
beobachtete Netzstarts. Es prüft, ob die gezielte
Erfahrung in diesen Zuständen genügt. Die Entscheidung,
welche Taste getestet wird, stammt vom Labor. Es handelt
sich um eine Diagnose für den nächsten Live-Versuch.

```sh
python3 -B -m action_effect.debian_goal_choice.adaptive_layout_replay.study \
  --binary "$PWD/target/release/nerva-contextual-motor"
```

## Gemessene Wirkung der gezielten Erfahrung

| Netzstart | Ohne Eingriff | Eine Erfahrung mit Effektpulsen | Gleiche Taste mit stummem Effektkanal |
| --- | ---: | ---: | ---: |
| 94531 | 7/16 | 11/15 | 2/15 |
| 94532 | 0/16 | 11/15 | 0/15 |

Die Werte zählen ausschließlich die nach dem Eingriff
selbst gewählten wirksamen Handlungen im getauschten
Abschnitt. Beim zuvor erfolglosen Netzstart genügte eine
quittierte Handlung mit passenden Effektpulsen, um die
weitere Auswahl zu verändern. Die gleiche Handlung mit
stummgeschaltetem Effektkanal reichte bei diesem
Netzstart auch nach acht Wiederholungen nicht für
eine wirksame selbst gewählte Handlung. Bei zwei oder
mehr Erfahrungen mit Effektpulsen war die erste folgende
eigene Wahl dieses Netzstarts bereits wirksam.
[Alle Dosen und vollständige Protokolle](results/summary.json) ·
[Beobachtungen](results/observations.json.gz)

## Erkundung nach ausbleibender Wirkung

Eine äußere [Motorsteuerung](recovery.py) merkt sich die
zuletzt anhand nativer Rückmeldung wirksame Taste.
Scheitert dieselbe Taste viermal hintereinander und wird
erneut vorgeschlagen, versucht die Steuerung einmal die
Gegentaste. Erst eine weitere beobachtete Wirkung
schaltet einen späteren Eingriff frei. Warten oder ein
anderer Vorschlag unterbricht die Fehlerfolge nach
Ausführung. Der Ablauf erhält keine Bezeichnung der
Belegung, keine Pixelzählung und keine Solltaste.
Der Schwellenwert wurde anhand der vorliegenden
Replays gewählt.

| Netzstart | Eingriff im getauschten Abschnitt | Wirksame native Entscheidungen in der zweiten Hälfte ohne Steuerung | Mit Steuerung |
| --- | ---: | ---: | ---: |
| 94531 | Gelegenheit 5 | 7/8 | 8/8 |
| 94532 | Gelegenheit 10 | 0/8 | 5/8 |

Die Tabelle zählt nur unveränderte native Vorschläge.
Der Eingriff bei Gelegenheit 10 wird deshalb in der
rechten Spalte nicht als Treffer gewertet. Nach
Rückstellung der Belegung erzielen beide Zweige in den
letzten acht Gelegenheiten wieder 8/8 je Netzstart.
Die Steuerung verhielt sich im ersten Abschnitt wie
die ursprüngliche Auswahl. Die Wiederholung prüft
zwei bekannte Verläufe auf aufgezeichneten Bildpaaren.
Ein Live-Nachweis mit neuen Netzstarts steht aus.

[Entscheidungen und Rückmeldungen](results/recovery-observations.json.gz) ·
[Auswertung pro Netzstart und Phase](results/recovery-summary.json)

```sh
python3 -B -m unittest action_effect.debian_goal_choice.adaptive_layout_replay.test_recovery
python3 -B -m action_effect.debian_goal_choice.adaptive_layout_replay.recovery_study \
  --binary "$PWD/target/release/nerva-contextual-motor"
```
