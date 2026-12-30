# Eine gelernte Frage umkehren und zurückwechseln

Die experimentelle Option `--continuous` verbindet die
[Vorhersage](regulation.md) mit einer lokalen Begrenzung der
eingehenden Gewichte und 32 zusätzlichen hemmenden Kontakten.
Die Kontakte führen vom gemeinsamen motorischen Vorimpuls zu den
Auswahlzellen. Der Vorimpuls ist während aller Übungen gleich, auch
wenn eine Bewegung ausbleiben soll. Das Modell erhält im Test nur
RGB-Änderungen und deren Zeitpunkte.

## Drei getrennte Stände erzeugen

Aus `NERVA_Modell/research` mit dem benachbarten Framework
`NERVA` auf dem Zweig `feature/model-budget` sind folgende
Befehle möglich. Der Betrieb benötigt nach dem Build nur die
Python-Standardbibliothek.

~~~sh
cargo build --locked --release --example sensory_organization
d=$(mktemp -d)
python3 -B -m sensory_model train "$d/anfang" --continuous
python3 -B -m sensory_model lessons --world 1 --offset 2 --blocks 4 |
    python3 -B -m sensory_model learn "$d/anfang" "$d/wechsel"
python3 -B -m sensory_model lessons --world 0 --offset 6 --blocks 4 |
    python3 -B -m sensory_model learn "$d/wechsel" "$d/rueckkehr"
~~~

Der Befehl `lessons` erzeugt Schulungsmaterial für die vorhandene
Schnittstelle `learn`. Ein Block enthält 48 Einzelübungen. Die
Option `--world` verändert ausschließlich, wann die Motorik eine
Demonstration erhält. Die Bildreize sind für beide Bedeutungen
gleich. Mit `--alternate` tauschen die Bewegungen von i und m sowie
c und x. `--offset` gibt die Zahl vorangegangener Blöcke bei der
Auslosung der Reihenfolge an. Sie überspringt keine Ereignisse
im Modell. Die erzeugten Folgen enthalten nur `frames` und `effect`.

Die Beispiele verwenden die Standardstartnummer 30530 und die
Ansicht `bold`. Bei einem anderen `--seed` dieselbe Startnummer
auch für `lessons` verwenden. Von ihr hängen die Motoradressen und
die Übungsreihenfolge ab. Die Befehle `train` und `learn` benötigen
je ein neues Zielverzeichnis. Die Eingewöhnung der Vorstufe bleibt
beim Weiterlernen erhalten.

## Dieselben vier Prüfungen wiederholen

~~~sh
for m in anfang wechsel rueckkehr
do
    for s in wim gim w-m g-m
    do
        python3 -B -m sensory_model sample "$s" --dx=1 --dy=-1 |
            python3 -B -m sensory_model predict "$d/$m"
    done
done
~~~

Die Eingaben enthalten weder die Bedeutung noch den richtigen
Ausgang. Der Bindestrich steht für eine leere Position. Auf dem
genannten Start ergeben die erneut geladenen Stände folgende
Motorentscheidungen.

| Folge | Nach 96 Übungen | Nach 192 weiteren, umgekehrt | Nach weiteren 192, ursprünglich |
|---|---:|---:|---:|
| wim | 3 | 1 | 3 |
| gim | 1 | 3 | 1 |
| w-m | still | 1 | still |
| g-m | 1 | still | 1 |

Beim Wechsel bleibt die Zuordnung von i zu 3 und m zu 1 erhalten.
Was sich ändert, ist die angeforderte Bildposition. Der
[Integrationstest](test_continuous.py) vergleicht auch die Dateien
nach insgesamt 480 Übungen mit einem ununterbrochenen Durchlauf
derselben 480 Übungsfolgen. Die zwei nativen Zustände und das
Manifest sind bytegleich. Die Gleichheit betrifft die unterbrochene
und durchgehende Ausführung derselben Übungsgeschichte. Das
zurückgelernte Netz kann intern vom Stand nach 96 Übungen abweichen.

## Schaltung und Grenzen

Die [Option](model.py) verwendet für jede Auswahlzelle, Motorzelle
und Vorhersagezelle die [lokale Grenze](retention_pilot.md) nach
jeder einzelnen Übung. Die über 32 Kontakte verteilte Hemmung hat
Stärke 0,44 und eine Laufzeit von 7.400 µs. Die gemeinsame Stärke
der Demonstration an den Auswahlzellen beträgt 0,92. Die 675
Zellen und 20.192 Kontakte umfassen die Auswahl und Motorik.
Die [gelernte Vorstufe für die Bildlage](../sensory_organization/alignment.md)
ist separat vorgeschaltet. Die Lernregel bleibt `PairStdp`.

Der neue Zustand hat Format 3. Die [Varianten](README.md) mit und
ohne Vorhersage in den Formaten 2 und 1 bleiben lesbar. Ein Wechsel
der Schaltung innerhalb eines gespeicherten Zustands ist ausgeschlossen.
Die optionale Schaltung lässt sich mit `python3 -B -m sensory_model
demo --continuous` auch ohne eigene Dateien ausprobieren.

Die vier Beispiele sind ein Funktionstest. Die [Untersuchung auf
24 neuen Starts](reversal.md) zählt 420 von 432 Fällen, bei denen
alle drei Phasen gelingen. Die [Vorserie](reversal_pilot.md) zeigt
den Verlauf über mehrere Blöcke. Die [Schwierigkeit
beim Umlernen](switches.md) und die Empfindlichkeit gegenüber den
Zeitpunkten des Eingangs erfordern eigene Vergleiche. Eine eindeutige
Bewegung bei einem ungeübten Zeichen kann weiterhin vorkommen.
Es gibt keine Anbindung an eine reale Tastatur.
