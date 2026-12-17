# Kaltstart des Lernprozesses im laufenden Debian-Gast

**Die native Fortsetzung stimmte in 96/96 physischen Gelegenheiten mit
der durchlaufenden Referenz überein.** Davon lagen 64 Gelegenheiten nach
dem Kaltstart. Zwei frisch initialisierte Netzstarts liefen in zwei
flüchtigen Debian-Gästen ohne Netzwerk. Pro Gast wurde der autoritative
Motorprozess nach der 16. quittierten Gelegenheit beendet und aus
seinem Checkpoint neu gestartet. Der Gast und der unabhängig
initialisierte Referenzprozess liefen dabei weiter.
[Vorabplan](PLAN.md) · [Primärentscheidung](results/decision.json) ·
[Version des Checkpoint-Hosts](https://github.com/SirGator/NERVA_Modell/commit/74ae0716199e78af5628843e175b40ac1b773897)

| Netzstart und Kontextfolge | Gelegenheiten | Nach Kaltstart | Quittierte Tasten | Sichtbar vor / nach Kaltstart | Erhaltene offene Kopien mit Rückmeldung |
| --- | ---: | ---: | ---: | ---: | ---: |
| 94511 · A–B–A | 48 | 32 | 46 | 12 / 24 | 148 |
| 94512 · B–A–B | 48 | 32 | 48 | 12 / 12 | 150 |

Die Brücke führte pro Gelegenheit höchstens eine Taste aus und erst,
nachdem beide Prozesse denselben Vorschlag samt Quorum und Spikezeiten
geliefert hatten. Beide erhielten dieselbe quittierte Aktion und die
aus dem frischen RGB-Paar gebildeten Impulse. Ihre Rückmeldungen stimmten
exakt überein. Die zwei Warteentscheidungen blieben ohne Tastenmeldung.
Die zwei Gäste und jeweils wiederholten Gelegenheiten bilden die
Vergleichseinheiten dieses Tests.
[Physisches Journal und native Antworten](results/observations.json.gz)

## Erhalt des Kontexts und der offenen Einträge

Am Neustart war der vorbereitete Bildschirm vor und nach dem
Prozesswechsel bytegleich. Die Probe im alten Kontext ergab jeweils
dieselbe Motorantwort B beziehungsweise A. Der unmittelbar erneut
gespeicherte Zustand war bytegleich mit den Checkpoints beider
unabhängiger Prozesse vor der Unterbrechung. Je 16 ausstehende native
Ereignisse und die in der Tabelle aufgeführten offenen Kopien blieben
erhalten. Dateilänge, FNV-Prüfsumme und SHA-256 wurden außerhalb des
Motorhosts nachgerechnet. Die beiden Endcheckpoints nach Gelegenheit 48
waren je Start ebenfalls bytegleich.

Die nächste vorbereitete Kontextlage wurde erst nach diesem Vergleich
eingestellt. Die erste Taste dort ließ das Bild in beiden Gästen
unverändert, wie auch im jeweiligen durchlaufenden Referenzprozess.
Das Kriterium misst die exakte Fortsetzung einschließlich solcher
Fehler und unveränderter Wirkungen. Die sichtbaren Kontextlagen wurden
zwischen den Gelegenheiten vom Labor vorbereitet.
[Debian-Geometrie und Vergleichsversuch](../saturation_live/README.md)

## Reproduktion

Aus `NERVA_Modell/research` mit einer separat gebauten Binary des
angegebenen Checkpoint-Stands. Der Replay prüft jede Proposal- und
Feedbackantwort erneut in getrennten Prozessen und wiederholt den
Kaltstart mit identischen Checkpoint-Bytes. Mit `--private` rekonstruiert
er zusätzlich die Sensorimpulse aus allen festgehaltenen physischen
RGB-Paaren und prüft die gespeicherten privaten Checkpoints. Der Replay
startet keinen Gast.

```bash
python3 -B -m action_effect.debian_goal_choice.adaptive_restart_vm.verify verify
python3 -B -m action_effect.debian_goal_choice.adaptive_restart_vm.verify replay --binary "$CHECKPOINT_BINARY"
python3 -B -m action_effect.debian_goal_choice.adaptive_restart_vm.verify replay --binary "$CHECKPOINT_BINARY" --private "$PRIVATE_LAB"
```

Ein neuer physischer Durchlauf verwendet dieselbe vorbereitete,
schreibgeschützte Debian-Live-ISO und verlangt ein frisches privates
Verzeichnis außerhalb des Repositorys. Die veröffentlichten Dateien
enthalten Pulse, Quittungen, Prüfsummen und Bildhashes.

```bash
python3 -B -m action_effect.debian_goal_choice.adaptive_restart_vm.study --binary "$CHECKPOINT_BINARY" --private "$PRIVATE_LAB"
python3 -B -m action_effect.debian_goal_choice.adaptive_restart_vm.verify write
```
