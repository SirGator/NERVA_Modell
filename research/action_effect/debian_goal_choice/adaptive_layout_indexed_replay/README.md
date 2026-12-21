# Erkundungszustand pro tonischer Eingabefolge

Der Regler behält getrennte Zustände für höchstens
zwei exakt wiedererkannte tonische Impulsfolgen.
Jeder Eintrag verwendet die bestehende Regel mit
vier Fehlversuchen und einmaligem Gegentastentest.
Bei Platzmangel wird der am längsten ungenutzte
Eintrag entfernt. Der Index erhält die
Rezeptorimpulse des aktuellen Bildes. Die
Tastaturbelegung und die vorbereiteten Buchstaben
werden nur für die externe Reproduktion der
Gastwirkung verwendet.

Die Gegenprobe verwendet sechs archivierte Netzstarts.
Vier Läufe liefern jeweils nur eine tonische
Eingabe. Zwei Läufe enthalten sowohl sichtbare
Kontextwechsel als auch separate Belegungswechsel.
Die Randbedingungen stimmen mit den
[ursprünglichen VM-Aufnahmen](../adaptive_layout_live/README.md),
der [ersten Reglerprüfung](../adaptive_layout_recovery_live/README.md)
und der [gekreuzten Prüfung](../adaptive_layout_recovery_contexts/README.md)
überein. Jede alternative Aktionsfolge erhält
ihre eigenen Effektpulse aus den physisch
vermessenen Bildpaaren. Das Replay startet
keinen neuen Gast.

[Versuchsplan](PLAN.md) · [Indexierter Regler](indexed.py) · [Replay](study.py)

## Ergebnisse

Die indexierte Variante entspricht in allen vier
Einzelkontext-Verläufen exakt dem globalen Regler.
Bei den zwei Verläufen mit unabhängigem Bild- und
Belegungswechsel ändern sich die nativen Entscheidungen
nur im Netzstart 94551. Die Tabelle zählt wirksame
eigene Vorschläge in der zweiten Hälfte jeder Phase.

| Phase | Kontrolle | Global | Indexiert |
| --- | ---: | ---: | ---: |
| 1 · Kontext X | 9/12 | 9/12 | 9/12 |
| 2 · Wechsel zu Y | 11/12 | 11/12 | 11/12 |
| 3 · Rückkehr zu X | 6/12 | 12/12 | 6/12 |
| 4 · Tausch der Belegung bei X | 8/12 | 8/12 | 8/12 |
| 5 · Wechsel zu Y bei getauschter Belegung | 6/12 | 12/12 | 12/12 |
| 6 · Rückstellung bei Y | 9/12 | 9/12 | 9/12 |

Bei der Rückkehr zu X schlug der Motorhost die im
vorherigen Kontext Y wirksame Taste A vor. Der
globale Regler versuchte in Gelegenheit 5 die
Gegentaste. Der indexierte Regler hatte für X noch
Taste B als zuletzt wirksam gespeichert. Unter
seiner Auslöseregel zählten die Fehlversuche von A
in X daher nicht zur Fehlversuchsserie. Der native
Host blieb im indexierten Lauf in diesem
Abschnitt bei A. Erst in Abschnitt 5 versuchte
der indexierte Regler in Gelegenheit 5 die
Gegentaste.

Beide Regler führten genau einen Test aus.
Der globale Regler erreichte über die zwei
Mehrkontext-Verläufe in den zweiten Hälften
61 von 72 wirksame eigene Vorschläge, der
indexierte 55 von 72 und die Kontrolle
49 von 72. Diese Daten stützen in diesem
Protokoll keinen Ersatz des globalen Reglers
durch eine exakte Eingabeindizierung. Der
Vergleich betrifft zwei bekannte Tonusfolgen
mit stabilen RGB-Referenzen. Er prüft keine
Zuordnung bei verrauschter Wahrnehmung.

[Einzelentscheidungen](results/observations.json.gz) ·
[Auswertung pro Netzstart und Phase](results/summary.json)

```sh
python3 -B -m unittest action_effect.debian_goal_choice.adaptive_layout_indexed_replay.test_indexed \
  action_effect.debian_goal_choice.adaptive_layout_indexed_replay.test_results
python3 -B -m action_effect.debian_goal_choice.adaptive_layout_indexed_replay.study \
  --binary "$PWD/target/release/nerva-contextual-motor"
```
