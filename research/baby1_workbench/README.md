# Baby-1 auf der Mehrfunktions-Arbeitsfläche

Der native Baby-1-Host steuert denselben Offline-Gast
durch die gesamte Sitzung. Die zwölf sichtbaren
GTK-Funktionen umfassen unter anderem Farben, Zählen,
Licht, Zeichnen und Notizfunktionen. Der Host sieht
RGB-Aufnahmen und verwendet seine bestehende lokale
Plastizität. Das Auswertungsjournal erhält zusätzlich
die physischen Aktorquittungen, um sichtbare
Funktionsaufrufe zu zählen.

Drei feste Zeigerpositionen werden in derselben
Reihenfolge zweimal besucht. Zeigerpositionierungen
durch die Versuchsleitung zählen nicht als Aktionen.
Gastzustand und neuronaler Zustand bleiben zwischen
den Blöcken erhalten. Eine Funktion zählt als in
der ersten Hälfte entdeckt, wenn eine eigene
Ausführung erfolgreich quittiert wird und das
Bild ändert. Wiederverwendung zählt dieselbe
Funktion, wenn sie in der zweiten Hälfte erneut
erfolgreich ausgeführt wird. Dieses Verhaltensmaß
allein belegt noch keinen Erwerb durch Lernen.

| Arm | Sichtbare Funktionsaufrufe | Verschiedene Funktionen je Seed | In der ersten Hälfte entdeckt je Seed | Wiederverwendet je Seed |
| --- | ---: | ---: | ---: | ---: |
| Plastisch | 14/144 | 3 / 1 | 0 / 0 | 0 / 0 |
| Eingefroren | 10/144 | 4 / 0 | 2 / 0 | 1 / 0 |
| Zufällige Aktionswahl | 21/144 | 3 / 4 | 2 / 2 | 2 / 2 |

Die Seeds stehen in der Reihenfolge 90601 und 90602.
Die eingefrorenen Läufe wurden als nachträgliche
Kontrolle ergänzt. Der plastische Host ruft
mehrere Funktionen auf, bleibt bei der Zahl
wirksamer Aufrufe in beiden Seeds aber hinter
der Zufallsreferenz. In der zweiten Hälfte
entfallen elf seiner 14 erfolgreichen Aufrufe
auf Löschen. In der ersten Hälfte führt er keinen
sichtbaren Funktionsaufruf aus. Insgesamt entscheidet
er sich in 58 von 144 Schritten fürs Warten, gegenüber
12 von 144 bei der Zufallsauswahl.

Alle 432 Entscheidungen wurden aus den privaten
RGB-Aufnahmen mit exakt übereinstimmenden nativen
Antworten erneut ausgeführt. Die Prüfsummen der
Modell-Checkpoints stimmten ebenfalls überein.
Netzstart 90601 im plastischen Arm wurde nach
36 Schritten aus dem gesicherten VM- und Modellpaar
in neuen Prozessen fortgesetzt. Der erste
Bildhash nach dem Wiedereinstieg stimmt mit dem
committeten Checkpoint überein.

Die Startprobe enthält 72 Schritte je Gast.
Ein nativer Schritt umfasst 24 Millisekunden
Modellzeit, also 1,728 Sekunden je Gast. Die
protokollierte Hostzeit liegt zwischen 11,34 und
13,57 Sekunden pro Gast und enthält die
Checkpoint-Arbeit innerhalb der Sitzung.
Exploration und Gedächtniserhalt über die
geplanten Zeiträume von 10 Minuten bis 24 Stunden
bleiben offen.

[Versuchsplan](PLAN.md) · [Einzelentscheidungen](results/observations.json.gz) ·
[Sitzungstabelle](results/sessions.csv)

## Reproduktion

Aus `research` ausführen. Die Messung verwendet den
nativen Host aus NERVA_Modell `9ce1288`, gebaut mit
NERVA `f5202db`. Private VM-Zustände und RGB-
Aufnahmen verbleiben im lokalen Arbeitsverzeichnis.

```sh
cargo build --release --offline --locked --example baby1_native
export BABY0_BINARY="$PWD/target/release/examples/baby1_native"
WORK=$(mktemp -d)
mkdir "$WORK/guests"
for seed in 90601 90602; do
  for arm in joint frozen random; do
    dest="$WORK/guests/$seed-$arm"
    if test "$seed-$arm" = 90601-joint; then
      python3 -B -m baby1_workbench.study "$dest" --seed "$seed" --arm "$arm" \
        --steps 36 --keep-frames
      python3 -B -m baby1_workbench.study "$dest" --seed "$seed" --arm "$arm" \
        --steps 72 --resume --keep-frames
    else
      python3 -B -m baby1_workbench.study "$dest" --seed "$seed" --arm "$arm" \
        --steps 72 --keep-frames
    fi
  done
done
python3 -B -m baby1_workbench.report "$WORK/guests" "$WORK/results" --replay-native
python3 -B -m unittest baby1_workbench.test_study baby0.test_lab
```

[Motorgleichstände und gepaarter Folgeversuch](TIE_BREAK.md)

[Protokoll für eine Stunde Modellzeit](LONG_RUN.md)

## Funktionsfelder an neuen Positionen

Mit `--relocated-layout` bleibt die erste Phase bei der bisherigen
Anordnung. Nach den ersten drei Positionsblöcken verschiebt der Gast
alle zwölf Funktionsfelder. Nach weiteren drei Blöcken verwendet er
eine zweite Anordnung. Farben, Zähler und gespeicherte Notizen bleiben
im selben Gast erhalten. Der Modellzustand läuft durch. Der Host
sendet dem Modell weiterhin nur Bilddaten und das für den gewählten
Motorarm konfigurierte Feedback. Der Journalprüfer validiert die
Anordnungswechsel, die quittierte Funktion am Zeiger und die
Wiederaufnahme aus einem gemeinsamen VM- und Modellcheckpoint.

Für eine kurze Funktionsprobe laufen drei Blöcke mit je zwölf
Schritten pro Phase. Die beiden späteren Anordnungen beginnen an
den Grenzen bei Schritt 36 und 72. Die Auswertung zählt wiederholte
Aufrufe vor und nach dem Wechsel. Eine Stunde Modellzeit erfordert
weiterhin 150.000 Schritte. Aussagen über die Wirkung des Lernens
erfordern einen Vergleich bei denselben Anordnungen und demselben
Interaktionsbudget.

Die Kurzprobe benutzte die Seeds 90601, 90602 und 90603. Jeder Lauf
enthielt 36 Erwerbs- und 72 Transfergelegenheiten. Die regulierten
Arme teilen lokale Plastizität und das Feedback am Bewegungsrand.
Der Arm mit Motorregulation berücksichtigt zusätzlich die lokale
zeitliche Strafe. Die Zufallsreferenz verwendet dieselbe Umgebung.

| Anordnung und Arm | Aufrufe im Erwerb / 108 | Aufrufe im Transfer / 216 | Wiederverwendete Funktionen über drei Seeds | Zykluswiedereintritte im Transfer / Positionswechsel |
| --- | ---: | ---: | ---: | ---: |
| Fest, Motorregulation | 14 | 36 | 7 | 14/125 |
| Verschoben, Motorregulation | 14 | 34 | 2 | 20/144 |
| Verschoben, Quorumfenster | 13 | 11 | 2 | 10/122 |
| Verschoben, Zufall | 12 | 30 | 1 | 8/103 |

Die Motorregulation rief bei verschobenen Feldern in allen drei
Seeds mehr Funktionen auf als das Quorumfenster. Gegenüber Zufall
lag sie in zwei Seeds vorn. Die Gesamtrate erfolgreicher Aufrufe
blieb nach der Verschiebung ähnlich wie im festen Layout. Bei der
Wiederverwendung zuvor beobachteter Funktionen sank die Summe von
sieben auf zwei. Das zeigt, warum reine Aufrufzahlen für den
Transfertest zu kurz greifen. Die Probe erfasst sichtbare Wirkungen
über 2,592 Sekunden Modellzeit je Lauf. Zielgerichtete Anwendung
einer früheren Erfahrung bleibt gesondert zu prüfen.

Die neun verschobenen Verläufe reproduzierten alle 972 nativen
Entscheidungen und ihre Checkpoints aus den aufgezeichneten Bildern.
Der Quorumfenster-Lauf mit Seed 90601 setzte nach Schritt 72
aus einem gemeinsamen VM- und Modellcheckpoint fort. Die drei
festen Kontrollläufe wurden anhand ihrer Journale geprüft.
Private Daten und Aufrufparameter liegen unter
`baby1-relocated-layout-y9oII4JC`. Die Kurzprobe verwendet
das native Modell aus NERVA_Modell `850f110`.
[Einzelmessungen und Journalfingerabdrücke](results/relocated-layout.csv)

```sh
python3 -B -m baby1_workbench.study "$WORK/relocated" --seed 90601 \
  --arm joint-motor-regulation --motor-feedback --relocated-layout \
  --painted-cursor-only --verify-rendered-cursor --keep-frames \
  --block-steps 12 --steps 108 --every 36
python3 -B -m baby1_workbench.study "$WORK/relocated" --replay-native
```

### Zehn Modellminuten und passende Gefrierkontrolle

Der längere Versuch mit Seed 90601 und lokaler Motorregulation
erreichte Schritt 25.000. Das entspricht zehn Minuten Modellzeit.
Es gab 4.137 sichtbare Aufrufe, acht erstmals aufgerufene
Funktionen und sechs blockierte Bewegungen. Die längste
Positionsalternation dauerte sieben Schritte. In Schritt
24.999 verschob der Gast die Felder zum ersten Mal.
Der Zwischenstand enthält daher fast ausschließlich Erfahrungen
vor diesem Wechsel. Eine bekannte Funktion wurde bis zum
Checkpoint im verschobenen Layout noch nicht erneut beobachtet.
Das native Modell und der Gast setzen denselben Lauf fort.

Die Kontrolle `frozen-motor-regulation` verwendet dieselben
Startgewichte, denselben Graphen, das gleiche Quorumfenster
und dieselbe lokale Motorregulation. Synaptisches Lernen
ist deaktiviert. Das Audit verlangt für die beiden Arme
denselben nativen Build, dieselbe Ausgangsansicht und
dasselbe Layoutprotokoll. Vergleichbare Lernzeit nach dem
Wechsel ist ein eigener Messabschnitt.

```bash
for arm in frozen regulation; do
  case "$arm" in
    frozen) mode=frozen-motor-regulation ;;
    regulation) mode=joint-motor-regulation ;;
  esac
  python3 -B -m baby1_workbench.study "$PAIR/$arm" --seed 90601 --arm "$mode" \
    --motor-feedback --relocated-layout --block-steps 8333 --every 2500 \
    --painted-cursor-only --verify-rendered-cursor --steps 30000
done
python3 -B -m baby1_workbench.checkpoint_report "$PAIR" --motor-plasticity \
  --seed 90601 --at-step 30000 --from-step 25000
```

Der erste Zehn-Minuten-Checkpoint stammt aus
`baby1-relocated-hour-40xfTsgD`. In der gepaarten Kurzprobe mit
108 Schritten und demselben Seed wurden nach dem ersten
Layoutwechsel 13 sichtbare Funktionsaufrufe mit Plastizität und
neun mit eingefrorenem Netz erfasst. Beide Arme riefen vier
neue Funktionen auf. Im plastischen Arm wurde auch die zuvor
verwendete Zählfunktion erneut ausgelöst. Die Kurzprobe umfasst
1,728 Sekunden Modellzeit nach dem Wechsel. Sie zeigt eine erste
Wiederholung unter veränderter Anordnung. Eine robuste gelernte
Wiederverwendung über mehrere Seeds und längere Zeit bleibt offen.
Der gepaarte 30.000-Schritte-Lauf prüft die längere Fortsetzung.
Messwerte und Befehle liegen unter
`nerva-action-timing-IBUNpeiY/baby1-matched-probe`.

### Erste Modellminute nach dem Layoutwechsel

Im weiterhin laufenden Seed 90601 verlor Baby-1 am ersten
Layoutwechsel die Vielfalt seiner Motorausgabe. Die letzte
Modellminute vor dem Wechsel enthielt 1.665 Ortsänderungen
und 417 sichtbare Funktionsaufrufe. In der ersten vollen
Modellminute danach gab das Netz in allen 2.500 Fenstern
`b` aus. Die vier Richtungen, der Klickkanal und `a`
erreichten in keinem Fenster ein Quorum. Es gab keine
Ortsänderung und keinen Funktionsaufruf. Der Gast hatte
an der Grenze sowohl das Layout als auch die Zeigerposition
geändert. Ihre einzelnen Beiträge bleiben offen.

Der Latenzregler verschiebt die Zeiten vorhandener Quoren.
Bei einem einzelnen Quorum bleibt derselbe Kanal bei jeder
Zeitstrafe im relativen Auswahlfenster.
Der Rust-Test prüft den beobachteten Einzelkanal einmal ohne
und einmal mit der maximalen Zeitstrafe für `b`.
[Lean-Beweis für das relative Quorumfenster](https://github.com/SirGator/NERVA_Math/commit/9892d15)

In einer getrennten Gastprobe wurde der Gast für jede
Anordnung und das Modell für jede Beobachtung aus dem
Checkpoint bei Schritt 25.000 geladen. Die Modellantwort
wurde protokolliert.
Die Versuchsleitung änderte nur die Anordnung der Felder oder
die Zeigerposition. Die ausgegebene Modelltaste wurde im
Prüfgast dabei nicht ausgeführt.

| Felder | Zeigerposition | Erreichte Motorquoren | Ausgabe |
| --- | --- | ---: | --- |
| Verschoben | (340, 194) | 1 | `b` |
| Verschoben | (1036, 554) | 1 | `b` |
| Ursprünglich | (340, 194) | 7 | `a` |
| Ursprünglich | (1036, 554) | 7 | `a` |

Der Zeigerwechsel allein brachte die fehlenden Quoren an
diesem Checkpoint nicht zurück. Die ursprüngliche Anordnung
stellte ihre Verfügbarkeit an beiden Positionen wieder her.
Die Probe betrifft einen Modellzustand und ein Fenster pro
Bedingung. Welche Eigenschaften der Ansicht den Effekt
verursachen und welche Anpassung ihn im laufenden Modell
beheben könnte, bleibt offen.

```bash
python3 -B -m baby1_workbench.quorum_context "$SAVED_PAIR" "$OUT/quorum-context" \
  --current-layout 1 --previous-layout 0 --previous-position 1036 554
```

Der private Prüfcheckpoint enthält `pair.json`, das
Laufmanifest und die drei darin gehashten Dateien.
Verwendet wird der ursprüngliche native Build über
`BABY0_BINARY`. Die beiden geprüften Intervalle liegen in
`baby1-last-minute-before-layout.json` und `baby1-27500.json`
unter `nerva-action-timing-IBUNpeiY`. Dort finden sich auch
die Gastproben und der gesicherte Checkpoint.

### Rezeptorspur nach dem Layoutwechsel

Ein Offline-Vergleich wiederholte das verschobene Bild an
jeder der beiden Zeigerpositionen für 128 Modellfenster.
Alle Arme begannen am selben Modellcheckpoint. Die vorhandene
Rezeptoradaption verwendet den räumlich zentrierten Unterschied
zur lokalen Rezeptorspur mit Verstärkung vier. Als Vorgeschichte
diente das Bild des ursprünglichen Layouts an derselben Position.
Die Initialisierung der Rezeptorspur schritt die neuronale Uhr
nicht voran. Die Kontrolle mit dem verschobenen Bild als
Rezeptorvorgeschichte war über alle 128 Fenster mit dem
unveränderten Kontrastencoder identisch.

| Zeigerposition | Encoder | Fenster mit mindestens zwei Quoren | Bewegungsbefehle | Klickbefehle |
| --- | --- | ---: | ---: | ---: |
| (340, 194) | Kontrast | 0/128 | 0 | 0 |
| (340, 194) | Rezeptorspur des ursprünglichen Layouts | 128/128 | 86 | 21 |
| (1036, 554) | Kontrast | 0/128 | 0 | 0 |
| (1036, 554) | Rezeptorspur des ursprünglichen Layouts | 126/128 | 103 | 0 |

Der Kontrastencoder wählte in jeder Probe ausschließlich `b`.
Mit der anderen Rezeptorvorgeschichte standen weitere
Motorkanäle zur Verfügung. Der unveränderte Stundenlauf
beendete inzwischen die zweite Minute nach dem Layoutwechsel.
Auch die 2.500 Fenster nach Wiederaufnahme am Checkpoint
enthielten ausschließlich `b` und keine Ortsänderung.

Die Rezeptorprobe umfasst einen Modellzustand und je ein
festes Bild pro Position. Die Befehle wurden im Offline-Versuch
protokolliert.

```bash
python3 -B -m baby1_workbench.receptor_context "$SAVED_PAIR/model.ndm" \
  "$OUT/quorum-context" "$OUT/receptor-context" \
  --binary "$PROBE_BUILD" --windows 128
```

Die sechs Replays und die geprüfte Fortsetzung bei Schritt
30.000 liegen unter `nerva-action-timing-IBUNpeiY`.

### Rezeptorspur im geschlossenen Gast

Zwei Gastpaare begannen jeweils mit pixelgleichen Aufnahmen
aus dem Checkpoint bei Schritt 25.000. Jedes Paar verwendete
dieselbe Gast- und Modellvorgeschichte und 128 Fenster mit
realer Rückwirkung der Aktionen auf das Folgebild. Der
Anpassungsarm übernahm eine Rezeptorspur aus der früheren
Anordnung an derselben Zeigerposition. Die native
Wiederaufnahme verwendet den vorhandenen Modus
`joint-sensory-adaptation`. Startgewichte, Graph, Modellzeit
und Motorregulation stammen aus dem gemeinsamen Checkpoint.

| Zeigerposition | Encoder | Ortsänderungen | Geänderte Folgeframes | Sichtbare Funktionsaufrufe |
| --- | --- | ---: | ---: | ---: |
| (340, 194) | Kontrast | 0 | 0 | 0 |
| (340, 194) | Rezeptorspur des ursprünglichen Layouts | 81 | 109 | 16 |
| (1036, 554) | Kontrast | 0 | 0 | 0 |
| (1036, 554) | Rezeptorspur des ursprünglichen Layouts | 103 | 103 | 0 |

Die 16 Aufrufe am ersten Zeigerort entfielen auf 15
Zeichenaktionen und einen Buchaufruf. Am zweiten Zeigerort
entstanden Bewegungen in alle vier Richtungen. Alle vier
nativen Replays reproduzierten 128 Entscheidungen und den
jeweiligen Endzustand bytegenau. Der Versuch zeigt eine
kurze Wiederaufnahme wirksamer Handlungen in einem
gespeicherten Modellzustand. Die gezielte Wiederverwendung
erworbener Wirkungen und der Nutzen über längere Zeiträume
bleiben offen.

```bash
BABY0_BINARY="$TRANSFER_BUILD" python3 -B -m baby1_workbench.receptor_transfer \
  "$SAVED_PAIR" "$OUT/quorum-context" "$OUT/receptor-transfer" --windows 128
```

Für den zweiten Zeigerort verwendet der Aufruf
`--cursor previous`. Mit `--include-same-frame` beginnt
ein weiterer Anpassungsarm mit dem bereits verschobenen
Bild als Rezeptorspur. In der 24-Fenster-Überprüfung
änderte nur die Variante mit Spur aus dem früheren
Layout die Zeigerposition, insgesamt 19-mal. Die zwei
anderen Varianten wählten je 24-mal `b`.
[Vergleich über eine Modellminute](#eine-modellminute-freie-handlungen-nach-der-wiederaufnahme)
Die Gastjournale der kurzen Vergleiche liegen unter
`nerva-action-timing-IBUNpeiY`.

### Wiederholung an einem späteren Modellzustand

Der reguläre Stundenlauf erreichte vier Modellminuten nach
dem ersten Layoutwechsel den Checkpoint bei Schritt 35.000.
In den 10.000 Fenstern seit Schritt 25.000 wurden 9.231-mal
`b`, 768-mal `a` und einmal Links ausgewählt. Die Bewegung
folgte unmittelbar auf die planmäßige Verschiebung des
Zeigers durch die Versuchsleitung bei Schritt 33.332.
Es gab keinen sichtbaren Funktionsaufruf.

Mit dem Modellzustand bei Schritt 35.000 löste die
ursprüngliche Anordnung an beiden geprüften Zeigerpositionen
wieder sieben Quoren aus. Bei verschobener Anordnung erfasste
der Kontrastencoder zunächst zwei Quoren, beide für
Tastaturkanäle. In der 128-Fenster-Offlineprobe erzeugte
die vorinitialisierte Rezeptorspur an beiden Positionen
Richtungsbefehle und bei (340, 194) zusätzlich 16 Klickbefehle.
Im letzten Fenster hatten Kontroll- und Anpassungsarm pro
Position dieselbe Impulsanzahl. Die Adaptionsarme erreichten
zu diesem Zeitpunkt sechs und sieben Quoren gegenüber je
zwei im Kontrollarm. Die Impulszeiten wurden dabei nicht
gleichgesetzt.

Im geschlossenen Gast an Position (308, 394)
erzeugte die Rezeptorspur 90 Ortsänderungen und
zwölf Klicks in 128 Fenstern. Im Kontrastarm
änderten Tastendrücke alle 128 Folgeframes bei
unveränderter Zeigerposition. Beide Arme hatten null
sichtbare Funktionsaufrufe. Beide nativen Replays
reproduzierten die Entscheidungen und den jeweiligen
Endzustand bytegenau. Die zwei Modellcheckpoints stammen
aus demselben Netzstart. Prüfzustand und Replays liegen unter
`nerva-action-timing-IBUNpeiY`.

### Zeitlich und mengenmäßig gleiche Impulse an anderen Rezeptororten

Für beide Checkpoints und je zwei Zeigerpositionen dauerte
die Stimulation 32 Fenster. Anschließend wurde in allen
Armen für 96 Fenster exakt die Eingabe des unveränderten
Kontrastencoders verwendet. In den beiden Kontrollvarianten
wechselten nur die durch die Rezeptorspur veränderten
Impulsfolgen den Ort. Alle Impulszeiten, Farbkanäle,
Polaritäten und die gesamte Impulszahl pro Fenster blieben
erhalten. Unveränderte Impulsfolgen blieben an ihren
Rezeptoradressen. Der Versuchsprüfer verglich die nativen
Eingaben für jedes Fenster.
[Formale Erhaltung des Impulsbudgets](https://github.com/SirGator/NERVA_Math/commit/baaa14c)

| Checkpoint | Zeigerposition | Richtungsbefehle mit früherer Ansicht | Richtungsbefehle mit Adressverschiebung 5 | Richtungsbefehle mit Adressverschiebung 17 |
| ---: | --- | ---: | ---: | ---: |
| 25.000 | (340, 194) | 64 | 63 | 77 |
| 25.000 | (1036, 554) | 72 | 59 | 60 |
| 35.000 | (308, 394) | 66 | 65 | 59 |
| 35.000 | (340, 194) | 55 | 67 | 68 |

Die Tabelle zählt nur die 96 Fenster mit identischer
Folgeeingabe und aktiver Plastizität. In den beiden
Kontrastkontrollen gab es in diesem Intervall keine
Richtungs- oder Klickbefehle. Bei eingefrorenen Gewichten
fehlten diese Befehle im selben Intervall in allen Armen.
Die getesteten Ortsmuster reichen damit sowohl als
korrekte als auch als umverteilte Stimulation aus, um bei
aktiver Plastizität die spätere Motorik zu verändern.
Unterschiede in der Wahl von Klicks und Richtungen blieben
sogar bei gleichem Impulsbudget sichtbar. Die Befehle
wurden auf festen Bildern ausgewertet. Das Ergebnis
betrifft zwei Zustände desselben Seeds. Eine erlernte
Handlung-Wirkungs-Zuordnung bleibt offen.

```bash
python3 -B -m baby1_workbench.receptor_context "$SAVED_PAIR/model.ndm" \
  "$OUT/quorum-context" "$OUT/pulse-budget" --binary "$PROBE_BUILD" \
  --windows 128 --transient-windows 32 --shifts 5 17
```

Mit `--freeze` wird die synaptische Plastizität nur für
den Offline-Vergleich deaktiviert. Die vier Auswertungen
liegen unter `nerva-action-timing-IBUNpeiY/receptor-budget-*`.

### Eine Modellminute freie Handlungen nach der Wiederaufnahme

Die drei Gastarme begannen bei Schritt 25.000 und
Position (340, 194) mit pixelgleichen Aufnahmen. Die
Zeigerpositionen wurden nach Beginn ausschließlich durch
Modellhandlungen geändert. Jeder Arm erhielt 2.500 Fenster
im selben verschobenen Layout.

| Arm | Ortsänderungen | Sichtbare Aufrufe | Verschiedene aufgerufene Funktionen |
| --- | ---: | ---: | ---: |
| Kontrast | 0 | 0 | 0 |
| Rezeptorspur des bereits verschobenen Bildes | 0 | 0 | 0 |
| Rezeptorspur der früheren Anordnung | 1.339 | 320 | 9 |

Der Arm mit der früheren Ansicht führte in allen fünf
Abschnitten zu je zwölf Modellsekunden Ortsänderungen aus.
Sechs der aufgerufenen Funktionen waren schon in der
Vorgeschichte vor der Feldverschiebung beobachtet worden.
In den letzten zwölf Modellsekunden führte das Modell
noch 246 Ortsänderungen aus. Alle 81 Funktionsaufrufe
dieses Abschnitts betrafen `light`. Der Versuch erfasst
also Wiederholungen und die spätere Konzentration auf
eine Funktion. Ob Baby-1 eine Wirkung gezielt wiederholt,
bleibt separat zu prüfen.

Alle drei Arme reproduzierten im nativen Replay je 2.500
Antworten und ihren jeweiligen Endzustand bytegenau.

Der Folgevergleich startet `joint-sensory-adaptation`
und `joint-motor-regulation` vom selben Netzstart
mit Seed 90601. Der Anpassungsarm erwirbt die Rezeptorspur
aus seinen eigenen Beobachtungen. Die Phase nach der
ersten Feldverschiebung wird bis Schritt 30.000 geprüft.
Die Versuchsunterlagen liegen in
`nerva-action-timing-IBUNpeiY/baby1-receptor-triplet-2500`
und `baby1-natural-receptor`.
