# LR-0084 · Lokale Schwellen und Integrationszeiten bei visueller Belastung

**Eine lokal steigende Schwelle entschärft die sensorische Sättigung,
erschwert aber die Weiterleitung schwacher Reize.** Längere
Membranzeiten mildern die tiefe Stille und führen bei starken Reizen
teilweise zu tiefer Sättigung. Kein adaptiver Arm erfüllt die gemeinsamen
Kriterien für stabile Aktivität. Auch ein Erwerb der Zuordnung vom
Einzelzeichen zur Darstellung mit zwei Nachbarzeichen blieb aus.

[Kalibrierung](PILOT.md) · [Hauptversuch](PLAN.md) ·
[Erholungsversuch](RECOVERY.md) · [Rust](../examples/field_regulation.rs) ·
[Ergebnisse](results/summary.csv) · [Intervalle](results/effects.csv)

## Was das Gewebe erhält

Die [Debian-Aufnahmen aus LR-0078/79](../fixed_vision/README.md) werden
als archivierte vorzeichenbehaftete RGB-Differenzen bei 1280 × 800
abgespielt. Es gab keinen neuen VM-Lauf. Alle Eingangspixel gelangen an
die native Projektion. Bei `NestedBranches` besitzen die beiden
Rezeptorradien 16 × 16 bzw. 64 × 64 große räumliche Kacheln für die
anfängliche Zuordnung von Endpunkten. Die Eingangskontakte bleiben
fest. Alle Ströme einer Zielzelle werden vor dem gemeinsamen Impuls
summiert. Damit sind eine räumliche Vorstruktur und starke Verdichtung
gegeben. Eigene dendritische Zustände einzelner Äste sind hier offen.

Im [Startgraphen](../examples/fixed_vision/layout.rs) haben 256 Zellen
je acht Eingänge, insgesamt 2048 Kontakte. S, I, T und C bezeichnen
die vier ebenen Querschnitte mit je 64 Zellen. S wird von den
Rezeptoren angeregt. C ist der tiefe Messort. In der Rückwegvariante
werden einige Anfangsquellen in Richtung S→I, I→C, S/I→T, T→C und
C→T bevorzugt gewählt. Mindestens zwei Kontakte je Zielzelle können
von überall stammen. Positionen und Kontakte bleiben fest. Die
Bezeichnungen der Querschnitte gehen weder in die lokale Lernregel
noch in das Schwellenfeld ein. Die vier Ebenen tasten das stetige
Feld nur an wenigen Stellen ab. Ihre Funktion entsteht in dieser
Anordnung nicht vollständig selbstständig.

Mit der ortsabhängigen Stärke s aus [PILOT.md](PILOT.md) erhält
jede Zelle eine Grundschwelle 1 − 0,16(1 − s). Jeder eigene Spike
erhöht den lokalen Anpassungszustand um 0,10 s². Er klingt mit einer
Zeitkonstante von 1280 ms ab. Die wirkende Schwelle ist die Summe
aus Grundschwelle und Zustand. Die native LIF-Dynamik integriert mit
4 ms oder im zweiten Arm mit 4 + 6(1 − s) ms. Der statische Vergleich
setzt einen dauerhaften Aufschlag von 0,25 s² anstelle der
Spike-Anpassung. Diese Parameter wurden auf zwei separaten
Kalibrierpaaren nach Aktivitätswerten festgelegt. Die Anpassung
kennt lediglich ihre eigenen Entladungen. Wie in LR-0079 kann im
laufenden Gewebe zusätzlich die synapsenlokale Paarregel wirken.

## Hauptversuch

Je Serie acht neue Netzstarts und zwei andere Zeichenpaare. Die
Kalibrierung nutzt 81 und 82, die beiden Reihen 83 und 84 bzw. 85
und 86. Je Sitzung folgen 24 Erfahrungen mit Einzelzeichen und
demselben Zeichen mit q, 384 ms Pause, zwölf neue Erfahrungen mit
dem Partnerpaar und weitere 384 ms Pause. Zustandskopien sehen die
Prüfbilder. Das Zeichen mit qs kommt nur in Prüfungen vor. Die
Originalpixel des Zielzeichens bleiben beim Hinzufügen von q und qs
unverändert. Stimulation und Belegung sind zwischen den Armen gepaart.
Zeitangaben und Antworten werden ausschließlich extern ausgewertet.

Die Zahlenpaare zeigen Serie 1 und 2 bei Dosis 2. Die Spalten zu
Stille und Sättigung zählen **je 96 Antworten** aus 32 Motiven
unmittelbar nach Erfahrung und nach beiden Pausen. Ein Motiv ist
stabil, wenn über alle drei Zeitpunkte zugleich bei Einzelzeichen und
qs in S und C jeweils 1 bis 57 Zellen feuern und die Leerproben stumm
bleiben. Die letzte Spalte zählt daher **je 32 Motive**.

| Arm mit Paar-STDP | S ≥58 mit qs | C stumm einzeln | C ≥58 mit qs | Stabil |
|---|---:|---:|---:|---:|
| Einheitliche 16er-Kacheln wie LR-0079 | 96 / 94 | 48 / 27 | 0 / 0 | 0 / 0 |
| Hierarchische Kacheln, sonst unverändert | 75 / 82 | 42 / 26 | 0 / 0 | 1 / 2 |
| Nur Grundschwelle abgesenkt | 95 / 93 | 5 / 2 | 0 / 3 | 0 / 1 |
| Nur Spike-Anpassung | 25 / 32 | 94 / 91 | 0 / 0 | 0 / 0 |
| Grundschwelle plus Anpassung | 38 / 48 | 76 / 68 | 0 / 0 | 0 / 0 |
| Nur längere Membranzeit | 95 / 96 | 4 / 0 | 2 / 7 | 0 / 0 |
| Schwellenfeld plus längere Membranzeit | 45 / 49 | 60 / 55 | 18 / 25 | 2 / 0 |
| Statisch kalibriertes Schwellenfeld | 24 / 48 | 20 / 16 | 0 / 0 | 18 / 10 |

Gegenüber dem unveränderten hierarchischen Arm sinkt die
Sättigung in S mit dem adaptiven Schwellenfeld um 38,5 und 35,4
Prozentpunkte. Die 95-%-Intervalle der Differenz liegen bei
−58,3 bis −16,7 bzw. −52,1 bis −18,75 Punkten. Der Anteil stummer
tiefer Antworten steigt gleichzeitig um 35,4 und 43,75 Punkte
(8,3 bis 62,5 bzw. 25,0 bis 60,4). Alle Intervalle verwenden
4000 gepaarte Ziehungen über Netzstarts und Bildpaare. Nur zwei
Paare je Serie und die wechselseitige Verwendung bei Interferenz
begrenzen die Aussagekraft. Die 96 Antworten sind keine unabhängigen
Bildstichproben.

Die [statische Angleichung](results/matching.csv) an das dynamische
Feld misslingt. Über zwölf Aktivitätsgrößen liegen die maximalen
Abweichungen je Serie zwischen 33,3 und 53,1 Punkten. Der statische
Zustand mit eingefrorenen Gewichten bleibt für 17 und 9 Motive stabil.
Die gemeinsam verlängerte Membranzeit und Spike-Anpassung hat
hingegen bei unveränderten Gewichten einen passenden Vergleich mit
demselben dynamischen Feld. Die maximalen Abweichungen liegen dort
bei 6,25 und 7,3 Punkten, unter der Grenze von 10 Punkten.

### Trennung, Transfer und Eingriff

Für [Transfer](results/transfer.csv) zählen nur exklusive Merkmale
aus Zelladresse und 4-ms-Zeitbin. Die in der Einzelansicht bei X bzw.
Y exklusiven Merkmale müssen in der Prüfansicht jeweils häufiger
ihre Zuordnung behalten als zur anderen Identität wechseln.
Gemeinsame Aktivität und Gleichstand genügen nicht. Erwerb verlangt
zuvor fehlenden Transfer, erfolgreichen Transfer nach beiden Pausen
und je ein identisches exklusives Merkmal pro Richtung über beide
Ansichten und Zeitpunkte.

Nach der ersten Pause trennen die beiden adaptiven Arme in beiden
Serien mit qs alle 16 Paare in C beidseitig. Beim Einzelzeichen
gelingt das im Schwellenarm für 1 und 0, im kombinierten Arm für 3
und 3 Paare. Vom Einzelzeichen auf qs überträgt sich die Zuordnung
in keinem dieser vier Vergleiche. Auch der Erwerb bleibt überall
bei 0/16. Für die leichtere Zusatzdiagnose q→qs zählt der kombinierte
Arm 2 und 3 erworbene Fälle, die dynamisch identische Kontrolle ohne
STDP 2 und 2 und die Wiederholung einer Identität 3 und 2. Diese
einzelnen Beobachtungen stützen keinen spezifischen Lerngewinn.

Nach der ersten Pause ändert die [Sperre](results/cuts.csv) der
128 bevorzugten Rückwege im kombinierten Arm 40 und 38 der 64
T-Codes. Die gespiegelte Sperre aus I ändert 52 und 58. Der Transfer
in C bleibt in beiden Fällen bei null. Zielzellen, Polarität, Abstand
und Verzögerung sind je Kontakt gepaart. Quellaktivität und aktuelle
Gewichte sind frei und können differieren. Die Gewichtsmasse ist
nur beim zweiten Eingriffstermin gemessen. Weitere freie Wege und
bereits laufende Signale können die Zielzellen erreichen. Der Versuch
zeigt eine Wirkung auf die Aktivität. Ein spezifischer Beitrag zur
Generalisation bleibt offen.

## Erholung bei unveränderten Gewichten

Die [Folgeprüfung](RECOVERY.md) verwendet dieselben Archive in zwei
weiteren Serien mit je sechs neuen Initialisierungen. Jede Sitzung
erhält zweimal zwölf Erfahrungen, erst mit einer Identität, dann mit
der anderen. Beide Reihenfolgen sind vertreten. Alle Gewichte bleiben
fest. Die Werte zeigen **je 48 Reaktionen** aus 24 Motiven in zwei
Reihenfolgen für das adaptive Feld mit 4 ms Membranzeit.

| Zeit seit Ende der Erfahrung | S ≥58 mit qs | C stumm beim Einzelzeichen |
|---|---:|---:|
| Vor jeder Erfahrung | 46 / 48 | 10 / 0 |
| Unmittelbar danach | 4 / 18 | 48 / 46 |
| 384 ms | 23 / 39 | 43 / 39 |
| 2560 ms | 46 / 48 | 12 / 1 |
| 5120 ms | 46 / 48 | 10 / 0 |

Zwischen 384 und 5120 ms rekrutiert ein Einzelzeichen gegenüber der
reinen Grundschwellenkontrolle im Mittel wieder 13,75 und 14,77
zusätzliche S-Zellen. Der Anteil stummer C-Antworten fällt um 68,75
und 81,25 Punkte. Gleichzeitig steigt die S-Sättigung beim starken
Reiz um 47,9 und 18,75 Punkte. Der letzte Wert bleibt unter der
festgelegten Grenze von 20 Punkten. Damit ist der vollständige
Kriterienkatalog für reversible Dämpfung nur in der ersten Serie
erfüllt. Der beobachtete Verlauf zeigt, dass der vorübergehende
Ausfall schwacher Antworten auch bei festen Gewichten auftreten kann.

Im gesamten Ruheverlauf und bei allen Leerproben der Zusatzreihe gab es
keine Entladung. Nach vier Zeitkonstanten weicht die verbleibende
Schwellenanhebung pro Zelle um höchstens 6,8 × 10⁻⁸ vom anfänglichen
Aufschlag mal exp(−4) ab. Dies ist ein numerischer Vergleich an den
beobachteten Zuständen.

Im [statischen Vergleich](results/recovery/effects.csv) halten 10 und
7 von 24 Motiven alle vier Nachmessungen in beiden Reihenfolgen stabil.
Bei unveränderter hierarchischer Projektion ohne Feld sind es 4 und 0,
beim adaptiven Feld 0 und 0. Die 95-%-Intervalle des statischen
Vorteils reichen von 0 bis 58,3 und von 8,3 bis 58,3 Punkten.
Die untere Grenze null verfehlt das Kriterium der ersten Serie.

**Nächster Versuch.** Ein begrenzter Aufschlag bei gleicher lokaler
Anpassungsrate könnte die Empfindlichkeit gegenüber schwachen
Eingängen bewahren. Zu prüfen wären vorab festgelegte Obergrenzen,
beispielsweise 0,25 und 0,50 Schwelleneinheiten, mit derselben
ungedeckelten Regel, statischer Kontrolle, mehreren Wechselrhythmen
und unabhängig aufgenommenen Reizpaaren. Entscheidend bleiben die
gleichzeitige Stabilität beider Reizstärken und die Zuordnung von
Einzelzeichen zu komplexeren Ansichten. Keine Grenze ist bereits
als optimal nachgewiesen.

## Daten und Reproduktion

Der [vollständige Ausgabevergleich](results/pilot/anchors.csv)
stimmt bei acht historischen Sitzungen mit LR-0079 überein. Alle
8 Referenzen, 208 Kalibrierungen, 928 Hauptsitzungen und 288
Erholungssitzungen wurden [erneut ausgeführt](results/replay.json) und in ihren kanonischen
Eingaben, Rohantworten und Messwerten reproduziert. Ressourcen- und
Buildangaben sind separat protokolliert. Die Hauptreihe umfasst
124 160 Simulations- und Messfenster, 1856 motivbezogene Prüfungen
und 29 696 Vergleiche von Ansicht und Messort. Nur in zwei regulären
Interferenzfenstern des Arms mit längerer Membranzeit lagen einzelne
Entladungen vor dem neuen Reiz. Alle Leerproben waren stumm.

Die [Tabellen](results) enthalten je Sitzung Prüfsummen von Eingabe,
Strom, Topologie, Parametern, Schwellen, Endzustand und Ausgabe.
`windows.csv.gz` enthält Zell-Zeit-Masken in Hexadezimalform für
Diagnosekopien, Zeit und Latenz in µs sowie Rekrutierung, Kontakte
und Gewichtsänderungen. Für jedes reguläre Fenster werden Minima,
Mittelwerte und Maxima der lokalen Schwellen pro Querschnitt sowie
der größte Rekonstruktionsfehler gespeichert. Die unabhängige
Rechnung aus den eigenen Spikes jeder Zelle wich um höchstens
2,61 × 10⁻⁶ ab. Die nativen Sitzungsprozesse benötigten summiert
248,35 CPU-Sekunden in der Hauptreihe und 62,72 in der Erholungsreihe.
Der höchste Speicherbedarf eines Einzelprozesses lag bei 63 744 bzw.
33 980 KiB.

Aus `NERVA_Modell/research` mit lokalem Cargo-Cache, Python und
NumPy. Die erste Prüfung rekonstruiert mit der Python-Standardbibliothek
die Entscheidungen für die beiden Hauptansichten und die
Erholungsreihe aus den archivierten Masken. Die beiden Skripte
simulieren neu. Ein optionaler zusätzlicher Pfad zu einem neuen
Verzeichnis bewahrt die Rohdaten des jeweiligen Skripts auf.

```bash
python3 -m field_regulation.audit
PYTHON=python3 WORKERS=6 bash field_regulation/verify.sh
PYTHON=python3 WORKERS=6 bash field_regulation/verify_recovery.sh
```
