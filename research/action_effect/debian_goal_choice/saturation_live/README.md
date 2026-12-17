# LR-0090-I · Physische Wirkung bei selbst gewählter Taste

Diese Teilstudie verbindet das [native Motor-Modell](../adaptive_motor/PLAN.md)
mit dem [Debian-Versuch am Zeilenende](../saturation/README.md).
Der [vorab festgelegte Plan](PLAN.md) trennt fünf selbst entscheidende
Netze, eine Zufallspolitik und vier parallel beobachtende Kontrollen.

## Gemessene Wirkung

Das [gemeinsame Kriterium](results/gate.json) wurde erreicht. Drei
Gäste absolvierten insgesamt 864 physische Hauptentscheidungen, 60
physische Endproben und 42 Kontrollmessungen ohne technische Abweichung.
Die einzelnen Gelegenheiten sind wiederholte Beobachtungen an drei
Verläufen. Sie erlauben keine Aussage über 144 unabhängige Netzstarts.

| Arm | Sichtbar bei a×48 von 80 | Sichtbar bei b×48 von 64 | Sichtbar gesamt von 144 | Quittiert ohne Änderung | Warten |
| --- | ---: | ---: | ---: | ---: | ---: |
| Lokaler Mechanismus | 61 | 51 | 112 | 28 | 4 |
| Eingefroren | 35 | 25 | 60 | 75 | 9 |
| Kopie unterbrochen | 35 | 25 | 60 | 75 | 9 |
| Ursprünglicher Sensor | 32 | 38 | 70 | 73 | 1 |
| Zu späte Ankunft | 32 | 38 | 70 | 73 | 1 |
| Zufall | 35 | 29 | 64 | 36 | 44 |

Die [Wirkungsrate](results/total.csv) stieg gegenüber dem eingefrorenen
Arm um 52/144 oder 36,1 Prozentpunkte. Der Vorteil blieb in
[beiden Ausgangslagen](results/context.csv) bestehen. Die lokale
Regel bewirkte 47 weniger unsichtbare Tasten und fünf weniger
Warteentscheidungen. Die Zufallskontrolle wartete deutlich häufiger
und erreichte unter b×48 genau wie das lokale Modell 13 unsichtbare
Tasten. Diese Kontrolle ist im Aktivitätsniveau nur begrenzt
vergleichbar. Die lokale Kopie und das Zeitfenster sind hier relevant.
Eine isolierte Änderung der Spikezahl wurde nicht geprüft.

| Gast | Sichtbar in den drei Abschnitten, je 16 | Gesamt lokal | Eingefroren | Zufall |
| --- | --- | ---: | ---: | ---: |
| 94041 | 12 / 11 / 11 | 34 | 16 | 19 |
| 94042 | 12 / 11 / 16 | 39 | 23 | 23 |
| 94043 | 11 / 12 / 16 | 39 | 21 | 22 |

Alle drei Verläufe zeigten mindestens eine erneute Wirkung nach Rückkehr
zum ersten Text. Diese [Abschnittszählung](results/phase.csv) lässt
Wiedererwerb zu. Bei der explorativen Betrachtung der [ersten
Gelegenheit zur Rückkehr](results/entry.csv) wählten 94042 und 94043
sofort die jeweils wirksame Taste, 94041 wartete. Die vier
[Endproben](results/probes.csv) pro Gast ergaben für den lokalen
Mechanismus sechs von sechs wirksamen Tasten auf Muster und sechs von
sechs auf Licht. Jeder physische native Kontrollarm erreichte auf
beiden Hintergründen drei von sechs. Auf beiden Bildern wurde die
wirksame Taste in der lokalen Bedingung für beide Texte gewechselt.
Die sechs Proben pro Bild sind zwei gepaarte Entscheidungen je Gast.

## Grenzen der Zuordnung

Im [lokalen Verlauf](results/native.csv) führten 140 Kopien und
112 sichtbare Änderungen zu 336 weitergeleiteten Entladungen und 112
Beobachterentladungen. Die vier mitbeobachtenden Kontrollen erhielten
dieselben 144 Zustellungen mit Motorquittung oder Warten und demselben
sensorischen Impulsstrom. Ihre [hypothetisch wirksamen
Entscheidungen](results/yoked.csv) lagen wie bei eigenständiger
Ausführung bei 60/144 oder 70/144. Die ersten neuronalen Entscheidungen
und Spikefolgen stimmten innerhalb jedes Starts überein. Im gesamten
Verlauf stimmte die eingefrorene Motor-Spikefolge in lediglich 17 der
144 Gelegenheiten mit der lokalen überein. Die Hemmung verändert die
Dynamik und damit auch den weiteren Verlauf.

Der Nachweis gilt für die gekoppelte Vorbereitung, die verwendete
Verdrahtung mit 26 997 Zellen und 87 952 Kontakten und diese drei
Starts. Die Versuchsumgebung stellt den Text von außen wieder her.
Es gibt keinen Beleg für freie Erkundung, Textverständnis, langfristige
Retention oder die Zuordnung einer extern erzeugten Bildänderung zur
richtigen Ursache. Ein anschließender Gegenversuch sollte gleichartige
Bildänderungen unabhängig vom tatsächlichen Tastendruck auslösen und
die zeitliche Zuordnung von Wirkung und Fremdereignis prüfen.

## Was genau erlernt werden kann

Der Text des lokalen Fensters ist mit 48 gleichen Buchstaben gefüllt.
Nach einem weiteren Anschlag bleibt nur das letzte Fenster von 48 Zeichen
sichtbar. A nach einer Reihe A wird trotzdem als Taste quittiert. B ändert
in diesem Fall 374 Pixel. Bei der Reihe B ändert A genau 332 Pixel.
Die Wirkungsmessung steht und fällt mit diesem Versuchsaufbau. In
anderen Programmen können unsichtbare Aktionen nützlich sein und sichtbare
Änderungen unerwünscht.

Drei frisch gestartete Debian-Gäste ohne Netzwerkzugang verwenden eine
schreibgeschützte Live-ISO. Ein technischer Probelauf in einem weiteren
flüchtigen Gast bestätigte vorab alle 16 Kombinationen aus Szene,
Ausgangstext und Eingriff ohne Netz. Pro Gelegenheitsfenster lesen
neun getrennte Netzprozesse denselben vollständigen Bildschirm als
Rezeptorimpulse. Dieselbe Zuordnung der 16 motorischen Anschlüsse zu den
zwei Tasten gilt für alle Prozesse eines Starts. Aus den Motor-Spikes
werden sechs verschiedene Anschlüsse je Gruppe und mindestens 390 µs
Vorsprung verlangt. Ein knappes Rennen kann in Warten münden.

Die fünf unabhängigen Netze führen jeweils ihre eigene Entscheidung
aus. Die Kontrollpolitik zieht A, B oder Warten mit gleicher
Wahrscheinlichkeit. Für jede Ausführung prüft der Versuchsrahmen vorab
das gesamte Bild. Nach einer Taste werden die GTK-Quittung mit
Hardwarecode 38 oder 56 und das vollständige neue Bild erfasst. Nach
**jeder** Taste wird physisch einmal gelöscht und das Kontextzeichen
ergänzt. Diese Rückstellung gehört zur vorbereiteten Umgebung. Alle
Lern- und Probeaufrufe laufen ohne solche Hilfsaktionen als Eingabe.
Kontextwechsel werden durch 48 echte Tastendrücke erzeugt. Die Bilder
entsprechen den vorab bekannten Referenzen. Der Licht-Hintergrund
ist nur gegenüber dem Lernen im jeweiligen Gast zurückgehalten.

Die tonischen Eingänge verwenden 8×8 Felder, drei Farben und zwei
Polaritäten. Die zweite Transduktion verwendet den vorab
[kalibrierten Differenzkanal](../saturation_detail/README.md).
Die Modelle erhalten physische Motoranschlüsse und Impulslisten.
Der Host rechnet je Gelegenheit 94 ms neuronale Zeit. Die reale Dauer
eines Bildschirmwechsels bestimmt diese Zeit nicht. Es gibt keine
Bewertung durch Zielbuchstaben, Bildhashes oder Differenzklassen im
lernenden Modell. Die vier zusätzlichen Prozesse entscheiden jeweils
selbst, erhalten aber Rückmeldungen über die tatsächlich ausgeführte
Aktion des lokalen Modells. Ihre nachträglich als wirksam eingeordneten
Entscheidungen sind hypothetisch.

## Daten und Reproduktion

Die Dateien in `results/` verwenden folgende Einheiten.

| Datei | Inhalt |
| --- | --- |
| `observations.json.gz` | Native Antworten, Eingangsimpulse, Kontextquittungen, Gastmeldungen, Hashes von Bildern und Quellen |
| `physical.csv.gz` | Eine Zeile je eingeplanter physischer Gelegenheit der Hauptreihe |
| `context.csv`, `phase.csv`, `total.csv` | Rohzählungen je Kontext, Gast und Abschnitt oder insgesamt |
| `entry.csv` | Erste Gelegenheit eines Abschnitts vor erneuter physischer Rückmeldung. Explorative Diagnose zur Abgrenzung gegen Wiedererwerb |
| `native.csv` | Diagnose der Motor-Spikes, Hemmung und Rückmeldungen |
| `yoked.csv`, `yoked_decisions.csv.gz` | Hypothetische Einordnung der mitbeobachtenden Kontrollen |
| `probes.csv` | Vier Abfragen je Netz auf Kopien desselben Endzustands. Nur Arme ohne `yoked_` wurden physisch ausgeführt |
| `sessions.csv`, `gate.json` | Technische Vollständigkeit und vorab festgelegte Entscheidung |

Ein Spike ist in den Häufigkeitstabellen eine motorische Entladung
während des Auslesefensters. `changes` zählt registrierte synaptische
Änderungen während derselben Phase. Die Endproben laufen ab dem gleichen
Zustand weiter und können die letzte vorgemerkte Erfahrung auf ihrer
jeweils verworfenen Kopie einarbeiten.

Aus `NERVA_Modell/research` rekonstruiert der folgende Test alle
Tabellen und spielt die vollständigen nativen Verläufe aus den
veröffentlichten sensorischen Impulsen nach.

```bash
exp=action_effect/debian_goal_choice/saturation_live
bash "$exp/verify.sh"
```

Die lokalen RGB-Bilder verbleiben außerhalb des Repositorys. Mit dem
ursprünglichen privaten Laborverzeichnis werden zusätzlich die privaten
Journale und die Neuberechnung der Sensorimpulse geprüft.

```bash
bash "$exp/verify.sh" ../../Messungen/LR-0090-I-saturation-live
```

Ein neuer physischer Durchlauf erfordert einen vorbereiteten lokalen
Debian-Laborhost, ein frisches Zielverzeichnis und eine Arbeitskopie
ohne vorhandene Ergebnisse in diesem Studienordner. Die drei
isolierten Gäste laufen gleichzeitig. Auf die persönliche VM wird
nicht zugegriffen.

```bash
base=action_effect/debian_goal_choice
for host in adaptive_motor saturation_detail; do
    cargo build --offline --locked --release --manifest-path "$base/$host/Cargo.toml" --target-dir target -j 2
done
cargo build --offline --locked --release --example baby1_sensor -j 2
mod=action_effect.debian_goal_choice.saturation_live
python3 -B -m "$mod.capture" --private ../../Messungen/LR-0090-I-saturation-repeat
python3 -B -m "$mod.analysis" write
bash "$base/saturation_live/verify.sh" ../../Messungen/LR-0090-I-saturation-repeat
```

Eine Wiederholung der physischen Sitzung kann andere Messdauern
und Gastfehler aufweisen. Der exakte Replay prüft die gespeicherten
Entscheidungen und Quittungen bei identischen neuronalen Eingängen.
