# Wie viel verändert die lokale chemische Modulation gegenüber einer kleineren Lernrate?

**Ein konstanter Faktor von 0,65 reproduziert bei den beiden frischen
Starts 93,8 % und 92,5 % der Abnahme der gesamten Gewichtsbewegung.**
Die lokale Rückkopplung dämpft die Bewegung jeweils noch etwas stärker.

## Gegenprobe

Die mittleren Faktoren 0,65273 und 0,64637 aus den bereits
[veröffentlichten Verläufen](intrinsic-results.json.gz) bestimmten die
Wahl von 0,65 im [Zusatzversuch](INTRINSIC_PLAN.md#zusatzversuch-zur-chemischen-dämpfung).
Die Kontrollvariante Fflat bildet genau wie F die chemische Spur pro
Zielzelle und berechnet die Rezeptorantwort. Für die Gewichtsänderung
setzt sie den Faktor in jedem Fenster auf 0,65. In E ist er 1. In F
bestimmt die Zielzelle den Faktor $1/(1+c)$ selbst über ihre eigene
Aktivität. Es gibt keine Belohnung und kein zusätzliches Trainingsziel.

Die fünf Kopien je Start verarbeiten die gleichen 1.000 aufgezeichneten
Fenster ab Abschnitt 2. Die zusätzlichen Läufe benötigen 43,28 und
43,06 Sekunden für jeweils 50 Sekunden Modellzeit, ohne Auslese.
Referenz, C, E und F reproduzieren pro Start den vorherigen Modellzustand
und die zugehörigen Lernspuren bytegleich. Auch die Ausleseergebnisse
dieser vier Zweige stimmen mit den früheren Messungen überein.

Für $L_X=\sum_{t,i}|w_{i,t+1}-w_{i,t}|$ über alle veränderten
Kontakte messen wir $(L_E-L_{\rm Fflat})/(L_E-L_F)$. Das Verhältnis
beschreibt die beobachteten Abstände. Es zerlegt keine kausalen Anteile.
Der mittlere Faktor gewichtet die Zielzellen gleich, während eine
Gewichtsänderung zusätzlich von Eingangszahl, Evidenz und Gewicht
abhängt. Nach der ersten Änderung können sich auch die folgenden
neuronalen Verläufe unterscheiden.

| Start | Variante | $L_X$ | Sehgewichtssumme | Kernimpulse je 50 ms |
|---:|---|---:|---:|---:|
| 33025 | E | 111,666 | 685,239 | 634,526 |
| | Fflat | 72,532 | 678,257 | 625,581 |
| | F | 69,941 | 678,102 | 626,022 |
| 33026 | E | 111,380 | 685,933 | 642,876 |
| | Fflat | 72,144 | 678,834 | 634,124 |
| | F | 68,944 | 678,461 | 633,949 |

## Funktionale Messung auf eingefrorenen Kopien

Die [ursprüngliche Auslese](INTRINSIC.md#erster-vergleich-auf-derselben-erfahrung)
vergleicht Bild und Seitentausch sowie Wiederholung und Wechsel mit
gleichem Endbild. Die Kamerahistorie läuft bei diesem Vergleich mit.

| Start | Variante | Hell /48 | Folge /96 |
|---:|---|---:|---:|
| 33025 | C | 33 | 53 |
| | E | 31 | 55 |
| | Fflat | 27 | 53 |
| | F | 33 | 56 |
| 33026 | C | 27 | 50 |
| | E | 29 | 52 |
| | Fflat | 25 | 52 |
| | F | 28 | 50 |

Gegenüber Fflat verbessert F die Helligkeitsauslese um sechs und
drei Treffer. Beim ersten Start verbessert sich der Saldo auf sechs
Bildpaaren und verschlechtert sich auf keinem. Beim zweiten sind es vier
und eins. Die zweiseitigen Tauschwerte betragen 0,03125 und 0,375.
Beim Folgeversuch sind die Unterschiede +3 und −2 mit Tauschwerten
0,617 und 0,828. Die Tests haben explorativen Charakter. Beide Starts
teilen die Bildfolge und flossen bereits in die Wahl des Faktors ein.

Gegenüber C mit festen Gewichten liegt F bei der Helligkeit gleichauf
oder um einen Treffer vorn. Ein Vorteil der chemischen Regel gegenüber
dieser Kontrolle ist offen. Der gleichgerichtete Abstand zu Fflat bei
der Helligkeit liefert eine Hypothese für neue Initialisierungen mit
unverändertem Faktor. Eine weitere Kontrolle sollte die chemische
Spur je Zelle zeitlich verschieben, um die Unterschiede **zwischen**
Zellen von der Zuordnung zu einzelnen Zeitpunkten zu trennen.

## Reproduktion

Die [kompakten Ergebnisse](intrinsic-chemistry.json.gz) umfassen
Modell- und Spurenprüfsummen, 50-s-Bilanzen, die eingefrorenen
Messwerte und gepaarte Vergleiche. Aus `research/` prüfen.

```sh
python3 -B -m observatory.intrinsic_chemistry
python3 -B -m unittest observatory.test_intrinsic_chemistry
```

Eine Neumessung benötigt das lokale Archiv, die Lesebinärdateien des
ursprünglichen Versuchs und ein neues Ziel. Der Framework-Pfad zeigt
wie beim [Zeitvergleich](INTRINSIC_ALIGNMENT.md#reproduktion) auf die
Quellen von `2b5264e`. Die Messung aktualisiert das Ergebnisarchiv.

```sh
export OPENBLAS_NUM_THREADS=1
export NERVA_OBSERVER_FRAMEWORK=2b5264e670ad6496bb074e954208c9d256ff0e41
cargo --config 'paths=["../../.nerva-runs/intrinsic-framework"]' build \
  --features intrinsic-research --offline --locked --release \
  --example intrinsic_line --target-dir target/intrinsic-alignment
python3 -B -m observatory.intrinsic_chemistry --collect ../../.nerva-runs/free01 target/chemistry-reproduction
```
