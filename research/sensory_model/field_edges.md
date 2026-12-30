# Vier Richtungen erhalten den oberen Strich und das volle Quadrat

Die neue Verschaltung erhält in **2.544 von 2.544 Prüfungen**
alle Bildpunkte und beide Elektrodenmuster des ursprünglichen
Zeichens. Davon gewinnen 174 gegenüber dem geschlossenen Ring
und 670 gegenüber der unterbrochenen Hemmung. Alle zusätzlichen
Erfolge gegenüber diesen Kontrollen betreffen helle Störungen.

[Plan vor der Messung][plan] · [Versuch](field_edges.py) ·
[Archiv](results/field-edges.jsonl.xz) · [Einzelwerte](results/field-edges-estimates.json.gz) ·
[Unabhängige Prüfung](audit_field_edges.py)

![Vollständige Bildfelder nach Vorzeichen und Schutz echter Zeichen](../sensory_organization/figures/field-edges.svg)

## Was die Schaltung verändert

Beim [geschlossenen Ring](field_contrast.md) verhinderte an
der oberen Kante ein naher Strich häufig die Unterdrückung
eines Flecks. Jetzt erhält jedes ausreichend dichte Zentrum
vier Wege. Bei jedem fehlt eine andere Seite im hemmenden
Außenring. Genügt ein Weg, kann die Schaltung das Zentrum
und die zugehörigen starken Nachbarn hemmen. Sie erhält weder
die Kante noch die Lage des Zeichens als Eingabe.

Die starken Eingänge haben die Schwelle 160, die schwachen 24.
Ein Kandidat braucht die Mitte und mindestens sechs weitere
starke Impulse im Quadrat von drei mal drei Pixeln. Schwächere
Nachbarn können den Kandidaten hemmen. Eine gesonderte Zelle
schützt vollständig gefüllte Quadrate. Beide Vorzeichen haben
dieselben Wege. Ein erfolgreicher Bewegungsabgleich hemmt die
zusätzliche Schaltung.

## Andere Formen, Lagen und Farben

Wir behalten 63 Debian-Bilder und 96 gerasterte Zeichen bei.
Wir verschieben das Bild um einen Pixel nach links und einen
nach unten und versetzen den Fleck auf jeder Seite um zwei
Pixel. Die Kanalwerte sind 162, 192 und 226 oder ihre negativen
Gegenstücke. Bei sieben Pixeln fehlen zwei gegenüberliegende
Ecken. Bei acht Pixeln fehlt eine Seitenmitte. Jede Kombination
aus Größe und Vorzeichen umfasst vier Kanten pro Vorlage.

| Quelle und Verschaltung | 7 hell | 8 hell | 7 dunkel | 8 dunkel |
|---|---:|---:|---:|---:|
| Debian je 252, Ausgang getrennt | 104 | 99 | 252 | 252 |
| Ring geschlossen | 239 | 239 | 252 | 252 |
| Vier Richtungen | **252** | **252** | **252** | **252** |
| Ohne schwache Nachbarn | 252 | 252 | 252 | 252 |
| Ohne Quadratschutz | 252 | 252 | 252 | 252 |
| Raster je 384, Ausgang getrennt | 201 | 198 | 384 | 384 |
| Ring geschlossen | 310 | 310 | 384 | 384 |
| Vier Richtungen | **384** | **384** | **384** | **384** |
| Ohne schwache Nachbarn | 384 | 384 | 384 | 384 |
| Ohne Quadratschutz | 366 | 366 | 364 | 364 |

Der vorab geforderte Anteil von 90 % je Vorzeichen und Quelle
wird erreicht. Bei negativen Flecken reicht schon die
Nachbarschaft gleicher Polarität der früheren Schichten.
Die schwachen Nachbarn bringen in diesem Vergleich keinen
messbaren Zusatznutzen. Ohne den Schutz voller Quadrate gehen
fünf saubere Rasterzeichen und alle 13 vollen Quadrate verloren.
Die Anzahl von Zellen und Kontakten sowie die gelernte
Vorhersage und die vorzeichenbehafteten Eingaben der Schichten
sind in allen fünf Varianten je Ansicht identisch.

## Grenzen anhand derselben Aufnahmen

| Prüfung mit vier Richtungen | Debian | Raster |
|---|---:|---:|
| Sauber, ruhend | 63 / 63 | 96 / 96 |
| Bewegt, acht helle Pixel am Rand | 63 / 63 | 96 / 96 |
| Vier frühere Randpositionen | 252 / 252 | 384 / 384 |
| Helligkeit 179, links | 63 / 63 | 96 / 96 |
| Zwei mal vier helle Pixel am Rand | 1 / 63 | 4 / 96 |
| Linie aus acht hellen Pixeln am Rand | 1 / 63 | 4 / 96 |
| 16 helle Pixel in der Ferne bei ruhendem Bild | 0 / 63 | 0 / 96 |
| Volles Quadrat als eigenes Zeichen | 7 / 7 | 6 / 6 |
| Sieben oder acht Pixel als eigene Zeichen | 0 / 14 | 0 / 12 |

Bei den beiden kleinen Einzelzeichen versagt auch die Kontrolle
mit unterbrochenem Ausgang. Die älteren Schichten verwerfen
solche isolierten Flecken bereits. Ein kurzer Strich als Störung
ist eine andere Schwierigkeit. Die Form allein entscheidet nicht,
ob ein Strich zum Zeichen gehört. Diese Messung prüft neue
Störungen an bekannten Zeichen. Sie umfasst keine neue Schrift.

## Reproduktion

Die unabhängige Rekonstruktion kontrolliert 22.650 Bilder,
35.614.898 Impulse, 36.120 lokale Gewichtsänderungen und
261.760 gespeicherte Gewichte. Die [lokale Anwendung](README.md#helle-flecken-bei-ruhendem-und-bewegtem-cursor)
kann die vier Wege mit einem oder zwei Bildfeldern verwenden.

~~~sh
cd research
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/field-edges
python3 -B -m sensory_model.field_edges "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_field_edges "$p.jsonl.xz" "$p-estimates.json.gz"
python3 -B -m sensory_organization.field_edges_figure
~~~

[plan]: https://github.com/SirGator/NERVA_Modell/blob/ee27c642f27397d70441cf1f9dc2873c825eca2e/research/sensory_model/EDGE_PLAN.md
