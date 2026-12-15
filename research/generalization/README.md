# Lernbare Generalisierung am Debian-Terminal

**Das wichtigste negative Ergebnis betrifft die Wahrnehmung.** Bei 18
ungesehenen Zeichen unter gemeinsamer Änderung von Schrift, Größe und
Position erreichten die zeitlich trainierten Zellen 15 eindeutige Treffer.
Die festen relativen Rezeptoren allein erreichten 17. Der neue Lernweg
hat damit keinen Vorteil gegenüber dieser einfachen Kontrolle gezeigt.

**Ein positiver Befund betrifft die Handlungskontrolle.** Der kleine
Beobachter lernte nach zwei Vorführungen eine zweite Tastenfolge und
behielt die erste in einer kurz darauf ausgeführten Prüfung. Bei
vergrößerter Schrift führte die Zuordnung zweier ähnlicher Wirkungen
zur selben Zelle zu einer Löschschleife. Eine frühere lokale Hemmung
trennte die Wirkungen. Ein bislang ungesehenes Ersatzzeichen konnte
weiterhin nicht entfernt werden.

[Versuchsplan](PLAN.md) · [Darbietung](debian.py) ·
[nativer Beobachter](../examples/generalization.rs) ·
[unabhängige Nachrechnung](audit.py) · [Einzelwerte](results/)

## Was das Modell erhält

Alle Darbietungen liefen im netzlosen Debian-13-Xfce-Gast auf einer
separaten Kopie des für die dauerhafte Entwicklungsumgebung verwendeten
H277-Zustands `terminalH120x8`. Der bestehende Gast, sein H275-Checkpoint
und die laufenden Versuche blieben unangetastet. Der neue Rust-Beobachter
beginnt mit leeren Kontakten. Er dient als kleiner Mechanismenversuch
neben dem bisherigen [H275-Vergleich](../intrinsic/DEBIAN-ENTWICKLUNG.md).
Ein Austausch im laufenden Hauptsystem steht aus.

* **Bild.** Zwei vollständige RGB-Bilder mit 1.280 × 800 Pixeln pro
  Änderung. Bei einem Hinweis zeigt der Versuch zuerst Leerzeichen
  gleicher Breite und dann den sichtbaren Reiz. Dadurch fällt der
  Blockcursor an dieselbe Stelle. Das ist eine starke experimentelle
  Hilfe. Der [Sensor](../examples/generalization/retina.rs) registriert
  Änderungen ab 48 Graustufen, getrennt nach Vorzeichen. Acht Nachbarn
  in vier Radien von 1 bis 4 Pixeln bilden überlappende Felder. Gleiche
  Nachbarschaften teilen sich unabhängig vom Ort einen Kanal.
  Vorzeichen, Radius und acht Bits ergeben 2.048 mögliche Kanäle.
  Es gibt keine Texterkennung, Fensterkoordinaten, Ausschnitte oder
  Zeichentabelle im Modell.
* **Lernen.** In einem lokalen Pool gewinnt die Zelle mit der stärksten
  eindeutigen normierten Übereinstimmung. Ohne hinreichende Antwort kann
  eine freie Zelle Kontakte bilden. Aktive Eingänge verstärken diese
  Kontakte um ihre Impulsanzahl. Eine Spur kann den Gewinner für die
  unmittelbar nächste Ansicht halten. Die Zellen haben keine vorab
  zugewiesene Bedeutung. Die Begrenzung auf 64 Zellen für die Hinweise
  und 128 Zellen für den optionalen Wirkungsversuch ist experimentell.
  Die Regel in `NERVA/src/development/coincidence_pool.rs` arbeitet mit
  Aktivitätszahlen in Zeitfenstern. Der separate Versuch mit 4.096
  spikenden Zellen ist in `NERVA/docs/competitive-recovery.md` beschrieben.
* **Motorik.** Bei Vorführungen stehen die physische Taste und das Bild
  davor und danach zur Verfügung. Derselbe Typ gerichteter Kontakte
  verknüpft Hinweisaktivität und Motorimpulse sowie aufeinanderfolgende
  Motorimpulse. Zwei Koinzidenzen bestätigen einen Kontakt. Der Abruf
  erfordert eine eindeutige bestätigte Fortsetzung. Beim eigenen Handeln
  sieht das Modell nur die Bilder und behält seine Absicht. Welches
  Zeichen tatsächlich ausgeliefert wurde, bleibt ihm verborgen.
* **Konstruiert bleiben** die zeitlichen Fenster, der feste räumliche
  Vergleich, die Konkurrenz, das Ende einer Folge bei fehlendem
  eindeutigen Nachfolger, die Warteschlange und die Entscheidung über
  Wiederholung oder Gegenwirkung. Die vorliegende Wirkungsvorhersage
  vergleicht eine gespeicherte Verteilung mit der Bildänderung. Die
  Übereinstimmung der letzten Aktion wird protokolliert, aber nicht
  als Voraussetzung der nächsten Folge verwendet. Ein erwarteter
  Verzeichnisinhalt wird damit nicht semantisch vorhergesagt.
  In das Lernen fließen weder Erfolg, Fehlerwertung, Zieltext noch
  eine globale Zielfunktion ein.

## 1. Ansichten und Trennbarkeit

[324 Aufnahmen](debian.py) umfassen jeweils a–z und 0–9 in neun
Terminaldarstellungen. Jede Ansicht hatte ein stabiles Leerbild und
36 unterschiedliche Darstellungen. Die Zuordnung zu den Zeichen liegt
beim Versuchsprogramm. Es spielt die Messungen offline in kontrollierter
Folge vor. Jeder Arm erhält dieselben Bilder. 18 ursprüngliche Bilder
(a–r) rekrutieren Zellen ab 0,99. Im Anschluss folgen je zwei Bildpaare
pro Zeichen mit erster Zoomstufe und Liberation Mono Regular. Die
Wiedererkennungsschwelle der ersten Darbietung eines Paars beträgt 0,75.
Nur die Prüfsoftware kennt die 36 Ausgangsbilder als Vergleichsmenge.
Sie zählt den richtigen alleinigen ersten Rang nach Kosinusähnlichkeit
mit Mindestabstand 10⁻¹⁰. Auch Stille und Gleichstand gehen als Fehler ein.

Jede Zelle der Tabelle zeigt **bekannte / ungesehene Zeichen**, mit
je 18 Möglichkeiten. Die reine Verschiebung und die versetzten
Wiederholungen von Zoom und Schrift sind technische Kontrollen.
Sie zählen nicht als unabhängige Bestätigung.

| Darstellung | Feste Rezeptoren | Nach Erstkontakt eingefroren | Zeitlich gepaart | Paarung um eins rotiert | Beide Bilder einzeln gelernt |
|---|---:|---:|---:|---:|---:|
| Fenster verschoben | 18 / 18 | 18 / 18 | 18 / 18 | 18 / 18 | 18 / 18 |
| Zoom +1 | 17 / 17 | 11 / 12 | 17 / 14 | 11 / 11 | 14 / 13 |
| Liberation Mono | 18 / 17 | 14 / 14 | 15 / 14 | 15 / 12 | 15 / 14 |
| Versetzt und Zoom +1 | 17 / 17 | 11 / 12 | 17 / 14 | 11 / 11 | 14 / 13 |
| Versetzt und Liberation Mono | 18 / 17 | 14 / 14 | 15 / 14 | 15 / 12 | 15 / 14 |
| Versetzt, Liberation Mono und Zoom +1 | 15 / 17 | 9 / 13 | 11 / 15 | 7 / 10 | 9 / 14 |
| Versetzt und Liberation Mono Bold | 11 / 14 | 9 / 6 | 11 / 7 | 7 / 5 | 11 / 7 |
| Versetzt und Zoom +2 | 9 / 11 | 6 / 6 | 6 / 7 | 5 / 5 | 4 / 8 |

Auf den drei letzten Ansichten gelangen bei ungesehenen Zeichen 29/54
mit der Spur, 25/54 eingefroren, 20/54 rotiert, 29/54 mit zwei
getrennten Darbietungen und 42/54 direkt am Sensor. Im nachträglichen
[Vergleich mit 199 zufälligen Paarungen](results/permutations.csv)
erzielten 29 zufällige Zuordnungen ebenfalls mindestens 29 Treffer.
Jede Permutation galt für beide Trainingsansichten. Bei der kombinierten
Ansicht erreichten 10 von 199 mindestens 15. Diese Zahlen sind explorativ.
Die 54 Proben enthalten nur 18 verschiedene Zeichen.

Der [H275-Nachlauf](legacy.py) verwendet dieselben 333 verschiedenen
Einzelbilder einschließlich der neun Leerbilder, die historische
Dämpfung und je einen frischen Start aus `course.nvm`. Die Differenz
der motorischen Ankunftszahlen zwischen Zeichen und Leerbild hatte
bei der Ausgangsansicht nur drei verschiedene Werte. In fünf weiteren
Darstellungen waren sämtliche Differenzen null. In dieser Projektion
gab es in keiner Ansicht einen eindeutig richtigen ersten Rang. Daran
lässt sich keine generelle Aussage über die gesamte H275-Aktivität
ablesen. Die Rezeptor- und Zellmessungen nehmen frühere Signale ab.

[Einzelränge und Abstände](results/retrieval.csv) · [Auswertung](optics.py)

## 2. Fortgesetzte Vorführungen und Prüfung

A verbindet den willkürlichen sichtbaren Hinweis `q` mit `ls` und Enter,
B verbindet `m` mit `pwd` und Enter. Vor A erscheint zweimal `v` und
Rücktaste. Jede Fähigkeit wird zweimal vorgeführt, A im Home-Verzeichnis
und B auf dem Desktop. Der Beobachter sieht jeden Übergang vor der
nächsten Umgebungshandlung. Die drei Zustände laufen durch beide
Lernblöcke weiter. Der vollständig eingefrorene Arm beobachtet von
Anfang an ohne Aktualisierungen. Ein dritter Arm lernt nur A.
Die beiden Checkpoints liegen nach 14 und 24 Eingabefenstern vor.
Prüfungen benutzen jeweils unabhängige Kopien ohne weitere Plastizität.
Das Experiment misst kurzen Erhalt während zusätzlicher Demonstrationen.
Eigene Entscheidungen in der Prüfung ändern die Gewichte nicht.

Die erste [Serie mit 50 Durchgängen](results/course.csv) hatte einen
Messfehler. Beim späteren Referenzlauf stand die Scrollleiste durch den
fortgeschriebenen Verlauf häufig an einer anderen Stelle. Nur acht
Startbilder stimmten exakt überein. Nach strengem Maßstab bestanden
zwei Durchgänge einschließlich der Kontrollen. Die Rohwerte bleiben
erhalten. Eine [gesonderte Wiederholung](results/replication.csv)
setzt nun vor Modell und Referenz jeweils den vollständigen
Desktopzustand zurück. Alle 36 Starts stimmten exakt überein.
Diese Wiederholung benutzt denselben Lernstand. Sie ist keine zweite
unabhängige Lernstichprobe. Die streng kontrollierte Vorprüfung von A
umfasst deshalb nur einen Ordner. Für den Nachweis in zwei Ordnern
folgte deshalb eine weitere, getrennte Prüfung.

| Prüfung im zurückgesetzten Gast | Sichtbarer Erfolg |
|---|---|
| Vor B in Music | A gelingt. Auf den B-Hinweis folgt fälschlich A. |
| Nach B in Downloads mit Lernen | A und B gelingen. |
| Gleiche Bilder ohne Lernen ab B | A gelingt, auf B folgt A. |
| Beide Blöcke eingefroren | Beide Hinweise bleiben ohne Aktion. |
| Ausgang der ersten rekrutierten Hinweiszelle getrennt | Nur B gelingt. |
| Ausgang der zweiten Hinweiszelle getrennt | Nur A gelingt. |
| Erstmals beide Hinweise in Documents | Beide Reihenfolgen gelingen, 2/2. |
| Umgekehrte räumliche Auslese | Beide Reihenfolgen sind vertauscht, 0/2. |

Die [zusätzliche Prüfung](results/holdout.csv) hält vier weitere
Verzeichnisse zurück. Vor B gelang A in `/usr` und `/home` in 2/2 Fällen,
B in 0/2. Nach B gelangen in `/usr/local` und `/var` beide jeweils in
2/2 Fällen. Ohne Lernen in B blieb es bei 2/2 und 0/2. Bei der zweiten
Paarung war das Fenster verschoben. Alle zwölf Startbilder stimmten
mit ihrer Referenz überein. Das ist eine neue Verhaltensprüfung mit
demselben Lernverlauf. Die Vor- und Nachprüfung verwendet archivierte
Zustände und fand zeitlich nach der ersten Serie statt.

Ein Durchgang verlangt die korrekte ausgeführte Folge, Ruhe und das
exakte Vollbild der physischen Referenz. Die Sicherung verhindert
Enter nach jeder anderen Eingabe als `ls` und `pwd`. Sie beendet in
diesem Fall die Probe als Fehler. Sie liefert keine Alternativtaste.
Die Kombination enthält beide Hinweise gleichzeitig mit drei Leerstellen.
Ein horizontaler Abstand von mehr als zwölf Pixeln trennt die Aktivität
in aufeinanderfolgende Impulsgruppen. Links nach rechts ist vorgegeben.
Das belegt die Verkettung zweier gelernter Folgen bei kompatiblem
Endzustand. Es belegt weder freie Planung noch Sprachverständnis oder
allgemeines Wissen über Linux. Auch die beiden isolierten Zellwirkungen
belegen keine frei entstandene räumliche Arbeitsteilung.

## 3. Erwartungen und Korrektur

Für jeden Motorimpuls lernt zunächst eine Zelle die voraussichtliche
sensorische Änderung. Eine Übereinstimmung ab 0,995 lässt den nächsten
Impuls zu. Bei einem vollständig fehlenden Effekt bleibt die Absicht
offen. Bei einem anderen Effekt wird seine zeitliche Richtung umgekehrt
und gegen die gelernten Wirkungen gehalten. Hat genau eine stärkste
Zelle ausreichende doppelte Stütze, kann deren Taste die Gegenwirkung
auslösen. Die Absicht bleibt bis nach der Gegenhandlung gespeichert.
Auch die Rücktaste wurde über Beobachtung zugeordnet. Reversibilität
ist eine Hypothese des Reglers. Gleiche lokale Kontraste garantieren
keine Wiederherstellung der gesamten Umgebung.

In [Templates und Pictures](results/replication.csv) wurde jeweils die
zweite beabsichtigte Taste beider Folgen gestört. Die Rückmeldung der
wirklichen Taste wurde dem Netz vorenthalten.

| Bedingung | Mit Wirkungsvergleich | Ohne Hemmung durch den Vergleich |
|---|---:|---:|
| Unverändert | 2/2 | 2/2 |
| Auslassung | 2/2 | 0/2 |
| Durch das demonstrierte v ersetzt | 2/2 | 0/2 |
| Durch nicht demonstriertes j ersetzt | 0/2 | 0/2 |
| Zoom +1, ungestört | 0/2 | 2/2 |

Das vergrößerte, korrekte `s` erhielt 0,986731 im ungehinderten Durchlauf.
Ein falsches `v` an derselben Stelle erhielt bei normaler Schrift 0,994147.
Zur Annahme der ersten Wirkung müsste die Schwelle höchstens 0,986731
sein, zur Ablehnung der zweiten größer als 0,994147. Diese Bedingungen
widersprechen einander. Das formale Intervallargument steht in
`NERVA_Math/research/validation/CheckGeneralization.lean`. Es gilt für
diese Messwerte und diese skalare Regel. Spätere Korrekturen bei einem
geänderten Verlauf folgen daraus nicht.

## 4. Folgeexperimente aus dem Zoomfehler

Der [Versuch mit mehreren Wirkungen](effects.py) baut die zusätzliche
Zellpopulation aus den archivierten Vorführungen auf. Ohne diese
Zusatzkontakte muss der rekonstruierte Zustand dem bisherigen Zustand
nach B vollständig gleichen. Anschließend erscheinen bei Zoom +1
zweimal die einzelnen Tasten v, l, w, p, s, d, nach v jeweils auch die
Rücktaste. Jede Probe beginnt bei leerer Eingabe. In dieser Phase
wird kein vollständiger Befehl ausgeführt. Die bisherigen motorischen
Übergänge und Hinweisgewichte bleiben identisch. Der Lernzustand läuft
von Fenster 24 bis 50. Ein anderer Prozess beobachtet dies mit
eingefrorenen Kontakten. Proben mit verschobenem Fenster verwenden
die neu erworbene Größe an einem anderen Ort.

| [Erster Vergleich](results/effects.csv) in Videos | Ursprüngliche Größe | Zoom +1 |
|---|---:|---:|
| Eingefroren vor der zusätzlichen Exposition | 2/2 | 0/2 |
| Eine gemeinsame Antwort pro Taste | 0/2 | 2/2 |
| Mehrere konkurrierende Wirkungszellen | 2/2 | 1/2 |

Der dritte Arm ordnete vergrößertes `v` und `s` derselben Zelle 9 zu.
Beide Verbindungen erreichten zwei Bestätigungen. Diese Zelle war
damit für die eindeutige Vorhersage unbrauchbar. Beim richtigen `s`
erreichte die bisherige Antwort nur 0,986731. Die gelernte Gegenwirkung
erreichte 0,997083. Das Modell löschte das richtige Zeichen und
wiederholte denselben Fehler bis zur vorgegebenen Grenze von zwölf
Aktionen. Die Begrenzung ist eine Sicherung des Versuchs. Eine
spontane Beendigung dieser Schleife ist nicht belegt.

**Zwei weitere Reihen** behalten dieselbe 0,995-Grenze und dieselbe
Exposition bei. Während der Aufnahme kann ein konkurrierender
Motorimpuls eine Zelle hemmen. Beim späteren Abruf muss zusätzlich
der stärkste sensorische Kandidat zur offenen Absicht passen. Im
Kontrollarm `divided` entfällt allein diese letzte Konkurrenz beim
Abruf. Der gespeicherte Zustand bleibt derselbe.

| Prüfung | [Hemmung nach Bestätigung](results/competition.csv) | [Hemmung ab erster Spur](results/early.csv) |
|---|---:|---:|
| Normalgröße, ungestört | 2/2 | 2/2 |
| Zoom +1 und versetzt, ungestört | 1/2 | 2/2 |
| Zoom +1 und versetzt, ausgelassen | 1/2 | 2/2 |
| Zoom +1 und versetzt, v eingesetzt | 1/2 | 2/2 |
| Derselbe Eingriff ohne Konkurrenz beim Abruf | 1/2 | 1/2 |
| Zoom +1 und versetzt, j eingesetzt | 0/2 | 0/2 |
| Zoom +2, ungestört | 0/2 | 0/2 |

Späte Hemmung verteilte die beiden `s`-Beobachtungen auf zwei Zellen
mit je nur einer Bestätigung. Durch frühe Hemmung blieben beide bei
derselben neuen Zelle. Für die spätere Verwendung waren weiterhin zwei
Beobachtungen nötig. Ohne Konkurrenz beim Abruf wurde das falsche `v`
bei `ls` mit 0,997083 akzeptiert. Die externe Sicherung blockierte
Enter. Bei `pwd` lag die falsche Übereinstimmung schon bei 0,994837.
Dort gelang die Korrektur auch ohne diesen Eingriff. Der unterschiedliche
Abstand zur Schwelle begrenzt die Verallgemeinerung.

## 5. Reichweite und nächste Gegenproben

* **Evidenz für lokale Zuordnung.** Die zeitliche Paarung verändert die
  Repräsentationen. Unbekannte Glyphen, die Merkmalskonkurrenz am
  Eingang und das Vermeiden einer übermäßig groben Abstraktion bleiben
  die erste Priorität. Ein nächster Test sollte neben neuen Schriftarten
  gleichzeitig veränderte Hintergründe und Leerbilder ohne abgestimmte
  Cursorposition enthalten. Er sollte bei unbekannten Zeichen die
  festen relativen Rezeptoren übertreffen und die Trennbarkeit erhalten.
* **Erhalt.** Frühe Hemmung könnte eine falsche erste Korrelation gegen
  spätere Evidenz abschirmen. Die überprüfbare Gegenprobe vertauscht
  nur die erste Kopie. Weitere Blöcke sollten bei festem Kontaktbudget
  neue Wirkungen hinzufügen und die alten nach jedem Block ohne
  Nachtraining prüfen. Zwei kompatible Folgen mit unterschiedlichen
  Anfangstasten bilden dafür eine schwache Ausgangsbedingung.
* **Ursachen und Planung.** Die gezielten Unterbrechungen belegen für
  diese Zustände einen Einfluss auf die Ausgabe. Ein eigenes kausales
  Modell der Umgebung ist offen. Eine stärkere Prüfung verlangt
  identische Anfangstasten, verzögerte Effekte und eine Aufgabe,
  deren benötigte Reihenfolge nicht schon in der räumlichen Anordnung
  der Hinweise steht.
* **Gewebe.** Im gesonderten homogenen Versuch bestanden 10/16 Netze
  die vollständige Altprüfung vor B. Davon bestanden nach aktivem B
  0/10 dieselbe Prüfung. Bei eingefrorenem B gelang es 1/10. Die
  vollständig synaptisch und strukturell eingefrorene Vergleichsgruppe
  bestand bereits vor B in 13/16 Fällen. Das kleine Netz mit
  Hinweiszellen und das homogene spikende Gewebe sind verschiedene
  Modelle. Die Übertragung des Mechanismus zwischen ihnen steht aus.

Alle Messungen sind eine explorative Folge von Pilotversuchen.
Die Wiederholungen verwenden gemeinsame Checkpoints und teils identische
Pixelmuster. Neue Eingriffe wurden aus den beobachteten Fehlern
abgeleitet. Unabhängige Lernläufe, robuste Langzeitwirkung und eine
generelle Lösung der ursprünglichen H277-Fensteraufgaben sind offen.

## Wiederholung

Im Ordner `NERVA_Modell/research` mit Rust, Python 3, NumPy, Pillow,
igraph, FFmpeg, lokalem QEMU/KVM und dem privaten H275/H277-Archiv
ausführen. `PY` kann auf die vorhandene Python-Umgebung zeigen.
Das Archiv dieser Messung liegt unter
`Messungen/Beobachtung/20261212/DebianEntwicklung/Generalisierung-01`.
Es enthält die verlustfreien Vollbilder, Videos, Tastenprotokolle,
Zustände und Prüfsummen. Das Repository enthält die kompakten
Einzelergebnisse. Die Rohdaten bleiben lokal.
Die [Prüfsummen](results/provenance.json) verknüpfen die sechs
Verhaltensreihen mit den Beobachtern und Lernzuständen. Alle 146
Durchgänge einschließlich Kontrollbedingungen und der ersten Serie
mit der abweichenden Scrollleiste ließen sich nachrechnen.

Für eine neue Aufnahme eine freie, kurze Pfadbezeichnung wählen.
Das folgende Beispiel setzt eine ruhende H277-Vorlage auf einem
Dateisystem mit Reflinks voraus. Das Skript benutzt ausschließlich
eine isolierte Kopie und lädt darin mehrfach den Desktop zurück.
Es lehnt den dauerhaften Gast mit `nerva-state.json` ab.

```bash
set -e
umask 077
V="$(realpath ../../VM/debian13)"
INTR="$(realpath ../../Messungen/Beobachtung/20261212/Intrinsic)"
G="$V/generalisation-neu"
OUT="$(dirname "$INTR")/DebianEntwicklung/Generalisierung-neu"
PY="${PY:-python3}"
mkdir "$G" "$OUT"
cp --reflink=always "$V/beobachtung-h277-ready"/{machine.qcow2,vmlinuz,initrd,iso.sha256} "$G/"
cargo build --offline --locked --release --example generalization
bash observatory/guest.sh "$V"/debian-live-*.iso "$G" &
```

Sobald beide QMP-Sockets verfügbar sind, die Versuche nacheinander
ausführen. Für die optischen Vergleiche wird auf den archivierten
Bildern gelernt. Die Befehlsstudien senden während der Aufnahme jedes
Bild an die nativen Prozesse, bevor die nächste Aktion erfolgt.

```bash
"$PY" -B -m generalization.debian "$G" "$OUT/optics"
"$PY" -B -m generalization.legacy "$INTR" "$OUT/optics" "$OUT/legacy"
"$PY" -B -m generalization.optics "$OUT/optics" "$OUT/legacy" "$OUT/retrieval"
"$PY" -B -m generalization.permutations "$OUT/optics" "$OUT/permutations.csv"
"$PY" -B -m generalization.course "$G" "$OUT/course"
"$PY" -B -m generalization.replicate "$G" "$OUT/course" "$OUT/replication"
"$PY" -B -m generalization.effects "$G" "$OUT/course" "$OUT/effects"
"$PY" -B -m generalization.effects "$G" "$OUT/course" "$OUT/competition" --competition
"$PY" -B -m generalization.effects "$G" "$OUT/course" "$OUT/early" --early
"$PY" -B -m generalization.replicate "$G" "$OUT/course" "$OUT/holdout" --holdout
```

Für die reine Nachrechnung genügt ein vorhandenes Aufnahmeverzeichnis
als `OUT`. Es wird kein Gast angesteuert. Die Auswertung vergleicht
die neu gebaute Binärdatei auf jedem Sensorverlauf mit den damals
protokollierten Entscheidungen. Bei den Lernblöcken prüft sie zusätzlich
die gespeicherten Zustände bytegenau. Die externe Bildschirmreferenz
gelangt in keine Modellanfrage.

```bash
cargo test --locked --offline --example generalization
"$PY" -B -m unittest generalization.test_generalization
CHECK="$(mktemp -d)"
for stage in course replication effects competition early holdout
do
  "$PY" -B -m generalization.audit "$stage" "$OUT/$stage" "$CHECK/$stage.csv"
  cmp "$CHECK/$stage.csv" "generalization/results/$stage.csv"
done
"$PY" -B -m generalization.optics "$OUT/optics" "$OUT/legacy" "$CHECK/retrieval"
cmp "$CHECK/retrieval/retrieval.csv" generalization/results/retrieval.csv
"$PY" -B -m generalization.provenance "$OUT" generalization/results "$CHECK/provenance.json"
cmp "$CHECK/provenance.json" generalization/results/provenance.json
```

Eine neue physische Aufnahme kann durch Fensterbewegungen und
Zeitabläufe abweichen. Nur der identische archivierte Verlauf dient
dem bytegenauen Test. Als fortsetzbarer Versuchszustand mit früher
Hemmung liegt `early/active.json` bei. Er lässt sich mit
`target/release/examples/generalization --load "$OUT/early/active.json" --early`
laden. Das Format ist vom historischen H275-Checkpoint getrennt.
