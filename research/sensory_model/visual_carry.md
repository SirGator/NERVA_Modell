# Ändern Restbeträge nach zwei Übungen die Bildreaktion?

Bei **2.304 gepaarten Bildprüfungen** unterschieden sich
elf Impulsfolgen im Kern und acht in der Motorik. Die gewählten
Tasten stimmten in allen Paaren überein. Dabei waren mit
Restbeträgen mehr als doppelt so viele Endgewichte verändert wie
bei direkter Speicherung. Keine der vier Schaltungen erreichte
das vorab definierte Kriterium für besseren Erhalt der ersten
Übung.

[Versuchsplan](VISUAL_CARRY_PLAN.md) ·
[Versuchsablauf](../examples/visual_placement/interference.rs) ·
[Messungen](results/visual-carry.jsonl.xz) ·
[Ergebnisse je Start](results/visual-carry-estimates.json.gz) ·
[Auswertung](visual_carry.py) · [Unabhängige Prüfung](audit_visual_carry.py) ·
[Testfälle](test_visual_carry.py)

![Bei allen vier Kombinationen aus Profil und Schaltung verändern Restbeträge mehr Endgewichte. Pro Kombination weichen höchstens fünf von 576 Kernantworten ab. Die gewählten Tasten bleiben gleich.](../sensory_organization/figures/visual-carry.svg)

## Was wir verglichen haben

Beim [ersten Bild des VGA-Gastes](visual_frame.md) konnten viele
angeforderte Gewichtsschritte einzeln nicht gespeichert werden.
Die vorhandene Restbetragsrechnung führt kleine verbleibende
Beträge bis zu einer darstellbaren Gewichtsänderung mit. Uns
interessierte, ob der Unterschied nach zwei Lernphasen in einer
neuen Bildreaktion wiederzufinden ist.

Wir verwendeten den regulären visuellen Modellkern mit 256
Verarbeitungszellen, 16 × 16 RGB-Eingängen, fester Topologie
und aktiver Neuromodulation. Die Dreifaktorregel speicherte
Gewichtsänderungen entweder unmittelbar als `f32` oder mit
Restbeträgen. Die 24 Startwerte von 31900 bis 31923 kamen in
allen acht Bedingungen vor. Zwischen den Speicherverfahren
stimmten pro Paar die Ausgangsgewichte, Verbindungen und
Eingaben überein. Bei den vierteiligen Schaltungen hatte jede
Hemisphäre vier Zellgruppen und jede Zelle eine Brücke zur
nächsten Hemisphäre.

Jedes Netz sah die Zeichenpaare i/m und c/x in beiden
Reihenfolgen. Je Reihenfolge durfte es in keinem Block, im
ersten, im zweiten oder in beiden Blöcken lernen. Das ergibt
192 Netze und 1.536 Verläufe. Nach fünf Sekunden Pause prüften
wir auf getrennten Kopien zwölf zurückgehaltene Ansichten und
ein schwarzes Kontrollbild. Die Messung verwendet feste
Bildfolgen ohne laufenden Gast. Aktionsrückmeldung und
Homöostase sind ausgeschaltet. Diese Bedingungen weichen vom
frei lernenden Desktop ab.

## Gewicht und Ausgabe

Die Auswertung vergleicht die beiden durchgehend lernenden
Verläufe nach beiden Blöcken. Pro Zeile gibt es 24 Starts,
zwei Reihenfolgen und 4.936 Kontaktgewichte pro Endzustand,
also 236.928 Gewichtsvergleiche. Ein Kontakt kann in beiden
Reihenfolgen zählen. Ein mehrfach geändertes Gewicht mit dem
ursprünglichen Endwert zählt als unverändert.

| Profil und Kern | Direkt gegenüber Anfang | Mit Restbeträgen gegenüber Anfang | Unterschied zwischen Verfahren |
|---|---:|---:|---:|
| Kortikal, räumlich | 16.154 | 29.172 | 29.173 |
| Kortikal, vier Teile | 12.181 | 25.201 | 25.200 |
| Hippocampal, räumlich | 12.103 | 26.758 | 26.756 |
| Hippocampal, vier Teile | 10.094 | 23.909 | 23.905 |
| **Gesamt** | **50.532** | **105.040** | **105.034** |

Die letzte Spalte vergleicht für jeden Kontakt die beiden
erreichten Endwerte direkt. Ein Gewicht kann sich in beiden
Verfahren vom Anfang unterscheiden und zwei verschiedene
Endwerte annehmen.

In der Tabelle der Bildreaktionen stehen vor der Klammer
die abweichenden Impulsfolgen unter 576 gepaarten Prüfungen,
in der Klammer die betroffenen Starts von 24. Für die Zählung
je Zelle ignorieren wir den Zeitpunkt jedes Impulses.

| Profil und Kern | Kern mit Zeiten | Andere Zahl je Kernzelle | Motorik mit Zeiten | Andere Zahl je Motorzelle | Andere Tasten |
|---|---:|---:|---:|---:|---:|
| Kortikal, räumlich | 2 (2) | 1 | 2 (2) | 0 | 0 |
| Kortikal, vier Teile | 5 (3) | 0 | 5 (3) | 0 | 0 |
| Hippocampal, räumlich | 3 (3) | 0 | 1 (1) | 0 | 0 |
| Hippocampal, vier Teile | 1 (1) | 1 | 0 (0) | 0 | 0 |

Kein Vergleich erreichte die Schwelle von zwölf betroffenen
Starts. Bei neun der elf Kernreaktionen und allen acht
motorischen Reaktionen änderten sich ausschließlich die
Impulszeiten bei gleicher Impulszahl pro Zelle. Allein Start
31907 lieferte sechs der elf abweichenden Kernreaktionen
und fünf der acht abweichenden motorischen Reaktionen. Die
Bildpaare sind wiederholte Messungen an denselben Starts.

**Zusätzliche Kontrolle gegen fehlende Ausgabe.** In jedem
Verfahren enthielten alle 2.304 Prüfbilder nach dem Lernen
eine Tastenauswahl. Gegenüber dem Verlauf ohne Gewichtslernen
wich die Kernimpulsfolge bei direkter Speicherung in 14 Fällen
und mit Restbeträgen in 25 Fällen ab. In der Motorik waren es
acht und 16. Die Tastenauswahl blieb auch gegenüber der
jeweiligen Kontrolle in allen Fällen gleich. Es gab keine
vorgegebene richtige Taste.

## War die erste Übung überhaupt nachweisbar?

Für jede der vier Schaltungen und jedes Speicherverfahren gibt
es 288 Prüfungen zu den Zeichen des ersten Blocks. Wir zählen,
wie oft sich die Reaktion nach Lernen allein im ersten Block
von der Reaktion ohne Lernen unterscheidet. Zur eindeutigen
Zuordnung muss sie zusätzlich von der Reaktion nach Lernen
allein im zweiten Block abweichen. Erst dann lässt sich
prüfen, ob dieselbe vollständige Kernimpulsfolge nach Lernen
in beiden Blöcken wiederkehrt.

| Profil und Kern | Erste Übung verändert die Antwort, direkt / mit Rest | Eindeutig zuordenbar, direkt / mit Rest | Exakt erhalten, direkt / mit Rest |
|---|---:|---:|---:|
| Kortikal, räumlich | 0 / 1 | 0 / 0 | 0 / 0 |
| Kortikal, vier Teile | 0 / 1 | 0 / 1 | 0 / 0 |
| Hippocampal, räumlich | 1 / 1 | 0 / 0 | 0 / 0 |
| Hippocampal, vier Teile | 1 / 1 | 0 / 0 | 0 / 0 |

Von zusammen 1.152 Prüfungen je Speicherverfahren ließ sich
direkt keine und mit Restbeträgen eine Antwort eindeutig
dem ersten Block zuordnen. In diesem einen Fall entsprach
die Antwort nach beiden Übungen der Kontrolle mit der zweiten
Übung allein. Für den zweiten Block blieben bei beiden
Speicherverfahren jeweils zwei Antworten eindeutig erhalten.

**Damit fehlt bereits eine ausreichend häufig messbare
Ausgangsfähigkeit.** Das Ergebnis lässt offen, wie gut eine
nachweislich erworbene Regel erhalten geblieben wäre. Es zeigt
weder eine Zerstörung des Gelernten noch einen Verlust des
Zugriffs. Eine größere Zahl geänderter Endgewichte reicht als
Kriterium für brauchbares Lernen nicht aus.

Beim [früheren Hemisphärenversuch mit der Paarregel](visual_hemispheres.md)
waren wesentlich mehr Antworten unterscheidbar. Dort galten andere
Startwerte und Einstellungen. Für die [Langzeitreihe](../SENSORY_LANGZEITFORSCHUNG_GOAL.md)
sollte ein direkter Vergleich auf denselben Starts zuerst den
Erwerb einer beobachtbaren Handlung nachweisen. Lege fest, wann
ein Erwerb zählt, und prüfe erst danach Übertragung und Verlust.

## Nachrechnung und Wiederholung

Die unabhängige Auswertung prüft die Versuchsanordnung, Eingaben,
Kontakte, 19.968 Bildprüfungen einschließlich der schwarzen
Kontrollen und alle Entscheidungen über den Erhalt. Die folgenden
Aufrufe beginnen in `NERVA_Modell/research`. Für die unabhängige
Prüfung ist NumPy nötig, für die Grafik zusätzlich Matplotlib.

```sh
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/visual-carry
python3 -B -S -m sensory_model.visual_carry "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_visual_carry "$p.jsonl.xz" "$p-estimates.json.gz"
python3 -B -m unittest sensory_model.test_visual_carry
python3 -B -m sensory_organization.visual_carry_figure
```

Für zwei ausgewählte Starts wiederholten wir jeweils alle acht
Bedingungen direkt im nativen Modell. Für Start 31900 nutzten wir
das ursprüngliche Versuchsprogramm, für Start 31907 das Modell
nach der Änderung des Speicherformats. Alle 16 Wiederholungen
stimmten vollständig mit den archivierten Antworten überein.
Wir wählten Start 31907 wegen der bereits beobachteten Abweichungen
aus. Diese Wiederholung prüft die Reproduzierbarkeit und zählt
deshalb nicht als zusätzlicher unabhängiger Start.

Der folgende vollständige Neulauf vergleicht alle 192 nativen
Antworten mit dem Archiv. Dafür braucht man das Framework,
die lokalen Rust-Abhängigkeiten und erheblich mehr Rechenzeit.

```sh
python3 -B -S -m sensory_model.build --offline --test --visual-placement
python3 -B -m sensory_model.audit_visual_carry "$p.jsonl.xz" "$p-estimates.json.gz" \
  --binary target/release/examples/visual_placement --jobs 4
```
