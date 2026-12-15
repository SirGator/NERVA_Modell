# LR-0079 · Frühe Erregbarkeit neuer Zellen

**Eine vorübergehend niedrigere Schwelle zu Beginn neuer Erfahrungen
aktivierte deutlich mehr neue Zellen. Nach der Reifung ergab sich kein
verlässlicher Vorteil für den Erhalt älterer Antworten oder die Entstehung
neuer zeitlicher Unterscheidungen.** Der frühe Aktivierungseffekt trat
auch bei eingefrorenen Gewichten auf.

[Plan vor Messbeginn](PLAN.md) · [Rust-Versuch](../examples/maturation.rs) ·
[Versuchssteuerung](study.py) · [Auswertung](analyze.py) ·
[Alle Varianten](results/summary.csv) · [Gepaarte Effekte](results/effects.csv)

## Was wurde kontrolliert?

An 128 Gründern mit 1024 Kontakten untersuchten wir jeweils denselben
Ablauf von 44 Fenstern à 32 ms. Auf zwölf Präsentationen A folgten acht
Leerfenster, 16 Präsentationen B und acht Leerfenster. Je 32 verschiedene
Gründer erhielten die beiden Reizgruppen für A und B. Die verbleibenden
64 Gründer dienten zur Messung. Der gemeinsame Hintergrundreiz während
des Lernens ging an alle Gründer. 16 eingefügte Zellen erhielten
ausschließlich neuronale Eingänge.

Der Versuchsleiter fügte die Gruppe am Anfang der ersten Ruhephase oder
bei Beginn des B-Blocks ein. Alle Orte blieben ab Geburt fest. Jede neue
Zelle hatte vier Eingänge von nahe gelegenen erregenden Gründern und drei
Ausgänge zu weiteren benachbarten Gründern. Die Schwellen betrugen für
64 oder 256 ms entweder 0,6 oder 1,3. Danach lagen sie wie bei der
Kontrolle dauerhaft bei 1. Vergleichsarme liefen ohne Einfügung sowie
jeweils mit nach A eingefrorenen Gewichten. Bei aktiver Plastizität
veränderte nur die lokale Paarregel die Gewichte. Alle Entscheidungen
über Einfügung und Schwellen waren vorgegeben. Die Studie isoliert
Erregbarkeit und Zeitpunkt unter künstlich bereitgestellter Verdrahtung.
Sie prüft weder selbstorganisierte Geburt noch eine Ressourcenregel.
Es wurden synthetische Reize verwendet.

Sechs Netzstarts gekreuzt mit drei Reizfamilien ergaben je Serie 18
gepaarte Sitzungen pro Variante. Eine zweite Serie verwendete weitere
Netze und Quellen. Insgesamt ergaben sich 792 Durchläufe. Gemessen wurde
auf getrennten Kopien ohne Lernen und ohne Hintergrund nach A vor der
Einfügung und am Ende. Die Auswertung hatte keinen Rückkanal zum Modell.

## Wirkung zu Beginn von B

Die Zahlenpaare geben die beiden Serien bei aktiver Plastizität und
Einfügung zu Beginn von B wieder. Die ersten beiden Spalten mit
Messwerten zählen je bis zu 288 neue Zellen über 18 Sitzungen.
In den Schlussproben hatten alle dieselbe Schwelle 1.

| Anfangsschwelle und Dauer | Mindestens ein Spike in B-Fenstern 1–8 | Aktiv in den vier Schlussproben | Veränderte Erstbins bei Ausgangssperre |
|---|---:|---:|---:|
| 1 durchgehend | 21 / 38 | 41 / 80 | 22 / 107 |
| 0,6 für 64 ms | 134 / 147 | 45 / 78 | 33 / 93 |
| 0,6 für 256 ms | 138 / 154 | 54 / 89 | 43 / 85 |
| 1,3 für 64 ms | 21 / 36 | 41 / 79 | 24 / 100 |
| 1,3 für 256 ms | 0 / 0 | 41 / 79 | 24 / 92 |

Im vorab ausgewählten Vergleich 0,6 für 256 ms gegen konstant 1 feuerten
in den ersten acht B-Fenstern je Sitzung **6,50 [4,33 bis 9,33]** und
**6,44 [4,78 bis 8,33]** zusätzliche Kinder. Bei eingefrorenen Gewichten
waren es 6,50 und 6,22. Die Differenz dieser Effekte gegenüber der
eingefrorenen Kontrolle umfasste jeweils null.

Bei Einfügung während der Ruhephase traten in den acht Leerfenstern
keine Spikes auf. Alle Schwellen waren bereits zu Beginn von B wieder
bei 1. Die Geometrie, Kontakte, Endgewichte sowie die beobachteten
Schlussproben stimmten für alle fünf Schwellenpläne jeweils mit der
Kontrolle mit Schwelle 1 und Einfügung zu B-Beginn überein. Das ist
ein Grenzfall ohne Aktivität während der Reifung. Die Wirkung von
spontaner Ruheaktivität bleibt offen.

## Einfluss auf ältere Antworten

Für jede A- und B-Richtung XY und YX erhält eine ältere Messzelle den
1-ms-Bin ihres ersten Spikes, bei Stille einen eigenen Wert nach dem
letzten Bin. Bei ungleichen Bins bestimmt die frühere Richtung das
Vorzeichen. A-Erhalt erfordert dieselbe Zelle mit demselben Vorzeichen
wie nach A. B-Zugang erfordert eine zuvor für B unentschiedene Zelle
mit einer Richtungspräferenz am Ende. Die ursprüngliche Präferenz
kann bereits aus der Startgeometrie folgen.

Die Sperre aller 48 neuen Ausgänge betraf ausschließlich künftige
Sendungen auf der jeweiligen Kopie. Pro Serie gab es 4608 Vergleiche
je Arm über 64 Zellen, vier Proben und 18 Sitzungen. Im Hauptarm
änderten sich 43 bzw. 85 Erstbins, darunter 32 bzw. 50 Wechsel zwischen
Stille und Aktivität. Es gab keine nachlaufenden Impulse gesperrter
Ausgänge und keine Antwort der 64 Zellen in der leeren Schlussprobe.
Keine der vier regulären Proben war im Messbereich völlig still oder
erreichte mindestens 90 % aktive Zellen.

| Vergleich 0,6 für 256 ms gegen 1, beide plastisch | Serie 1 | Serie 2 |
|---|---:|---:|
| Differenz geänderter Erstbins je Sitzung | +1,17 [0,22 bis 2,33] | −1,22 [−4,89 bis 1,39] |
| Erhaltene A-Richtungen | 255 gegen 261 von 265 | 320 gegen 322 von 345 |
| Differenz A-Erhalt je Sitzung | −0,33 [−0,83 bis 0] | −0,11 [−0,67 bis 0,33] |
| Neue B-Richtungen | 139 gegen 130 von 889 | 154 gegen 151 von 942 |
| Differenz B-Zugang je Sitzung | +0,50 [0 bis 1,33] | +0,17 [−1,06 bis 1,50] |

Ohne Einfügung erschienen bei aktiver STDP bereits 127 bzw. 138 neue
B-Richtungen, bei eingefrorenen Gewichten keine. Mit Einfügung und
eingefrorenen Gewichten waren es drei bzw. vier im Hauptarm und bei der
konstanten Schwelle. Diese Vergleiche trennen den allgemeinen Effekt
aktiver Plastizität vom zusätzlichen Einfluss der Anfangsschwelle.

Ergänzend prüften wir nach der Hauptauswertung die Identität einzelner
Antworten unter der Ausgangssperre. Im Hauptarm verschwanden oder
wechselten 10 von 139 bzw. 17 von 154 neuen B-Präferenzen ihre Richtung.
Bei erhaltenen A-Präferenzen waren es 0 von 255 und 0 von 320. Eine
späte Unterbrechung kann frühere Folgen der Aktivität im Lernverlauf
nicht rückgängig machen.

Die 95-%-Perzentilintervalle beruhen auf 4000 gepaarten gekreuzten
Bootstrapziehungen über Netzstarts und Reizfamilien. Nur der frühe
Aktivierungseffekt erfüllte das vereinbarte Kriterium in beiden Serien.
Die wenigen Quellen und die mehreren Vergleiche begrenzen die Aussage.
Eine externe Richtungspräferenz belegt weder eigenständige Nutzung noch
Übertragung auf neue Aufgaben. Ein nächster Versuch könnte die
Ausgänge während der Lernfenster und während der Abfrage getrennt
unterbrechen, um die Entstehung und die spätere Vermittlung eines
Unterschieds auseinanderzuhalten.

## Reproduktion und Daten

Ab `NERVA_Modell/research` auf Linux mit benachbartem `NERVA`, lokalem
Cargo-Cache, Python und NumPy. Der optionale Ausgabeordner muss neu sein.

```bash
PYTHON=python3 WORKERS=4 bash maturation/verify.sh /tmp/nerva-reifung
```

Der vollständige Vergleich wiederholt den Rust-Versuch samt zwei Tests,
prüft Startzustände, stationäre Geometrie, Zeitplan, Kontrollen und
Ausgabehashes sowie alle deterministischen Tabellen. Die lokale Ablage
liegt unter `Messungen/Beobachtung/20261212/DebianEntwicklung/Maturation-01`.
Der erste Lauf `study` und der nach einer gleichwertigen Schreibweise
der Seed-Parität wiederholte Lauf `stationary` lieferten dieselben
792 Ausgabehashes. Messwerte zu Laufzeit, Speicher und Buildumgebung
sind vom Gleichheitsvergleich ausgenommen. Für `stationary` wurden
insgesamt 26,3 CPU-Sekunden und maximal 34.016 KiB je Prozess gemessen.

Die [Ergebnistabellen](results/) verwenden UTF-8 und gzip. Das Manifest
nennt Basiscommits, zusätzliche Quellhashes, Binärhash, Aufträge und
technische Grenzen. `runs` enthält Einzelwerte und Hashes, `windows` die
34.848 Lern- und Ruhefenster, `resources` den Verbrauch je Prozess.
In `trials` steht je eine Zeile pro Sitzung und Probenart mit allen
Spikepaaren aus Zell-ID und Zeit in µs für Vorzustand, Endzustand und
Sperre. Die Namen folgen `Serie-Netz-Quelle-Lernen-Phase-Arm`. Die
Abschlussgrenze von 32 ms gehört zum letzten Bin. `summary` summiert je
18 Sitzungen. `*_lost` zählt den Verlust oder die Umkehr eines konkreten
Vorzeichens unter der Sperre. In `effects` vergleicht `primary` den
Hauptarm mit der konstanten Schwelle, `frozen` wiederholt dies bei
eingefrorenen Gewichten, `interaction` zieht den zweiten Kontrast vom
ersten ab. `low8_learning` vergleicht direkt die beiden Lernzustände des
Hauptarms.
