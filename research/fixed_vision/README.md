# LR-0079 · Feste Anatomie, visuelle Konkurrenz und Rückwege

**Mehr Anregung erreichte die tiefe Population C. Die Übertragung
der Selektivität auf veränderte Ansichten blieb unsicher.** Im
Hauptversuch blieben beim Rückwegmodell alle 72 Basisantworten in C
stumm. Unter zwei zusätzlichen Zeichen unterschieden sich zwar alle
36 Antwortpaare. Ohne selektive Basiscodes erfüllt keines die
Transferbedingung. Bei dreifacher Eingangsdosis und neuen Netzstarts
erfüllen 25/36 Basispaarungen das Trennkriterium. Unter zwei
Nachbarzeichen bestehen davon 2/36. Weder der zusätzliche Relay-Weg
noch die Rückkopplung oder ein Lerngewinn bestehen die Kriterien.

[Vorabplan](PLAN.md) · [Getrennte Belastungsdiagnose](LOAD.md) ·
[Hauptdaten](results/main/summary.csv) · [Zusatzdaten](results/load/summary.csv) ·
[Wiederholungsnachweis](results/replay.json)

## Versuchsaufbau und Reichweite

Der Rust-Versuch verwendet einen einzigen räumlichen Graphen mit 256
Zellen und 2048 gerichteten Kontakten. Vier Querschnitte mit jeweils
64 Orten liegen bei x = 0, 0,5, 1 und 1,5. S erhält die sensorische
Anregung. I, T und C sind Orte für bevorzugte Anfangsverbindungen und
externe Messungen. Zwei der acht Eingänge je Zelle werden in allen
Varianten ohne räumliche Vorzugsgruppe gewählt. Alle Zellen führen
dieselbe Dynamik aus. Direkte Umgehungswege bleiben möglich. Der
[Generator](../examples/fixed_vision/layout.rs) verwendet einen
zufälligen flachen Vergleich, eine gestufte Kette, eine parallele
Relay-Verschaltung und eine weitere Variante mit zusätzlichen
C→T-Verbindungen. Die Reservegruppe T bleibt in der Kette diffus
verbunden. „Ohne Relay“ bezeichnet den Verzicht auf die
Vorzugsverschaltung bei konstanter Masse. Anatomische Präferenzen sind
hier experimentell gesetzt. Die Rolle eines biologischen Thalamus oder
spontane Spezialisierung sind damit nicht belegt.

Der [native Lauf](../examples/fixed_vision.rs) erhält RGB-Differenzen,
Zeitfolge und Versuchsparameter. Die Messsoftware liefert weder
Zielbilder noch Bewertungen zurück. Nur die synaptischen Gewichte
können sich durch lokales Pair-STDP ändern. Keine Zusatzanregung,
Positionsänderung, Umverdrahtung oder Lenkung durch eine Bildkennung.
Die Geometrie bleibt während einer Sitzung erhalten. Achtmal die
erste und achtmal die zweite Glyphe, danach zwei leere Fenster.
`repeat` wiederholt im zweiten Block die erste Glyphe. `frozen`
zeigt beide bei deaktivierter Plastizität. Vorher, nach den ersten
acht Bildern und am Ende werden identische Zustandskopien geprüft.
Die Zeit inklusive zweier Leerfenster beträgt 576 ms pro Sitzung.
Die Auswertung vergleicht direkt identische Zellen und Zeitbins.
Ein Merkmal ist eine Zelle mit mindestens einem Spike in einem der
acht 4-ms-Intervalle. Für jedes Basispaar werden die nur bei X bzw.
nur bei Y vorhandenen Merkmale gezählt. In der Probe müssen für
**beide Richtungen** mehr davon ihre Selektivität behalten als sie
umkehren. Gemeinsame Aktivität, Stille und Gleichstände liefern keine
Punkte. Bei der Basis gegen sich selbst misst dies lediglich
beidseitig exklusive Merkmale. Es gibt keine Klassenentscheidung
im Organismus. Die Auswertung erfasst keine semantische Benennung.

## Physische Debian-Reize

Je sechs Zeichenpaare stammen aus der [ersten LR-0078-Bank](../selective_vm/README.md).
Die neuen Bilder entstanden auf einer temporären, netzlosen Reflink-Kopie
der ruhenden H277-Vorlage mit übereinstimmendem optischem Leerzustand.
Alle Änderungen blieben auf den eigenen Laborgast beschränkt. Keine
Befehle wurden im Terminal ausgeführt. Grundlage sind 60 frisch
erfasste Paare aus Leer- und Zeichenbild mit identischer Cursorposition.
Jede native RGB-Differenz wurde durch eine zweite Ganzbildrechnung
bestätigt. Nur Differenzen, technische Aufnahmebelege und Prüfsummen
liegen im Repository. Die Bedingungen sind gepaarte Varianten
derselben zwölf Motive und keine weiteren unabhängigen Testidentitäten.

| Bild | Geänderte Pixel über 12 Bilder | Exakte ΔRGB-Treffer in LR-0071/73/74/78 |
|---|---:|---:|
| Verschiebung um −13, +7 Pixel | 704 | 0/12 |
| Zusätzlich Leerzeichen und q | 1556 | 0/12 |
| Zusätzlich Leerzeichen und qs | 2168 | 0/12 |
| Vier Zoomaktionen nach Verschiebung | 2340 | 0/12 |
| Schriftwahl Liberation Mono am ursprünglichen Ort | 680 | 12/12 |

Die Verschiebung entspricht für alle zwölf Zeichen einer exakten
Translation. Unter beiden Konkurrenzstufen bleiben alle Pixel des
verschobenen Zielzeichens erhalten. Die Zusatzpixel sind für alle
Zielzeichen identisch und bilden aufeinander aufbauende Mengen.
Die Schriftbilder sind frisch aufgenommen, ihre Differenzen aber
bereits in LR-0071 enthalten. Der Zoom verändert Größe, Position
und Eingangsladung zugleich. Bei `stripe` fehlt jede vierte absolute
Bildspalte der verschobenen Anzeige, bei `omit` jeder vierte elektrische
Anschluss der Basis. Beides sind definierte synthetische Eingriffe.
Die Halbierung beider Bildachsen mittelt gerundet je 2 × 2
vorzeichenbehaftete Differenzen vor der Projektion.

Die feste Projektion `TiledBranches` verwendet Zielzellen je 16 × 16
Rasterorte. Damit besteht weiterhin eine eingebaute lokale
Ortspriorität. Unter Verschiebung änderten sich in beiden Auflösungen
je 72/72 Stromvektoren. In der ersten Serie änderten sich bei voller
Auflösung im Rückwegarm auch 72/72 S-Codes. Damit erreicht die
Ortsänderung nachweisbar die Zellen. In C änderten sich 0/72 Codes,
weil beide Bedingungen dort stumm blieben.

## Ergebnisse des geplanten Vergleichs

Alle Zahlen hier verwenden die reguläre plastische Erfahrung und die
abschließende Zustandskopie. Je 36 Kombinationen aus sechs
Netzinitialisierungen und sechs Paaren erzeugen 72 Einzelreaktionen.
Die Zahl der unterscheidbaren Paare zählt ungleiche C-Zeitcodes
einschließlich einseitiger Stille. Der strengere Transfer verlangt
einen Bezug zur Basis.

| Raster | Anordnung | Stille Basis /72 | Stille mit qs /72 | Ungleiche Codes mit qs /36 | Transfer /36 |
|---|---|---:|---:|---:|---:|
| 1280 × 800 | flach | 71 | 56 | 3 | 0 |
| | Kette | 70 | 0 | 36 | 0 |
| | Relay | 72 | 0 | 36 | 0 |
| | Rückweg | 72 | 0 | 36 | 0 |
| 640 × 400 | flach | 72 | 60 | 5 | 0 |
| | Kette | 59 | 0 | 35 | 0 |
| | Relay | 67 | 0 | 31 | 0 |
| | Rückweg | 67 | 0 | 28 | 0 |

Im Rückwegarm stieg die Zahl nichtstummer C-Antworten bei voller
Auflösung von 0/72 nach der Verschiebung über 49/72 mit q bis 72/72
mit qs. Bei den S-Zellen erreichten mit qs bereits 26/72 Bilder die
Sättigungsschwelle von mindestens 58 aus 64 Zellen. Das Gewebe
zeigt lokal gleichzeitig unterschiedliche Belastungszustände.
Bei voller Auflösung wurden im Rückwegarm 8113 Gewichtsänderungen in
den 36 Sitzungen registriert. Die Aktivität für die Basis reichte
in C für keine Übertragungsprobe. Alle primären Kontraste betragen
0 Prozentpunkte. Ein degeneriertes Bootstrap-Intervall [0, 0] bei
ausschließlich beobachteten Nullen erlaubt keine Extrapolation auf
die Gleichwertigkeit der Modelle. [Gates](results/main/gates.json)
und [gepaarte Effekte](results/main/effects.csv) blieben negativ.

## Belastungsdiagnose mit sechs anderen Netzstarts

Nach dem negativen Hauptversuch wurden feste Multiplikatoren auf
sämtliche Reize einer Sitzung angewendet. Gleiches Design, 1280 × 800,
dieselben sechs Bildpaare. Die Dosierungswerte wurden vor den 1296
Zusatzsitzungen festgelegt. Die Intervalle verwenden 4000 gepaarte
Bootstrap-Ziehungen gekreuzt über Netzstarts und Zeichenpaare. Sie
beschreiben die Unsicherheit in diesem kleinen Versuchsraum.

| Rückwegarm | Aktive C-Basis /72 | Beidseitige Basis /36 | Transfer Verschiebung /36 | Transfer qs /36 | S-Sättigung mit qs /72 |
|---|---:|---:|---:|---:|---:|
| 1× | 0 | 0 | 0 | 0 | 4 |
| 2× | 42 | 10 | 0 | 0 | 69 |
| 3× | 62 | 25 | 2 | 2 | 72 |

Die beiden Dosissteigerungen heben die C-Basisaktivität um 58,3
[29,2 bis 84,7] und 86,1 [66,6 bis 100] Prozentpunkte. Keine dieser
C-Basisproben erreicht die Sättigungsgrenze. Beide erfüllen das
[reine Aktivitätskriterium](results/load/gates.json). Beim Transfer
mit qs beträgt die Veränderung 0 [0 bis 0] bzw. +5,6 [0 bis 19,4]
Punkte. Beide verfehlen das Transferkriterium.

| 3× Dosis, C | Basis | Versatz | q | qs | Zoom | Schrift | Streifen | Ausfall |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Flach | 1 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| Kette | 32 | 1 | 2 | 0 | 4 | 20 | 1 | 7 |
| Relay | 27 | 1 | 1 | 1 | 2 | 18 | 1 | 2 |
| Rückweg | 25 | 2 | 0 | 2 | 4 | 17 | 1 | 1 |
| Rückweg eingefroren | 21 | 0 | 1 | 1 | 1 | 15 | 0 | 1 |
| Rückweg Wiederholung | 21 | 0 | 1 | 0 | 3 | 17 | 0 | 1 |

Jeweils Erfolge aus 36 Paarungen. Die Kette zeigt bei der Basis
explorativ +86,1 [66,7 bis 100] Punkte gegenüber flach. Dies belegt
unter den getesteten Bedingungen eine Wirkung der Vorstruktur auf
die Trennung. Bei der Schriftvariante werden im Rückwegarm dieselben
17/36 Erfolge auch in der Wiederholung erreicht, eingefroren 15/36.
Für qs liegen die Unterschiede gegenüber eingefroren bei +2,8
[−11,1 bis 16,7] Punkten und gegenüber Wiederholung bei +5,6
[0 bis 19,4] Punkten. Ein spezifischer Erfahrungsgewinn ist offen.

### Akute Unterbrechung und Neuheitsprobe

Bei 3× und qs ändert die Sperre der vorgesehenen C→T-Verbindungen
in 70/72 Fällen den T-Zeitcode und in 31/72 den C-Zeitcode.
Die entsprechende I→T-Sperre verändert beide in jeweils 72/72
Fällen. Der Transfer beträgt 2/36 ohne Sperre, 2/36 bei C-Sperre
und 0/36 bei I-Sperre. Für jede Sperre wurden 128 Kontakte pro
Graph mit gleichen Zielen, Laufzeiten, Vorzeichen und anfänglichen
Stärken ausgewählt. Die Quellaktivität unterscheidet sich deutlich.
Aus der intakten Antwort ergeben sich 3039 mögliche Sendungen über
die C-Gruppe und 7794 über die I-Gruppe. Die Beträge der mit Gewicht
und Dämpfung bewerteten Impulse summieren sich auf 1157,45 bzw.
3030,39. Diese Größen sind Schätzungen auf intakten Pfaden. Die
Sperre verändert auch spätere Rekurrenz. Die Daten stützen einen
Einfluss der Wege, keine spezifische Aufmerksamkeitsfunktion.

Nach acht Wiederholungen aktivierte das andere Zeichen bei 3×
insgesamt 260 C-Zellen über 36 Proben, das wiederholte Zeichen 240.
Schon vor der Erfahrung waren es 227 bzw. 220. Die Differenz nach
Abzug des Ausgangsunterschieds beträgt +0,36 [−0,53 bis 1,31]
rekrutierte Zellen pro Paar. Diese [Probe](results/load/novelty.csv)
zeigt keinen belastbaren Neuheitseffekt. Das „neue“ Motiv war nur im
jeweiligen fortgesetzten Lernzustand bisher ungesehen.

## Nachvollziehbarkeit

Alle 2160 Sitzungen umfassten zusammen 129600 Fenster einschließlich
Kopien. Kein Abbruch, keine Ausschlüsse. Die nativen Erstläufe
benötigten summiert 43,80 und 101,88 CPU-Sekunden. Höchster RSS
eines Einzelprozesses 42320 bzw. 44300 KiB. Der CPU-Backendlauf
verwendet 2048 MiB Adressraumgrenze und 90 Sekunden je Prozess.
Roharchive des Labors bleiben unter
`Messungen/Beobachtung/20261212/DebianEntwicklung/FixedVision-01`
außerhalb des Repositorys.

Die [Hauptreihe](results/main/) und [Zusatzreihe](results/load/)
enthalten jeweils Konfiguration, Commit-IDs des Ausgangsstands,
Quell- und Binärhashes in den Manifesten. Die ursprüngliche Fassung
des Rust-Harness unterstützte nur die einfache Dosis. Für die
Ergänzung kam ein optionaler fester Faktor hinzu. Sein Standard
reproduziert alle ursprünglichen Ausgaben. Bei der Auswertung der
Zusatzreihe wurde der Name für die gemessene Ladung von `dose` zu
`charge` geändert, um ihn vom eingestellten Faktor zu unterscheiden.
Die Aktivitätsprüfung verwendet ausschließlich die Basiszeile,
die Transferprüfung die qs-Zeile. Die korrigierte Zuordnung wurde
an den separat berechneten Raten geprüft. Die Festlegungen und
nativen Daten blieben unverändert.

- `sessions.csv.gz` enthält je Lauf Hashes der vollständigen nativen
  Anfrage, der Ausgabe, der Graphen und der projizierten Ströme.
  `costs.csv.gz` führt CPU, Wandzeit und Spitzen-RSS.
- `windows.csv.gz` enthält pro Fenster in Mikrosekunden den Start,
  Erstspike je Schicht, Zähler und hexadezimale Aktivitätsmasken.
  Bit 64·b + i kodiert die lokale Zelle i im Bin b. Der gemeinsame
  Pulsbeginn liegt bei 1000 µs. Vorher traten keine Spikes auf.
- `trials.csv.gz` enthält paarweise Zähler pro Ansicht und Schicht.
  `x_keep` und `x_flip` zählen erhaltene und umgekehrte X-Merkmale,
  analog für Y. `cuts.csv.gz` dokumentiert die unterbrochenen Wege.
  Die Basis einer gesperrten Probe wird mit derselben Sperre gebildet.
- `summary.csv` summiert über 36 Paare pro Zeile. `active` zählt
  rekrutierte Zellen unter 72 × 64 Möglichkeiten. `silent`,
  `saturated` und `changed_inputs` haben 72 als Nenner, `passed`
  und `collision` jeweils 36. Ladungs- und Eingangskennzahlen sind
  je Schicht wiederholt. `effects.csv` enthält Differenzen von
  Anteilen, `novelty.csv` Differenzen der rekrutierten Zellzahl.

Ab `NERVA_Modell/research` mit der Python-Umgebung aus LR-0074.
Die Kurzprüfung berechnet die Auswertung aus den publizierten
Einzelmessungen erneut. Der zweite Befehl erzeugt beide Reihen
vollständig neu, ohne eine VM zu starten. Die Option `--raw`
ergänzt die erneute Ganzbildprüfung bei vorhandenem Roharchiv.

```bash
PYTHON=python3 bash fixed_vision/verify.sh --quick
PYTHON=python3 WORKERS=6 bash fixed_vision/verify.sh
D="$(realpath ../../Messungen/Beobachtung/20261212/DebianEntwicklung/FixedVision-01)"
PYTHON=python3 bash fixed_vision/verify.sh --raw "$D/debian"
```

Frische Aufnahmen benötigen die lokale H277-Vorlage, KVM, QEMU,
Reflinks und FFmpeg wie [LR-0078](../selective_vm/README.md).
`python3 -m fixed_vision.capture NEUER_ORDNER` legt eine eigene
Wegwerfkopie an. Bei einer erneuten Aufnahme ändern sich die
Zeit- und Videoprüfsummen. Eine neue Aufnahme ist daher von einem
deterministischen Netzreplay auf gleicher Eingabe zu unterscheiden.

## Nächster Versuch

Prüfbare Hypothese ist ein Engpass zwischen schwacher Übertragung
der Einzelzeichen und übermäßiger Rekrutierung bei Zusatzzeichen.
Die Zahl der Sensorzellen und die lokale Hemmung sollten getrennt
variiert werden, mit konstantem Gesamtbudget und Kontrollarmen mit
ähnlicher Aktivität in S **und** C. Neue Zeichenpaare und andere
Positionen sind vorab zurückzuhalten. Die Primärprüfung muss
zusätzlich die Trennbarkeit der Basismotive ausweisen. Andernfalls
lässt sich ein versagender Transfer erneut kaum von einer fehlenden
Basisrepräsentation trennen.
