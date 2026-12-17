# Die erste Reaktion am Kamerarand und die spätere Erkundung

**Die aktive Aktionsspur verhinderte in beiden Starts die sofortige Wiederholung eines wirkungslosen Tastendrucks.** Unter dem Eingriff gab es zusammen 16 solche Wiederholungen. Die aktive Schaltung bewegte die Kamera 44-mal in 64 Gelegenheiten, die unterbrochene Schaltung 36-mal. Trotzdem blieb das aktive Modell in beiden Szenen im selben kleinen Bewegungsmuster am linken Rand. Das [vorab festgelegte](PLAN.md) Kriterium für kurzfristige Anpassung wurde erreicht, das Explorationskriterium verfehlt.

[Alle Schritte](results/steps.csv) · [Sitzungen](results/sessions.csv) · [Erste und zweite Hälfte](results/halves.csv) · [Kriterien und erste Abweichung](results/summary.json) · [Native Antworten und Tastaturquittungen](results/observations.json.gz) · [Bildkontrolle](results/pixels.json.gz)

## Erfassung

Jede der acht Sitzungen erhielt einen eigenen netzlosen Debian-Live-Gast mit zwei schreibgeschützten Medien. Blender 4.5.3 zeichnete die aktuelle Kameraansicht mit der vollständigen Oberfläche. Der [bekannte modale Operator](../viewport.py) koppelte die beiden Pfeiltasten an laterale Kameraschritte von 0,25 Szeneneinheiten zwischen −2 und +2. Die dauerhafte VM blieb unberührt.

Die drei neuronalen Varianten begannen mit 16 Einübungen aus dem [physischen Rezeptorarchiv](../outcome_replay/results/pilot.json.gz). Jeweils dieselben zwei gerichteten Nachbarübergänge wurden achtmal vorgespielt. Das sind frühere Beobachtungen, keine weiteren Live-Tasten. Der Pilot startete mit Links und übte Mitte und die erste linke Position. Der zweite Start übte Mitte und die erste rechte Position derselben Ausgangsszene und wechselte dann zur [gespiegelten Anordnung](../transfer/README.md). Der erste freie Aufruf konnte auf die letzte Pilotkopie zugreifen. Die neue Szene wurde vor der ersten freien Handlung noch nicht eingeübt. Später konnte das Modell durch frische Erfahrungen weiterlernen.

Für 32 freie Gelegenheiten pro Gast erhielt der native Host das aktuelle, signierte tonische Vollbildsignal von 8×8 Feldern mit sechs Adressen pro Feld. Die erste motorische Entscheidung mit hinreichendem zeitlichem Vorsprung bestimmt die Taste. Bei fehlender eindeutiger Entscheidung wird gewartet. Erst nach geprüfter Tastatur- und Blender-Quittung wurde der neue Bildschirminhalt erfasst. Der Host erhielt nur den ausgeführten Anschluss und die frisch transduzierten Differenzimpulse. Die Blickposition und die Wirksamkeit blieben externe Messgrößen. Für die Gleichverteilung wurden die beiden Tasten mit identischer Wahrscheinlichkeit gezogen.

Der [native Host](https://github.com/SirGator/NERVA_Modell/tree/22ce66c8746cb76a096de151c49dd7a8e4949448/research/action_effect/affordance_native_opponent) verwendet in allen drei Armen 6.550 Zellen und 604.834 Kontakte. Je Gelegenheit entsprechen 64 ms simulierter Zeit einem Lesefenster bis 43 ms, einer bestätigten Aktionskopie bei 46 ms und sensorischen Antworten ab 49 ms zuzüglich Rezeptorlatenz. Die reale Dauer eines Schritts wird getrennt in Mikrosekunden erfasst. Die Schaltung verändert das lokale Gewicht am zuvor aktiven Motorweg, wenn während des Beobachtungsfensters eine sensorische Wirkung ausbleibt. Bei einer Wirkung fällt es auf den Ausgangswert zurück. Die Unterbrechung trennt die hemmenden Ausgänge zur Abstimmung. Das lokale Signal kann dort weiterhin auftreten. Die eingefrorene Kontrolle unterdrückt alle Gewichtsänderungen.

## Beobachtungen

Die direkt aufeinanderfolgende Wiederholung verlangt zwei aufeinanderfolgende wirkungslose Betätigungen derselben Taste. In der Spalte „Neue Wege“ zählt jede neue gerichtete Positionsänderung einmal gegenüber der gemeinsamen Einübungsreferenz. Die ursprüngliche Szene hat sechs mögliche neue Wege, die geänderte acht. Die Mitte zählt bei der Zahl der Ansichten mit.

| Szene | Arm | Bewegung / 32 | Anschlag | Direkt wiederholt | Ansichten / 5 | Neue Wege |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Pilot | Aktiv | 22 | 10 | 0 | 3 | 2/6 |
| Pilot | Unterbrochen | 18 | 14 | 10 | 3 | 2/6 |
| Pilot | Eingefroren | 2 | 30 | 29 | 3 | 1/6 |
| Pilot | Gleichverteilt | 28 | 4 | 2 | 5 | 6/6 |
| Gespiegelt | Aktiv | 22 | 10 | 0 | 3 | 3/8 |
| Gespiegelt | Unterbrochen | 18 | 14 | 6 | 3 | 3/8 |
| Gespiegelt | Eingefroren | 2 | 30 | 29 | 3 | 2/8 |
| Gespiegelt | Gleichverteilt | 28 | 4 | 2 | 5 | 8/8 |

**Der Bewegungsgewinn liegt in der ersten Hälfte.** In den ersten 16 Entscheidungen je Start gelangen mit intakter Spur zusammen 22 von 32 Bewegungen, mit unterbrochener Spur 13 von 32. In der zweiten Hälfte waren es 22 gegenüber 23. Keine der beiden aktiven Sitzungen erschloss in der zweiten Hälfte einen weiteren Weg. Der Vergleich über alle Schritte zeigt deshalb keinen dauerhaften Vorteil bei der Zahl der Bewegungen.

**Warum weicht die Wahl ab?** Bei beiden Starts endeten die ersten drei Aktionen von aktiver und unterbrochener Schaltung am linken Anschlag. Unmittelbar vor Wahl vier waren das komplette RGB-Bild, die tonischen Pulse und die Gewichte der Spur zwischen den gepaarten Varianten identisch. Bei 421 µs trat auf beiden Seiten derselbe hemmende Spike für Links auf. Bei durchgeschalteter Hemmung entfiel das linke Quorum. Rechts erreichte das Quorum bei 19.081 µs. Bei abgetrennten Ausgängen erreichte Links es bei 19.001 µs und gewann mit 80 µs Vorsprung. Die erste Abweichung ist in beiden Paarungen direkt nachvollziehbar. Die nachfolgenden Eingaben unterscheiden sich mit den ausgeführten Handlungen.

**Was geschieht danach?** Die beiden aktiven Sitzungen erzeugten trotz unterschiedlicher Einübung und Darstellung jeweils genau `L (LLR)×10 L`. Nach dem ersten Schritt bewegen sich die beiden Kameras ausschließlich zwischen −1 und −2. Ein erfolgreicher Schritt nach links setzt das lokale Gewicht auf etwa 0,69 zurück. Der nächste wirkungslose Versuch erhöht es auf etwa 1,03. Die Hemmung begünstigt dann einmalig die Gegenrichtung. Diese nachträgliche Beschreibung der Spur erklärt das wiederholte Ausweichen im getesteten Ablauf. Sie belegt keine allgemeine Ortsrepräsentation. Das strenge Kriterium für Exploration verlangt mehr neue Wege und mindestens genauso viele wirksame Bewegungen wie bei eingefrorener und gleichverteilter Kontrolle. Schon in der Ausgangsszene erreicht die Gleichverteilung alle möglichen Wege.

Alle acht Gäste beendeten ihre 32 Gelegenheiten ohne Ersatzlauf und mit identischem Anfangsbild innerhalb der jeweiligen Szene. Alle 256 freien Gelegenheiten führten zu bestätigten Tasten, darunter 192 native Entscheidungen. Es gab keine Wartefälle. Die externe Bildprüfung stimmte in allen Fällen mit der quittierten Kamerastufe überein. Alle 140 Bewegungen erzeugten Differenzimpulse. Alle 116 Randanschläge blieben phasisch stumm, obwohl sich bei vier davon das Raster minimal änderte. Gegenüber der ersten Aufnahme einer erneut besuchten Stellung wichen 112 von 236 Bildern um höchstens eine Kanalstufe ab. Alle sensorischen und neuronalen Antworten einschließlich der 96 archivbasierten Einübungen wurden exakt reproduziert.

Die freie Phase umfasst pro nativem Gast 2,048 Sekunden simulierte Zeit. Im Labor dauerten die 32 Schritte je nativem Gast zusammen 42,3 bis 48,8 Sekunden ohne Start und Einübung. In der Halbierung der Zeitreihe bezieht sich die Neuheit weiterhin auf den gesamten bisherigen Verlauf. Direkte Wiederholungen und Rückwege über die Grenze zwischen Schritt 16 und 17 zählen in der zweiten Hälfte.

Die beiden aktiven Starts koppeln Netzinitialisierung, eingeübte Seite und Szene. Die 32 Schritte eines Gasts hängen voneinander ab. Die Prüfung trennt weder einen isolierten Effekt der Darstellungsänderung noch einen Effekt der Startseite. Sie zeigt eine kurzfristig veränderte Handlungsauswahl in dieser begrenzten Kameraumgebung. Die Auswahl der Anwendung und die Kamerabelegung selbst waren vorgegeben.

## Prüfung und Wiederholung

Ab `NERVA_Modell/research` verifizieren die ersten Befehle die gespeicherten Motorquoren, Aktionskopien, sensorischen Bestätigungen, Hardwaremeldungen und alle Tabellen ohne laufenden Gast. Für die neuronale Wiederholung den oben verlinkten Host im separaten Checkout `OPPONENT_REPO` bauen. Es gilt die in der [Vorabfestlegung](PLAN.md) protokollierte Binärprüfsumme.

```bash
m=action_effect.active_blender.debian_viewport.outcome_live
python3 -B -m unittest "$m.test_live"
python3 -B -m "$m.verify" verify
host="$OPPONENT_REPO/research"
cargo build --offline --locked --release --target-dir "$host/target" \
    --manifest-path "$host/action_effect/affordance_native_opponent/Cargo.toml"
binary="$host/target/release/nerva-affordance-opponent"
python3 -B -m "$m.verify" verify --binary "$binary"
```

Die vollständige Laborprüfung verwendet zusätzlich die privaten unveränderten RGB-Abzüge und Anwendungsmedien. Der folgende Aufruf transduziert die Bilder erneut und prüft das physische Journal, alle Einübungen, Vorschläge und Rückmeldungen einschließlich der vollständigen Impulsfolgen und Gewichte.

```bash
root=../../Messungen/LR-0090-I-active-vision
pilot="$root/viewport-assets"
mirror="$root/viewport-transfer/scenes/mirror"
python3 -B -m "$m.verify" verify --binary "$binary" --private "$root/viewport-outcome-live" \
    --pilot "$pilot" --mirror "$mirror"
```

Für eine neue Serie eine separate Arbeitskopie ohne den bisherigen Ergebnisordner dieser Teilstudie und einen unbenutzten privaten Ablageort mit den gleichen überprüften Binärständen und Anwendungsmedien verwenden. Die Skripte ersetzen keine vorhandene Serie.

```bash
lab="$root/viewport-outcome-replica"
python3 -B -m "$m.capture" --private "$lab" --pilot "$pilot" --mirror "$mirror" --binary "$binary"
python3 -B -m "$m.verify" record --private "$lab" --pilot "$pilot" --mirror "$mirror" --binary "$binary"
```
