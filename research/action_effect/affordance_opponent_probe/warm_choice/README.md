# Fortgesetzte Wahl nach gemeinsamer Erfahrung

**Der intakte Vergleichspfad reduzierte unmittelbare Rückwege. Die
gleichverteilte Zufallswahl erreichte bei allen vier Starts mehr
verschiedene Ansichten.** Die vorab festgelegten Anforderungen an
Abdeckung und sichtbare Wirkungen wurden in beiden Darstellungen
verfehlt. Damit entfällt die vorgeschlagene physische Folgeprüfung.

## Was die Sitzung verändert

Die [Prüfung mit vorhersageabhängiger früher Wahl](../forecast_vote/README.md)
verwendete für jedes Zentrum einen eigenen Graphen. Hier erlebt ein
einziger Graph zunächst die 84 Kombinationen aus ursprünglicher Ansicht
und ausgeführter Taste je zweimal. Beim Abruf bleibt die Plastizität
in den aktiven Armen eingeschaltet. Die geringere Wiederholungszahl,
der Wechsel zwischen Ansichten und der Übergang zu selbst gewählten
Erfahrungen ändern sich gemeinsam. Unterschiede zur früheren Studie
lassen sich keiner dieser Ursachen allein zuordnen.

Jeder der vier neuen Starts beginnt mit identischen Motorbindungen und
Übergängen für alle nativen Arme. Der letzte Kontrollschritt ist ein
gemessener Anschlag von Hoch in der ursprünglichen Anfangsansicht.
Er lässt das Bild unverändert. Damit bleibt die vorangegangene
sensorische Spur beim Start der eigenen Folge leer. Der Motoranschluss
wird regulär quittiert. Die zweite Sitzungsgruppe beginnt nach demselben
Erwerb in der entsprechenden Ansicht mit neuer Schrift und Farbe.
Diese Darstellung blieb vom Erwerb der jeweiligen Netze ausgeschlossen.

Jede der 64 folgenden Entscheidungen erhält ausschließlich die tonischen
Rezeptorsignale der erreichten Ansicht. Die aufgezeichnete Umgebung
bestätigt den gewählten Motoranschluss und die gemessenen signierten
Differenzimpulse. Die aktuell gewählte Taste bestimmt das Folgebild.
Eine wirkungslose Taste hat keinen sichtbaren Effekt, bleibt aber
quittiert. Warten liefert keine Motorkopie. Der Verlauf wird während
der 64 Gelegenheiten niemals zurückgesetzt. Alle Bildwechsel stammen
aus den beiden [physischen](../../affordance_lab/README.md)
[Aufnahmereihen](../../affordance_transfer/README.md). Dieser Versuch
verwendet deren Übergänge im Replay. Er enthält keine zusätzliche
Live-Sitzung im Debian-Gast.

## Ergebnisse

Jede Zeile fasst vier Verläufe mit je 64 Entscheidungen zusammen.
Ansichten und Dokumente sind Summen der je Verlauf verschiedenen
Ziele, einschließlich des Anfangsbilds bei den Ansichten.
Eine unmittelbare Rückkehr zählt als sichtbare Wirkung.
Ihr eigener Nenner enthält nur sichtbare Vorgängerschritte, auf
die eine Entscheidung mit physisch möglicher Rückkehr folgt.

| Ansicht | Arm | Ansichten | Dokumente | Sichtbare Wirkungen / 256 | Unmittelbare Rückkehr | Wirkungslos wiederholt |
|---|---|---:|---:|---:|---:|---:|
| Original | intakt | 15 | 4 | 137 | 24/128 | 74 |
| Original | Rückweghemmung unterbrochen | 10 | 2 | 138 | 132/136 | 110 |
| Original | eingefroren | 10 | 2 | 6 | 0/6 | 246 |
| Original | gleichverteilt | 42 | 10 | 160 | 37/146 | 16 |
| Neue Schrift und Farbe | intakt | 15 | 4 | 133 | 27/127 | 76 |
| Neue Schrift und Farbe | Rückweghemmung unterbrochen | 10 | 2 | 138 | 132/136 | 110 |
| Neue Schrift und Farbe | eingefroren | 10 | 2 | 6 | 0/6 | 246 |
| Neue Schrift und Farbe | gleichverteilt | 42 | 10 | 160 | 37/146 | 16 |

Kein Arm wartete. Die Zufallswahl mit identischen Tastenziehungen
erzeugte auf den beiden Darstellungen dieselben Wege. Für den intakten
Arm betrug der Median der gepaarten Differenzen in erreichten Ansichten
gegenüber dem unterbrochenen und dem eingefrorenen Arm jeweils +1 im
Original und 0 in der neuen Darstellung. Gegenüber Zufall waren es
−7 bzw. −7,5. Gefordert waren jeweils mindestens +2 und in jeder
Darstellung mindestens drei von vier Starts mit striktem Vorsprung
gegenüber allen Kontrollen. Erreicht wurden jeweils null.

Die Erfolgszahlen der [Einzelschritte](../forecast_vote/README.md)
übertragen sich hier auch deshalb nur begrenzt, weil die autonomen
Verläufe verschiedene Ansichten erreichen. Start 95513 etwa erreichte
im Original sowohl mit als auch ohne Rückweghemmung nur drei Ansichten.
Die unmittelbaren Rückkehren gingen von 57/58 auf 10/45 zurück. Zugleich
setzte der intakte Arm 22-mal dieselbe Taste über drei unterschiedliche
aufeinanderfolgende Bilder fort. Auch ein längerer Zyklus kann dieses
Kriterium erfüllen.

## Nachträgliche Prüfung der Vorhersagen

Für jede erreichte Ansicht vergleicht [forecast_audit.py](forecast_audit.py)
die vor dem ersten Motorquorum vorhergesagten Rezeptoradressen aller
vier Anschlüsse mit den aufgezeichneten Wirkungen. Der Vergleich
ignoriert Zeiten und Vielfachheiten nach der zeitlichen Eingrenzung.
Er bleibt vollständig außerhalb der Simulation.

Im intakten Arm blieben im Original 255 von 602 wirksamen Anschlüssen
ohne Vorhersage. Bei 168 stimmte die vorhergesagte Adressmenge genau.
54 von 422 wirkungslosen Anschlüssen erhielten eine Vorhersage.
Mit neuer Schrift und Farbe waren die entsprechenden Werte 317/597,
114/597 und 61/427. Selbst ohne Vorhersage des gewählten Anschlusses
blieben einzelne wirksame Entscheidungen möglich, 12 im Original und
14 nach Darstellungswechsel. Die Auswertung zählt die besuchten
Situationen mit allen Wiederholungen. Die Verläufe und ihre
Verteilungen unterscheiden sich zwischen den Armen.

Start 95512 blieb in beiden Darstellungen im Anfangsbild. In jeder
Folge fehlte die Vorhersage bei allen 128 tatsächlich wirksamen
Anschlüssen. Die fünf Vorhersagen entfielen jeweils auf
wirkungslose Anschlüsse. Die 64 ausgeführten Tasten lösten keinen
einzigen Bildwechsel aus. Das begrenzt die Aussagekraft einer
geringen Zahl von Rückwegen.

Als Nächstes wäre an denselben Bildern die Anzahl gemeinsam erlernter
Ansichten bei fester Wiederholungszahl pro Anschluss zu variieren.
Ein zweiter Vergleich mit gleicher Gesamtzahl an Erfahrungen könnte
Interferenz und zu seltene Wiederholung besser auseinanderhalten.
Die vier Starts hier teilen die Bildarchive. Sie liefern keine
unabhängigen Bildstichproben.

## Reproduktion

Die vier Archive `results/native-95511.json.gz` bis
`results/native-95514.json.gz` enthalten 24 native Verläufe und acht
gleichverteilte Kontrollfolgen. Insgesamt sind 4.032 bestätigte
Erwerbsschritte und 2.048 folgende Gelegenheiten erfasst. Die vollständige
Wiederholung mit vier parallelen Prozessen dauerte rund neun Minuten.
Alle nativen Antworten und die acht Zufallsfolgen stimmten exakt mit
den Archivdaten überein. Die
öffentliche Prüfung ab `NERVA_Modell/research` rekonstruiert den
Erwerbsplan und die gesamte Kette aus Eingang, Motorwahl, zugehöriger
Wirkung und neuem Bild. Die Prüfung umfasst auch die vier Tests
und die nachträgliche Auswertung der Vorhersagen.

```bash
exp=action_effect/affordance_opponent_probe/warm_choice
bash "$exp/verify.sh"
```

Der [Host mit früher Vorhersagewahl](https://github.com/SirGator/NERVA_Modell/tree/bf030fbbcb9d91f125b99e190829f0f50b05f0cc/research/action_effect/affordance_native_opponent)
wird im separaten Checkout `OPPONENT_REPO` mit der üblichen lokalen
NERVA-Abhängigkeit gebaut. Für die Wiederholung eines einzelnen
Startwerts diesen als zweites Argument nach dem Programmpfad ergänzen.

```bash
host="$OPPONENT_REPO/research"
cargo build --offline --locked --release --target-dir "$host/target" \
    --manifest-path "$host/action_effect/affordance_native_opponent/Cargo.toml"
binary="$host/target/release/nerva-affordance-opponent"
bash "$exp/verify.sh" "$binary"
```

Eine neue Messung verlangt die [gleiche Binärversion](../forecast_vote/PLAN.md)
und eine separate Arbeitskopie ohne den bisherigen Ergebnisordner
dieser Teilstudie. Die einzeln abgeschlossenen Verläufe bleiben in
einem Arbeitsbereich außerhalb des Modellrepositorys erhalten.

```bash
m=action_effect.affordance_opponent_probe.warm_choice
work="$(mktemp -d)"
python3 -B -m "$m.study" record --binary "$binary" --scratch "$work"
python3 -B -m "$m.analysis" write
python3 -B -m "$m.forecast_audit" write
bash "$exp/verify.sh"
```
