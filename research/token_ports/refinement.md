# Wiederholte Anpassung der neuen Bildpfade

**561 von 960 Bildern** werden mit allen vier gelernten Namen richtig
beantwortet. Gleich lange Übung mit festen Gewichten liefert 491.
Beim gleichmäßigen Verteilen der erlernten Gewichte pro Empfänger und
Vorzeichen bleiben 473. Das [Protokoll](refinement-protocol.md) sieht
672 als Qualitätsziel vor. Wir erreichen beide relativen Kriterien,
verfehlen das absolute Ziel.

## Was geändert wurde

Wie im Versuch zur [Erhaltung bestehender Kontakte](retention.md)
erhält jedes Bild 48 ms und das folgende Symbol 50 ms auf einer
durchgehenden Zeitachse. Nach 64 Paaren stehen Quellen und Ziele fest.
Jetzt sieht die Lernregel auch die Antwort mit bereits vorhandenen
neuen Pfaden. Die [lokale Regel](https://github.com/SirGator/NERVA/blob/f2ca15e/src/development/local_pairing.rs)
passt alle 16 Paare deren Beträge an. Die Versuche verwenden eingefrorene
sonstige Lernregeln und verändern die Synapsen im vorhandenen Simulator.
Keine Ausgabe erhält den zugehörigen Tokenreiz unmittelbar. Die Kopplung
an einen anfangs starken Eingang und die Auswahl der acht Portzellen
bleiben vorgegeben.

## Entwicklungsgraphen

Zahlen vollständiger Treffer nach 1, 4 und 16 zusätzlichen Zyklen auf
zehn Graphen, je 480 Bilder mit jeweils vier Zuordnungen.

| Regel | Rate | 1 | 4 | 16 |
|---|---:|---:|---:|---:|
| Fest | 0 | 285 | 308 | 297 |
| Roh | 0,002 | 278 | 300 | 297 |
| Roh | 0,01 | 274 | 307 | 364 |
| Roh | 0,04 | 303 | 346 | 202 |
| Zentriert | 0,002 | 276 | 298 | 295 |
| Zentriert | 0,01 | 275 | 317 | **388** |
| Zentriert | 0,04 | 289 | 351 | 232 |
| Angeglichen | 0,002 | 285 | 308 | 290 |
| Angeglichen | 0,01 | 282 | 296 | 304 |
| Angeglichen | 0,04 | 279 | 285 | 302 |

Die gewählte zentrierte Korrektur nutzt die gemeinsame Schwankung der
Quelle mit der späteren abzüglich der frühen Aktivität des Ziels. Die
höchste Rate verschlechtert die Leistung bei längerer Übung stark.
Die Angleichung der mittleren quadratischen Aktivität beider Zeitfenster
hat hier keinen vergleichbaren Vorteil.

## Bestätigung bei umgekehrter Folge

| Bedingung | Vollständig / 960 | Keine / 960 | Einzelne Treffer / 3.840 |
|---|---:|---:|---:|
| Lokal angepasst | 561 | 4 | 3.235 |
| Fest | 491 | 44 | 2.998 |
| Nach dem Lernen gleichverteilt | 473 | 21 | 3.027 |
| Ohne neue Pfade | 0 | 960 | 0 |
| Zufällige Quellen | 33 | 251 | 1.303 |
| Unabhängige Benennung | 0 | 947 | 13 |
| Ohne neue erregende Übertragung | 0 | 960 | 0 |
| Ohne neue hemmende Übertragung | 537 | 4 | 3.180 |

Die Auswertung belohnt vollständig korrekte Bilder und zieht
vollständige Fehlschläge ab. Gegen feste Gewichte gewinnt die Regel
110 Punkte mit Siegen auf 15/20 Graphen. Gegen gleichmäßig verteilte
Gewichte sind es 105 Punkte und 18/20 Siege. Beim Sperren der beiden
Quelltypen wurden keine wartenden Ankünfte abgebrochen. Die Hemmung
trägt 24 vollständige Bilder bei. Die stärkste Einzelabweichung
zwischen Graphen beträgt 45 Bilder bei 48 Versuchen pro Graph.
Graphstart und Reihenfolge wechselten gleichzeitig zwischen beiden
Reihen. Ihre Effekte lassen sich hier noch nicht trennen.

## Reproduktion

Die [Rohdaten](refinement) enthalten Bildentscheidungen, Spuren, neue
Kontakte und deren Beträge. Die summierten Prozesslaufzeiten betragen
532,02 und 441,55 Sekunden. Die gemessenen höchsten RSS-Werte je
Prozess liegen bei 18.376 und 92.628 KiB. Sie umfassen Prozessaufbau
und Auswertung und sind keine Schätzung des reinen Netzspeichers.

~~~sh
python3 -B research/token_ports/refinement.py
python3 -B research/token_ports/refinement.py --run /tmp/new-refinement --jobs 4
cargo test --manifest-path Modell/Cargo.toml --release --locked --example token_binding
~~~
