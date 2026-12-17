# Blindtest an Innenpositionen

Bei identischem A/B sagte das trainierte Gewebe die Bewegungsrichtung
beider tatsächlich ausgeführten Aktionen voraus. Es traf 6/6 Rückkehren
und 6/6 Fortsetzungen in einen im Erwerb ungesehenen Bildzustand. Die
relative schnelle Feldantwort für die physisch nähere Fläche stimmte
blind nur in je 1/6 Fällen. Damit erfüllte die Wiedergabe das
Vorzeichenkriterium und verfehlte das räumliche Kriterium.
[Vorabplan](INTERIOR_PLAN.md) · [Native Einzelantworten](results/interior.json.gz)

| Arm oder Messzeitpunkt | Zeichen Rückkehr | Zeichen Fortsetzung | Zeichen und Feldordnung Rückkehr | Zeichen und Feldordnung Fortsetzung |
|---|---:|---:|---:|---:|
| Lernend, C ausgeblendet | 6/6 | 6/6 | 1/6 | 1/6 |
| Eingefroren, C ausgeblendet | 0/6 | 0/6 | 0/6 | 0/6 |
| Bestätigung getrennt, C ausgeblendet | 0/6 | 0/6 | 0/6 | 0/6 |
| Vorbewegung direkt fortsetzen | 0/6 | 6/6 | 0/6 | 5/6 |
| C tatsächlich eingelesen, alle drei Arme | 6/6 | 6/6 | 5/6 | 6/6 |

Die beiden Bewegungszeichen stimmten in allen sechs gepaarten
Vorgeschichten. Der lokale Vorhersagecode und die gesamten frühen
Feldantworten blieben exakt gleich, wenn dasselbe C später tatsächlich
eingelesen wurde. Die beiden Kontrollarme besaßen identische Budgets von
166.892 Zellen, 515.652 Kontakten und 40 Feldern. Bei beiden Aktionen
verteilten sich die sechs blinden Feldränge auf einen korrekten Rang,
zwei Gleichstände und drei verkehrte Ränge. Die Treffer stammten beide
aus derselben Tiefenanordnung.

Die zwei physisch aufgezeichneten Folgen je Prüfpunkt hatten identische
RGB-Prüfsummen für A und B, identische vollständige 32×20- und
8×8-Impulsvektoren und entgegengesetzte quittierte Bewegungen am
gemeinsamen B. Der Rückkehrreiz entsprach A auf allen drei Ebenen.
Das Bild nach der Fortsetzung unterschied sich auf allen drei Ebenen
von A und B. Die 13 Testbilder, ihre Tonik und die vollständigen Mengen
signierter Rezeptoradressen überschnitten sich mit keinem der 22
Erwerbsbilder oder deren jeweiliger Codierung. Die beiden Bewegungsarten
und die Zeilennummern sind im Vorabplan festgehalten.

Eine feste Zuordnung von Aktion zu Bewegungszeichen würde auf dieser
Kamera ebenfalls alle Zeichen liefern. Die Kontrollen zeigen, dass
das native Netz die Zeichen aus quittierten Zusammenhängen erwarb.
Die getrennte Rangmessung prüfte zusätzlich eine Eigenschaft, die eine
Aktionskennung allein über die beiden Tiefenanordnungen hinweg nicht
festlegt. Die korrekten Spätantworten nach C zeigen, dass das Gewebe
diese Eigenschaft aus dem tatsächlichen Bildwechsel viel häufiger
abbildete. Die vorliegende Prüfung las keinen vorausgesagten RGB-
Endzustand aus und führte keine freie Motorwahl durch. Die sechs Paare
stammen aus zwei schon verwendeten Szenen und demselben deterministischen
Netzaufbau.

## Reproduktion

Der Vergleich verwendet den unveränderten
[Drei-Zustands-Host](https://github.com/SirGator/NERVA_Modell/blob/570291513e9b354dc7df19330ee656d816db113c/research/action_effect/active_blender/local_motion/parallax_forecast/EVIDENCE.md).
Sein SHA-256 lautet
`2e9dd12ae459e32f04d112c58c807e8e375395bf2d3ed525ed6395454f49e76e`.
Die neun bestehenden Tests der Schrittweitenserie liefen durch. Die
vollständige Wiederholung reproduzierte das komprimierte Archiv
einschließlich der nativen Spuren bytegleich. Der SHA-256 lautet
`2757f427cc4b7eecf6a1d1672b7b40fd62421b00e7a2d289ab2fb7c5dc768c1b`.

Der folgende Befehl läuft ab `NERVA_Modell/research` mit dem genannten
gepinnten Binary unter `host` und einer freien Ergebnisdatei.

```bash
study=action_effect/active_blender/debian_viewport/parallax
python3 -B -m action_effect.active_blender.debian_viewport.parallax.step_confirmation.interior \
  --source "$study/step_transfer/results/observations.json.gz" \
  --confirmation "$study/step_confirmation/results/observations.json.gz" \
  --binary "$host" --output "$neue_ausgabe" \
  --verify-against "$study/step_confirmation/results/interior.json.gz"
```
