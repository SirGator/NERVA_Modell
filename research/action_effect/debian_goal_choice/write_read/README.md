# LR-0090-I · Getrennte Lern- und Prüfphasen bei der Zielauswahl

**Alle zwölf Netzstarts erwarben beide Zuordnungen, kehrten sie um
und stellten sie anschließend wieder her.** Das gelang mit erhöhten
Schwellen während des Lernens und einer stärkeren verzögerten
Motorleitung. Die Verstärkung allein, die bisherige Referenz und die
eingefrorene Kontrolle verfehlten die gemeinsame Folge jeweils in
12/12 Fällen. Die [vorab festgelegten Kriterien](PLAN.md) wurden
[erfüllt](results/gate.csv).

Untersucht wurde ein von außen geschalteter Wechsel zwischen
Lern- und Prüfphase an einer bekannten Impulsform im Replay. Ob
das Gewebe diesen Wechsel selbst erzeugen oder dieselbe Leistung
im laufenden Gast erbringen kann, bleibt offen.

## Eingriff und Kontrollen

Der [Rust-Host](src/main.rs) übernimmt den [ursprünglichen Graphen](../native/README.md)
mit 1.952 Zellen und 14.608 Kontakten. In jedem aktiven Lernarm
laufen lokales Paarlernen und die [Abschwächung um 0,022](../depression/PLAN.md)
bei fehlender motorischer Zustellung weiter. Geändert werden im
Erwerb nur die Schwellen der 16 Planmotoren und die Stärke der 16
festen verzögerten Motorleitungen. Die zwölf Netzstarts 93601–93612
erhalten dieselben Motor- und Sensorverläufe wie im [späten Wechsel](../depression_late/README.md).
Die Tastenwirkungen stammen aus Debian-Aufnahmen. Die Umkehr wird im
Replay durch Tausch der Sensorfolgen erzeugt.

Jeweils 48 Blöcke mit ursprünglicher Zuordnung, 48 Blöcke mit
vertauschter Zuordnung und 24 Blöcke mit ursprünglicher Zuordnung
laufen auf einem fortgesetzten Zustand pro Netzstart und Variante.
Daneben bleibt die Zuordnung in einer gepaarten Reihe durchgehend
gleich. Jede Probe erhält auf einer verworfenen Kopie bei ausgeschaltetem
Lernen die ursprüngliche Schwelle 1,0 und Motorleitung 1,15. Die
Zielimpulse allein lösen die Antwort aus. Beide Ziele müssen je
genau die geforderte Gruppe mit mindestens sechs von acht Stimmen
ins Quorum bringen. Warten muss stumm bleiben.

| Erwerbsvariante | Schwelle / Leitung | Block 48 | Block 96 umgekehrt | Block 120 wiederhergestellt | Gemeinsam | Gemeinsam ohne Wechsel |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Referenz | 1,0 / 1,15 | 12/12 | 0/12 | 0/12 | 0/12 | 12/12 |
| Nur Verstärkung | 1,0 / 1,8 | 12/12 | 0/12 | 0/12 | 0/12 | 12/12 |
| Phasentrennung | 1,6 / 1,8 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 |
| Eingefroren | 1,6 / 1,8 | 0/12 | 0/12 | 0/12 | 0/12 | 0/12 |

[Netzpaare](results/paired.csv) · [Prüfpunkte](results/checkpoints.csv) ·
[Zusammenfassung](results/summary.csv)

Unter Phasentrennung waren nach 36 Blöcken noch keine vollständigen
Zielpaare abrufbar. Am Messpunkt 48 gelangen alle zwölf. Schon am
ersten Messpunkt während der Umkehr nach 24 weiteren Blöcken
gelangen sämtliche vertauschten Paare. Referenz und reine
Verstärkung zeigten am Ende der Umkehr 24/24 doppelte Quoren.
Alle 1.152 Warteproben waren still, einschließlich mehrfach
verwendeter Ausgangszustände.

## Vorzeitige Antworten

Die beiden aktiven Merkmalszellen je Tasteneffekt können zusammen
höchstens 1,5 vor Leitungsdämpfung liefern. Bei hinreichend geringem
Restpotential reicht das allein nicht für Schwelle 1,6. Der Test
prüft die tatsächlich eintreffenden motorischen Signale und die
Entladungszeit jeder Planmotorzelle.

Während der 48 Umkehrblöcke gab es je Arm 1.152 Tastenerfahrungen
und 576 Wartefenster. Bei Referenz und reiner Verstärkung traten in
allen 1.152 aktiven Fenstern zusammen jeweils 15.844 vorzeitige
Planmotor-Spikes auf. Mit Phasentrennung gab es keinen. Bei
31.500 µs stimmten dort alle 9.216 Entladungen mit den tatsächlich
zugestellten verzögerten Motorsignalen überein. Spätere Entladungen
blieben aus. Diese Zuordnung der Planmotoraktivität zur Zustellung
galt unter Phasentrennung und bei eingefrorenem Lernen für sämtliche
Erwerbsfenster beider Reihen.

[Zeitmessung je Netz](results/timing.csv) · [Zählungen je Abschnitt](results/timing_summary.csv)

Der Unterschied zur reinen Verstärkung spricht dafür, dass die
vorzeitigen Planmotor-Spikes das Umlernen störten. Die Schwellenänderung
beeinflusst auch die Gesamtaktivität. Zur genaueren Prüfung wären
Kontrollen mit gleicher Aktivität, zeitversetztem Motorweg außerhalb
des Lernfensters und umgekehrter Versuchsreihenfolge sinnvoll.
Eine praktische Bestätigung würde die tatsächliche Tastenzuordnung
im Gast wechseln und die vom Netz gewählte Taste anhand des erreichten
Bildes bewerten. Der Wiedererwerb allein weist keine unabhängige
Erinnerung an die alte Zuordnung nach.

## Wiederholung

Ab `NERVA_Modell/research` vergleicht der erste Aufruf die
[gespeicherten Ereignisse](results/observations.json.gz) mit früheren
Referenzläufen und berechnet die sechs Tabellen aus ihnen erneut.
Der zweite Aufruf baut den separaten Host und wiederholt alle
96 Zustandsverläufe. Vier Rust-Tests, der vollständige Ereignisvergleich
und die Prüfung aller 24 historischen Referenzverläufe bestanden.

```bash
bash action_effect/debian_goal_choice/write_read/verify.sh
bash action_effect/debian_goal_choice/write_read/verify.sh --replay
```

[Versuchsablauf](capture.py) · [Externe Auswertung](analysis.py)
