# LR-0090-H · Motorische Anregung nahe der Ausgangsstärke

Die [erste Afferenzstudie](../afferent/README.md) zeigte häufiges
Warten bei einer Viertelung der positiven Projektion. In diesem
Pilot prüften wir zwei mildere Eingriffe auf getrennten Aufnahmen.
**Für den vorab ausgewählten Faktor 0,875 ließ sich kein ausreichender
zusätzlicher Nutzen gegenüber der reinen Zeitstreuung zeigen.**

[Vorabplan](PLAN.md) · [Rust-Host](../../examples/baby1_dose.rs) ·
[Forks](native.rs) · [Auswertung](study.py) · [Messdaten](results/observations.json.gz)

## Aufbau

Vier frische Netzstarts trafen auf die sechs RGB-Folgen der
[Debian-Basisvariante](../../baby1_action_copy/README.md) mit
drei ursprünglichen Netzstarts in zwei Kontexten. Das ergibt 24
Lernverläufe mit je 48 Schritten. Der laufende Graph verwendet
die Kombination aus kurzer und früh ausgelöster Hemmung der
[Motorstudie](../competition/README.md). Wie im Afferenzversuch
gelangen ausschließlich die Bilder zum Modell. Das Modell
verändert weder die Aufnahmen noch die nächsten Eingaben.

Vor dem ersten Bild und den Bildern 12, 24, 36 und 48 erhält
jeweils eine Kopie pro Arm denselben Zustand. Alle sechs Kopien
sehen dasselbe Bild und lernen während der Messung nicht weiter.
Erregende Synapsen vom Assoziationsgewebe zum Motor behalten ihren
erlernten Betrag oder werden mit 0,875 bzw. 0,75 multipliziert.
Bei jedem Faktor bleibt die Laufzeit entweder 440 µs oder verteilt
sich je Ziel von 80 bis 800 µs bei gleichem anatomischem Mittel.
Die 1.539 Zellen, 26.852 Kontakte und alle übrigen Parameter der
gemeinsamen Ausgangslage bleiben erhalten.

Ein Gruppenquorum entsteht beim zweiten verschiedenen aktiven Neuron
derselben Motorgruppe. Ein erstes Quorum ist isoliert, wenn in den
folgenden einschließlich 390 µs kein zweites auftritt. Gleichstände
und ausbleibende Quoren zählen als Warten und verfehlen die
Isolation. Diese Einteilung misst zeitliche Konkurrenz. Eine
isolierte, aber wirkungslose oder repetitive Ausgabe zählt ebenfalls.

## Ergebnisse auf den vier späteren Zeitpunkten

Alle Angaben zur Häufigkeit beziehen sich auf je 96
[gepaarte Proben](results/probes.csv).

| Laufzeiten | Faktor | Isoliert | Zweites Quorum ≤390 µs | Kein Quorum | Gleichstand | Warten |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Einheitlich | 1 | 2 | 92 | 2 | 11 | 13 |
| Einheitlich | 0,875 | 6 | 88 | 2 | 10 | 12 |
| Einheitlich | 0,75 | 11 | 82 | 3 | 10 | 13 |
| Gestreut | 1 | 17 | 75 | 4 | 1 | 5 |
| Gestreut | 0,875 | 21 | 68 | 7 | 0 | 7 |
| Gestreut | 0,75 | 30 | 60 | 6 | 1 | 7 |

Der [Primärvergleich](results/effects.csv) bei gestreuten
Laufzeiten ergab 21 statt 17 isolierte Quoren. Die gepaarte
Differenz beträgt +4,17 Prozentpunkte, das 95-%-Intervall reicht
von −6,25 bis +14,58. Gefordert waren mindestens +10 Punkte und
eine positive Intervalluntergrenze. Gegenüber voller Stärke und
einheitlicher Laufzeit blieb der Zuwachs mit +19,79 Punkten
ebenfalls unter den geforderten 20 Punkten. Warten nahm gegenüber
der reinen Streuung um 2,08 Punkte zu und gegenüber der einheitlichen
Referenz um 6,25 Punkte ab. Nur die Wartegrenze wurde bei beiden
Vergleichen eingehalten. Das [Gesamtkriterium](results/gate.csv)
ist verfehlt.

Wie im ersten Versuch bewirkte die reine Streuung bei voller Stärke
einen Zuwachs um 15,63 Prozentpunkte [+4,17 bis +28,13]. In allen
vier neuen Netzstarts gab es zusätzliche isolierte Quoren. Der
deskriptive Effekt ist hier gleich groß wie im ersten Pilot.
Beide Reihen verwenden dasselbe Modell, ähnliche Startbilder und
dieselbe Gastumgebung.

Die diagnostische Variante mit 0,75 und Streuung erreichte 30/96,
davon 17 mit nur einem Quorum im gesamten Schritt. Gegenüber der
reinen Streuung sind das +13,54 Punkte [−4,17 bis +34,38]. Dieser
Vergleich ersetzt den vorab festgelegten Primärarm nicht. Im ersten
Netzstart sank die Zahl isolierter Quoren von neun auf sieben, in
den übrigen drei stieg sie von zwei, vier und zwei auf acht, elf
und vier. Für einen Folgeversuch bietet sich an, das Ausbleiben
der zweiten Gruppe und das spätere Eintreffen einer zweiten Gruppe
getrennt zu prüfen.

Für die Intervalle wurden je Kombination aus neuem Netzstart
und Aufnahmeseed beide Kontexte und die vier späteren Zeitpunkte
gemittelt. Die 4.000 Bootstrapziehungen resampeln die vier
Netzstarts und drei Aufnahmeseeds getrennt. Die geringe Anzahl
unabhängiger Faktoren begrenzt die Aussagekraft. Die 24 Proben
des ersten Zeitpunkts sind in der [Übersicht](results/groups.csv)
separat ausgewiesen. Sie umfassen lediglich zwei verschiedene
anfängliche Bilder und sind keine unabhängigen Bildstichproben.

## Physische Eingangskontrolle

Je Arm erreichten 45.510 positive Assoziationsimpulse in den
96 späteren Proben die Motorzellen. Der Prüfer gleicht jedes Paket
nach Quelle, Ziel, Synapse, rekonstruierter Emissionszeit und
Amplitude ab. Weder die Paketmenge noch die gedämpften Beträge
veränderten sich durch die Laufzeitstreuung am selben Faktor.
Die Spikehashes bis einschließlich der Assoziationszellen waren
zwischen den sechs Kopien identisch.

Bei voller Stärke stieg unter Streuung die Zahl positiver Impulse
außerhalb der Refraktärzeit von 22.137 auf 31.400, ihre
Amplitudensumme fiel leicht von 3.847,98 auf 3.836,73. Die
Gesamtsumme lag jeweils bei 5.223,18 Modelleinheiten. Daran wird
sichtbar, wie sich die reine Ereigniszahl und die wirksame
Eingangsstärke unterscheiden können. Die Verfügbarkeit vor einer
zeitgleichen Akkumulation belegt allein keinen kausalen Anteil am
Spike. Die Interventionsfolgen für freie Handlungen und Lernen in
der VM bleiben offen.

## Prüfung und Reproduktion

Aus `NERVA_Modell/research` verifiziert folgender Aufruf die
öffentlichen Daten und prüft die Entscheidung sowie die Erkennung
einer absichtlich verschobenen Paketzeit im Arbeitsspeicher.

```bash
bash baby1_native/dose/verify.sh
```

Der vollständige Vergleich benötigt das private H-Gastverzeichnis
mit den sechs Basissitzungen. Der Aufruf baut nur das neue Beispiel
und wiederholt ausschließlich aufgezeichnete Bildfolgen.

```bash
bash baby1_native/dose/verify.sh "$H_GUEST_RUNS"
```

Bei der vollständigen Wiederholung stimmten alle 1.152 Aktions-
und Quorumbeobachtungen der Hauptlinie, 120 Zustandsprüfsummen,
720 Messkopien und 472.524 zugestellten Motorpakete überein.
Die Paketfelder folgen dem [ersten Versuch](../afferent/README.md).
Die Archive enthalten Messwerte und Prüfsummen. Die RGB-Aufnahmen
und die ausführbaren Simulationszustände bleiben außerhalb des
Repositorys.
