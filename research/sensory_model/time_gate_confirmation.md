# 22 frühe Eingänge, 7.488 unveränderte Signalfolgen

Auf 24 neuen Starts erhält die Schaltung mit verzögerter
Hemmung und 330 µs Leitung zum Bildspeicher bei 22 frühen
Elektroden **alle 432 vollständigen Entscheidungsfälle**.
Auch die Impulsfolgen sämtlicher 675 nachgeschalteten Zellen
stimmen nach Zeitabgleich in allen 7.488 Prüfungen mit der
ungestörten Referenz überein. Nach einem oder zwei Fragmenten
abgebrochene Fragen lösen in keinem Fall aus. **Bei 23 frühen
Elektroden scheitern alle 432 Fälle.**

[Vorab veröffentlichter Plan][plan] · [Versuch](time_gate_confirmation.py) ·
[Archiv](results/time-gate-confirmation.jsonl.xz) ·
[Auswertung](results/time-gate-confirmation-estimates.json.gz) ·
[Nachrechnung](audit_time_gate_confirmation.py) · [Anleitung am Modell](full_cue.md)

![Freigegebene Elektroden an einem Beispiel und Anteil vollständiger Folgen bei drei Schaltungen](../sensory_organization/figures/time-gate-confirmation.svg)

## Der Unterschied zwischen Auslösen und Weiterleiten

Die [Vorserie](time_gate.md) legte die Einstellungen für
drei gleich große Netze fest. Alle bestehen aus 1.065 Zellen
und 22.880 Verbindungen. Je 128 hemmende Zellen leiten die
frühen Impulse zeitversetzt an sechs Auslöser weiter. Die
erste Kontrolle setzt das Gewicht dieser Ausgänge auf null.
Die zweite verkürzt die Laufzeit zum Bildspeicher von 330
auf 100 µs. Alle übrigen Einstellungen bleiben gleich.

Beim ersten Beispiel des Starts 31450 folgt auf die 22
frühen Eingänge eine Frage aus elf, acht und fünf Elektroden.
Die Gruppen kommen bei 2.058, 2.274 und 2.385 µs an.
Die Schaltung mit Hemmung löst 50 µs nach dem letzten
Fragment bei 2.435 µs aus. Ohne Hemmung genügt schon das
erste Fragment. Die früh eintreffenden Beiträge eines
Zeichens können bei der kürzeren Leitung vor der Freigabe
zu stark abklingen. Dann gelangen hier nur 22 der 24
Elektroden des ersten Zeichens zur Auswahl.

## Alle drei Varianten bei denselben Eingaben

Die Starts 31450 bis 31473 üben mit beiden Bedeutungen von
w und g in getrennten Netzen. Nach je 96 Übungen mit einem
Zeichen prüfen wir 156 Eingabefolgen je Bedeutung. Die
Zeitangaben jeder Elektrode der späteren Zeichen schwanken
unabhängig um bis zu 400 µs. Die Referenz verwendet die
ungestörten Bilder und Zeiten. **Gleich** verlangt alle
Impulse nach einmaligem Abzug der tatsächlich gemessenen
Zeitverschiebung. **Fälle** verlangt die richtigen Bewegungen
und Stille bei fehlendem Ziel für beide Bedeutungen und
beide Bildreihenfolgen. **Intern** prüft die exakte Auswahl
der Elektroden. **Transfer** prüft diese Auswahl bei h, r
und y ohne geübte Bewegung.

| Eingang und Schaltung | Gleich / 7.488 | Fälle / 432 | Intern / 432 | Transfer / 1.728 |
|---|---:|---:|---:|---:|
| Referenz, jede Variante | 7.488 | 432 | 432 | 1.728 |
| 22 gleichzeitig, Hemmung und 330 µs | 7.488 | 432 | 432 | 1.728 |
| 22 gleichzeitig, ohne Hemmung | 0 | 1 | 0 | 0 |
| 22 gleichzeitig, Hemmung und 100 µs | 182 | 169 | 0 | 89 |
| Zweimal elf, Hemmung und 330 µs | 7.488 | 432 | 432 | 1.728 |
| Zweimal elf, ohne Hemmung | 0 | 1 | 0 | 0 |
| Zweimal elf, Hemmung und 100 µs | 182 | 170 | 0 | 89 |
| 1 bis 22, Hemmung und 330 µs | 7.488 | 432 | 432 | 1.728 |
| 1 bis 22, ohne Hemmung | 4.340 | 96 | 18 | 1.141 |
| 1 bis 22, Hemmung und 100 µs | 180 | 168 | 0 | 87 |
| 23 gleichzeitig, Hemmung und 330 µs | 0 | 0 | 0 | 0 |
| 23 gleichzeitig, ohne Hemmung | 0 | 0 | 0 | 0 |
| 23 gleichzeitig, Hemmung und 100 µs | 0 | 0 | 0 | 13 |

Für die drei vollständigen Störbedingungen bis 22 feuern
beide gehemmten Varianten immer am dritten Fragment. Ohne
Hemmung geschieht das nur bei wechselnder Stärke in 1.840 von
7.488 Folgen. Bei 23 Eingängen feuern alle Varianten bereits
auf die Störung. Die Schwelle liegt bei 22,25. Die beobachtete
Grenze folgt damit direkt aus der gewählten Einstellung.

## Abgebrochene Fragen

Die Eingänge entsprechen bis zum Abbruch exakt der Prüfung
mit 22 frühen Elektroden. Nach dem Abbruch folgt kein Signal.

| Variante | Auslösung nach einem Fragment / 7.488 | Nach zwei / 7.488 |
|---|---:|---:|
| Hemmung und 330 µs | 0 | 0 |
| Ohne Hemmung | 7.488 | 7.488 |
| Hemmung und 100 µs | 0 | 0 |

Die Anzahl der Folgen mit Freigabe an die nachgeschalteten
Zellen ist bei beiden Abbrüchen jeweils identisch mit der
Anzahl der Auslösungen. Bei den vollständigen Fragen wird
die vorab geforderte Übereinstimmung von 99 % erreicht.
Auf allen 24 Starts beträgt der Vorsprung vor beiden
Kontrollen mindestens zehn Prozentpunkte. Auch bei jedem
Abbruch übertrifft der Rückgang der Auslösungen gegenüber
der Kontrolle ohne Hemmung diese Grenze auf allen 24 Starts.
Gefordert waren jeweils 20 Starts.

Die Prüfung belegt eine Wirkung dieser festen Verschaltung
für die angegebenen Größen und Zeiten. Die Länge der Frage
und die Zahl gleichzeitig aktiver Elektroden sind hier
begrenzt. Es gibt keinen Beleg dafür, dass die Schaltung
beliebige Bildgrenzen selbständig lernen kann.

## Nachrechnen

Die zweite Implementierung prüft 144 Netze, 171.216 Folgen,
58.242.639 Impulse und 1.769.472 Gewichte. Die 24 Starts
liefern die Einheiten der Prüfung. Die Bildvorlagen werden
innerhalb der Serie mehrfach verwendet.

~~~sh
cd research
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/time-gate-confirmation
python3 -B -m sensory_model.time_gate_confirmation "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_time_gate_confirmation "$p.jsonl.xz" "$p-estimates.json.gz"
python3 -B -m sensory_organization.time_gate_confirmation_figure
~~~

[plan]: https://github.com/SirGator/NERVA_Modell/blob/2c4617bdf482e7031e6216598abac43e69c1e59d/research/sensory_model/TIME_GATE_PLAN.md
