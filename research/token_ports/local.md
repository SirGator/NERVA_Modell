# Erregende und hemmende Kontakte aus gepaarten Spike-Antworten

**Auf 20 neuen Graphen steigt die Zahl durch die Kontaktwahl von 337 auf 385 von
960 vollständig richtige Bilder. Die vorab festgelegten Anforderungen
werden verfehlt.** Bei 41 Bildern bleibt jede Zuordnung falsch,
gegenüber 21 bei der Referenz. Die Differenz im Punktmaß beträgt
daher nur 28. Elf von 20 Graphen gewinnen. Verlangt waren 96 Punkte
und 14 Graphen. Auch das getrennte Qualitätsziel von 672 Bildern
bleibt offen.

## Lernsignal

Für alle acht Ports werden vorbereitende Quellen in der Umgebung
gesucht. Die [gemeinsame Kontaktregel](https://github.com/SirGator/NERVA/blob/5b98c9a/src/development/local_pairing.rs)
vergleicht die eigene Antwort im Bildfenster mit der späteren Antwort
während des Symbols. Der Bildname regt nur den zugehörigen Eingabeport
an. Die Ausgänge sehen die Wirkung über ihre bisherigen Verbindungen.
Alle Beträge neuer Kontakte bleiben gleich. Alte Kontakte,
Zellparameter und die Zeitachse bleiben unverändert. Der Test
erfordert einen strikten Sieger mit aktuellem Spike unter jeder der
vier Umbenennungen. [Auswahl und Schwellen](local-protocol.md)
wurden vor der Messung festgelegt.

### Zehn Entwicklungsgraphen

| Variante | Alle vier / 480 | Keine / 480 | Einzeltreffer / 1.920 | Neue hemmende Kontakte / 10.240 |
|---|---:|---:|---:|---:|
| Bisherige Kovarianz | 213 | 17 | 1.446 | 0 |
| Rohes Antwortpaar | 222 | 9 | 1.525 | 9 |
| Zentriertes Antwortpaar | 222 | 8 | 1.506 | 465 |
| Zentriert, nur Erregung | 206 | 9 | 1.509 | 0 |
| Zentriert, nur Folgereiz | 199 | 8 | 1.450 | 337 |

Die Referenz reproduziert alle ursprünglichen Entwicklungsantworten.
Bei gleichen vollständigen Treffern gab eine vollständige
Fehlbenennung weniger den Ausschlag für die zentrierte Variante.

### Zwanzig neue Graphen, umgekehrte Reihenfolge

| Bedingung | Alle vier / 960 | Keine / 960 | Einzeltreffer / 3.840 |
|---|---:|---:|---:|
| Bisherige Kovarianz | 337 | 21 | 2.794 |
| Lokal, zentriert | 385 | 41 | 2.801 |
| Neue Erregung blockiert | 0 | 860 | 102 |
| Neue Hemmung blockiert | 358 | 33 | 2.773 |
| Keine neuen Kontakte | 0 | 839 | 121 |
| Zufall mit gleichen Vorzeichen | 0 | 533 | 483 |
| Unabhängige Benennung | 0 | 254 | 833 |

Die Regel bildete 19.239 erregende und 1.241 hemmende Kontakte.
Das Blockieren der neuen hemmenden Kontakte verringert die Zahl
vollständig richtiger Bilder um 27. Dabei bleiben 358 Lösungen
erhalten. Die Messung belegt einen Beitrag für diesen Aufbau und
diese Auswertung. Der Verlust aller vollständigen Antworten ohne
neue Erregung zeigt hier eine stärkere Abhängigkeit von diesem
Signalweg. Die [frühere Unterbrechung alter Eingänge](competition.md)
benutzte andere Graphen.

## Reproduktion

```sh
python3 -B research/token_ports/local.py
python3 -B research/token_ports/local.py --run /tmp/new-local --jobs 5
```

[Tabellen](local) enthalten jede Entscheidung, Eingabe- und
Ausgabespuren, Vorzeichen und Kontaktlisten der eingefrorenen
Versuchszweige. Die summierten Prozesslaufzeiten bei paralleler
CPU-Ausführung betragen 35,74 s und 106,12 s. Maximaler RSS pro
Prozess 16.412 bzw. 30.816 KiB. Der Versuch verwendet synthetische
Bilder im Arbeitsspeicher und keine reale Umgebung.
