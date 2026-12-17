# LR-0090-I · Umkehr erst nach vollständigem Erwerb

**Auch nach vollständigem Erwerb erreichte kein Netz eine exklusive
Umkehr.** Alle zwölf Netzstarts hatten nach 48 ursprünglichen Blöcken
beide Ziele korrekt ausgewählt. Nach 24 und nach 48 Umkehrblöcken
erreichten bei allen 24 Tastenzielen beide Gruppen das Quorum. Dies
galt mit und ohne zusätzliche Abschwächung um 0,022. Der Misserfolg
der [ersten Reihe](../depression/README.md) lässt sich daher in
diesem Versuchsbereich nicht allein auf einen zu frühen Wechsel
zurückführen.

[Vorabplan](PLAN.md) · [Ablauf](capture.py) · [Auswertung](analysis.py) ·
[Archiv](results/observations.json.gz) · [Entscheidung](results/gate.csv)

| Zeitpunkt | Ursprüngliche Paare | Umgekehrte Paare | Doppelquoren |
| --- | ---: | ---: | ---: |
| 48 · vor dem Wechsel | 12/12 | 0/12 | 0/24 |
| 72 · 24 Blöcke umgekehrt | 0/12 | 0/12 | 24/24 |
| 96 · 48 Blöcke umgekehrt | 0/12 | 0/12 | 24/24 |
| 120 · wieder 24 ursprüngliche Blöcke | 0/12 | 0/12 | 24/24 |

Die Tabelle gilt für beide Wechselarme. Die unveränderten
Kontrollfolgen blieben ab Block 48 bei allen Messungen in 12/12
Netzen erfolgreich. Die [Ergebnisse je Netz](results/checkpoints.csv)
und [Zusammenfassung](results/summary.csv) unterscheiden native
STDP-Ereignisse und zusätzliche Abschwächungen. In den letzten
24 Umkehrblöcken gab es im Zusatzarm über zwölf Netze noch 12.659
STDP-Ereignisse und 9.216 zusätzliche Gewichtsreduktionen. Die
freie Variante hatte in dieser Zeit keine Gewichtsereignisse.
Fortgesetzte Plastizität allein löste die Doppelquoren hier nicht.

## Reichweite und Wiederholung

Der Ergänzungslauf wurde nach der ersten Reihe mit denselben
Netzstarts und der bekannten Impulsform geplant. Wir verschoben
den Beginn der Umkehr um 24 Blöcke. Der unveränderte native Host
erhält weiterhin 120 Blöcke. Für eine mögliche Wiederherstellung
bleiben daher nur 24 statt 48. Die 24 unveränderten Kontrollfolgen
stammen aus dem früheren Archiv. Die neuen 24 Wechselverläufe
stimmten in allen Erwerbs- und lokalen Zustellspuren sowie
Prüfantworten bis Block 48 mit ihnen überein. Alle 576 Warteproben
blieben still, einschließlich der wiederverwendeten Kontrollproben.

Ab `NERVA_Modell/research` prüft der erste Aufruf die gespeicherten
Ereignisse und Tabellen. Die zwei weiteren Befehle bauen denselben
Rust-Host und wiederholen die neuen Läufe. Der vollständige
Ereignisvergleich bestand.

```bash
python3 -B -m action_effect.debian_goal_choice.depression_late.analysis verify
cargo build --offline --locked --release --manifest-path action_effect/debian_goal_choice/depression/Cargo.toml --target-dir target
python3 -B -m action_effect.debian_goal_choice.depression_late.analysis replay
```
