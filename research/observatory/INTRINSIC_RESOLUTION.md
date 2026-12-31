
# Lokales Lernen mit 50 und 5 ms im regulären Sensory-Modell

Die feinere Abtastung verbessert die Auslese von Wiederholung oder Wechsel
in diesen Läufen kaum. Nach Angleichung des Kameraeingangs erzielt Efine
53 und 48 von 96 Treffern gegenüber 53 und 47 bei E. Die Kontrolle
mit festen Gewichten erreicht 51 und 55. Eine zusätzliche Eingangsspur
mit 10 ms Zeitkonstante senkt die Trefferzahl in beiden Starts.

## Vergleich

Beide frischen Initialisierungen verarbeiteten dieselben 1.000 Fenster
aus dem versiegelten Debian-Abschnitt 2. Das ergibt je 50 s Modellzeit
und rund 46,3 bzw. 46,4 s reale Laufzeit für acht parallele Kopien pro
Start. Die vor dem Versuch festgelegten Varianten behalten alle 50 ms
einen Kamera- und Handlungsschritt. Efine, Erate und Elag publizieren
Gewichte zusätzlich nach jedem 5-ms-Intervall. Die Mittelwert- und
Evidenzzeitkonstanten bleiben 2 s und 200 ms. Die Schrittweite sinkt
von 0,01 auf 0,001. Erate multipliziert die Ankunftssumme vor der
Sättigung mit zehn. Elag glättet den gesättigten Eingang mit 10 ms.
[Versuchsplan](INTRINSIC_PLAN.md#zusatzversuch-zur-zeitlichen-auflösung)

Die festen Gewichte Cfine reproduzieren das vollständige native Modell
von C bytegenau. Kanalraten, geordnete ausgesendete Pulse und geordnete
externe Ankünfte stimmen bei angeglichener Kamera in 144 von 144
Paarvergleichen je Zweig überein. A, C, E und die unveränderte
Archivkontrolle reproduzieren ihre jeweiligen früheren Ergebnisse
einschließlich der nativen und zusätzlichen Checkpoints.

## Gewichte und Auslese

Die Helligkeitsauslese verwendet 24 unbekannte Bildpaare. Für die
Folgeauslese wird nur die Aktivität im zweiten 50-ms-Fenster verwendet.
Nach Angleichung sieht die Kamera dort für beide Vorgänger exakt
dieselben Eingangsimpulse. Der Erwartungswert beim Raten liegt bei
24 von 48 bzw. 48 von 96.

| Start | Regel | Absolute Gewichtsänderungen aufsummiert | Änderung der Sehgewichtssumme | Hell /48 | Folge /96 | Folge mit gleicher Kamera /96 |
|---|---|---:|---:|---:|---:|---:|
| 33025 | C | 0 | 0 | 33 | 53 | 51 |
| 33025 | E | 111,666 | +19,943 | 31 | 55 | 53 |
| 33025 | Efine | 48,361 | +3,854 | 34 | 51 | 53 |
| 33025 | Erate | 144,375 | +9,853 | 27 | 50 | 50 |
| 33025 | Elag | 20,042 | +0,490 | 32 | 48 | 40 |
| 33026 | C | 0 | 0 | 27 | 50 | 55 |
| 33026 | E | 111,380 | +20,471 | 29 | 52 | 47 |
| 33026 | Efine | 48,364 | +3,025 | 26 | 53 | 48 |
| 33026 | Erate | 143,858 | +7,539 | 27 | 51 | 47 |
| 33026 | Elag | 19,653 | +0,148 | 26 | 53 | 44 |

Für Efine gegenüber E ergeben sich nach Kameraangleichung in beiden
Starts zweiseitige Tauschanteile von 1,000. Gegenüber C sind es 0,872
und 0,359. Elag verliert gegenüber Efine 13 bzw. vier Treffer. Dafür
ergeben sich 0,058 und 0,665. Je Ursprungsbild zählen beide Orientierungen
zusammen. Die Unterschiede bleiben explorativ. Zwei Initialisierungen
teilen dieselbe Aufnahme und dieselben Testbilder.

Die Lernschrittweite allein erklärt die Gewichtsveränderungen nicht.
Im ersten Start sinkt bei Efine der Anteil der Gewichtsbegrenzung an
der Änderung der Sehgewichtssumme von +25,682 auf +7,846. Der
vorzeichenabhängige Beitrag bleibt negativ (−5,738 bzw. −3,992).
Die anderen Messwerte verändern ihrerseits die Dynamik. Mit
ratenskalierter Ankunftssumme bewegt Erate die Gewichte sogar stärker
als E. Die zusätzlichen Zeitpunkte verändern also auch Größe und
Verteilung der Evidenz.

## Mathematische Kontrolle

Für konstanten Schrittanteil `q` und festes Gewichtsziel schließen
zehn Teilschritte zusammen den Anteil `1-(1-q)^{10}` des ursprünglichen
Abstands. Die Abweichung von `10q` ist höchstens `45q^2`. Auch bei
wechselnden Zielen lässt sich der Beitrag der schrittweisen
Gewichtsänderung gegenüber der Auswertung am gemeinsamen
Anfangsgewicht beschränken. Das kontrolliert die Rechenwirkung der
Schrittweite unter gegebenen Vorschlägen. In einer rückgekoppelten
Simulation können sich die Vorschläge und Zellzustände ändern.
Ein separates Lean-Gegenbeispiel liefert entgegengesetzte feine
Lernrichtungen bei gleichem groben Eingang, Zielmittel und Endwert.
[Lean-Beweise und Beispiel](https://github.com/SirGator/NERVA_Math/blob/aaa462e84eeb1df33576ae086f1e08dd60a88aca/research/validation/CenteredResolution.md)

## Reproduktion

Die [kompakten Daten](intrinsic-resolution.json.gz) enthalten die
Entscheidungen pro Bildpaar und Prüfwerte der verwendeten Checkpoints.
Die Prüfung läuft in `research`. Für die Neuberechnung werden die
versiegelten Eingaben, die archivierten Diagnoseprogramme und ein
neues Zielverzeichnis gebraucht.

```sh
OPENBLAS_NUM_THREADS=1 python3 -B -m observatory.intrinsic_resolution
```

```sh
root=../../.nerva-runs/free01
rev=2b5264e670ad6496bb074e954208c9d256ff0e41
target=target/intrinsic-resolution
mkdir -p "$target/framework"
git -C ../../NERVA archive "$rev" Cargo.toml src | tar -xf - -C "$target/framework"
NERVA_OBSERVER_FRAMEWORK="$rev" cargo --config 'paths=["target/intrinsic-resolution/framework"]' build --offline --locked --release --example intrinsic_line --features intrinsic-research --target-dir "$target"
OPENBLAS_NUM_THREADS=1 python3 -B -m observatory.intrinsic_resolution --collect "$root" "$target/new-run" --archive "$target/new-result.json.gz"
```
