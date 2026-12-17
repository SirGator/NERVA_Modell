# LR-0090-I · Abschwächung ohne lokale motorische Rückmeldung

**Die zusätzliche Abschwächung verzögerte den Erwerb.** Nach 24
ursprünglichen Blöcken lösten neun von zwölf Netzen A richtig aus,
keines B. Die unbehandelte Kontrolle beherrschte in 12/12 Netzen
beide Ziele. Bei durchgehend unveränderter Zuordnung gelang die
vollständige Auswahl mit der Zusatzregel erstmals am Messpunkt
48 in allen zwölf Netzen und blieb an allen späteren Messpunkten
bis 120 erhalten.

[Vorabplan](PLAN.md) · [Rust-Eingriff](src/main.rs) ·
[Ablauf](capture.py) · [Auswertung](analysis.py) ·
[Archiv](results/observations.json.gz) · [Entscheidung](results/gate.csv)

## Tatsächlich zugestellte Motorkopie

Die [ursprüngliche Umkehrreihe](../reversal/README.md) und dieser
Versuch verwenden dieselben zwölf Netzstarts, 1.952 Zellen,
14.608 Kontakte und zeitgeordneten Eingaben. Die gemessenen
Debian-Folgen liegen als eine bekannte sensorische Impulsform vor.
Bei einer Umkehr werden die beiden Tasteneffekte während des
Lernens den jeweils anderen Motorports zugeordnet. Dieser Eingriff
erfolgt im Replay. Es gibt keine neue Tastatureingabe im Gast.

Die zusätzliche Regel verwendet zwei lokale Informationen pro
plastischem Merkmalskontakt. Hat das Merkmal im 64-ms-Fenster
gefeuert? Kam am Ziel über den festen verzögerten Motoranschluss
ein Signal an? Eine tatsächliche positive Zustellung wird im
Rust-Kern als `SynapticArrival` nach 31.500 µs beobachtet.
Das bloße Feuern einer Planmotorzelle ersetzt diese Zustellung
nicht. Bei aktivem Merkmal und fehlendem Eingang am Ziel sinkt
das Gewicht nach STDP einmal um 0,022 bis mindestens null.
Warten und eingefrorene Testkopien erhalten keinen Zusatzschritt.
Die Regel erhält weder Sollauswahl noch Bewertung oder Belohnung.
Das [Summenbudget](../budget/README.md) bleibt deaktiviert.

## Wechsel vor abgeschlossenem Erwerb

| Nach Block | Richtige Paare frei | Richtige Paare mit Zusatzregel | Doppelquoren mit Zusatzregel | Kein Quorum mit Zusatzregel |
| --- | ---: | ---: | ---: | ---: |
| 24 · ursprünglich | 12/12 | 0/12 | 0/24 | 15/24 |
| 72 · umgekehrt | 0/12 | 0/12 | 12/24 | 0/24 |
| 120 · wieder ursprünglich | 0/12 | 0/12 | 24/24 | 0/24 |

Bei Block 72 aktivierte B in 12/12 Fällen ausschließlich die nun
richtige Gruppe A. Das Ziel A aktivierte in allen zwölf Netzen
beide Gruppen. Nach der Wiederherstellung erreichten beide Ziele
stets Doppelquoren. Alle 576 Warteproben waren still, einschließlich
der wiederholten Ausgangszustände. Das [gemeinsame Kriterium je Netz](results/paired.csv)
scheiterte bereits an der ersten Phase. Der Befund lässt offen, wie
die Regel nach einem vollständig erworbenen ersten Paar umlernen
würde. Eine einzelne geänderte Auswahl belegt kein vollständiges
Umlernen.

Die [Zeitpunkte je Netz](results/checkpoints.csv) und
[Zusammenfassung](results/summary.csv) trennen native STDP-Ereignisse
von den zusätzlichen Gewichtsänderungen am Fensterende. Im ersten
Abschnitt der zwölf Netze betraf der Zusatzschritt 9.216 zulässige
Kontakte über alle Fenster, davon 5.184 mit positiver verbleibender
Stärke vor dem Eingriff. 192 erreichten dabei null. Der Hebel
wirkt auch auf den gemeinsamen Merkmalsweg beider Tasten.

## Wiederholung

Ab `NERVA_Modell/research` vergleicht der erste Aufruf die freien
Kontrollspuren und berechnet die Tabellen erneut. Der zweite baut
nur den separaten Host und wiederholt alle 48 Läufe. Drei Rust-Tests
und der vollständige Vergleich aller Ereignisse und Prüfpunkte
bestanden. Die 24 freien Kontrollverläufe stimmen einschließlich
der 264 späteren Prüfpunkte mit der Umkehrreihe überein.

```bash
bash action_effect/debian_goal_choice/depression/verify.sh
bash action_effect/debian_goal_choice/depression/verify.sh --replay
```
