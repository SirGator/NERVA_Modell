# LR-0079 · Phase 8 · Regionale Masse als externe Referenz

**Die Kriterien trennen die vier vorgeschlagenen Potenzgesetze
nicht.** Alle 17 untersuchten Aufteilungen erreichten den verlangten
Empfang bei begrenzter Sättigung. Keine erhielt die beidseitige
Selektivität bei mindestens vier der 36 Zeichenpaare unter
Doppelkonkurrenz. Im getesteten Raster wurde keine funktional
ausreichende Größe gefunden.

[Vorabplan](PLAN.md) · [Vorhersagen](results/predictions.csv) ·
[Alle Aufteilungen und Zähler](results/summary.csv) ·
[Prüfergebnisse](results/gates.csv) · [Gepaarte Unterschiede](results/effects.csv)

## Was wurde vorhergesagt?

S und C enthalten jeweils 64 Zellen. Die übrigen H = N − 128 Zellen
werden auf I und T verteilt. Der gemeinsame Bezugspunkt mit I = 64
und T = 32 ist eine gesetzte Referenz. Für
**T = 32 · (I / 64)^α** und festes H wird der ganzzahlige Wert mit
kleinstem absolutem Residuum gewählt. Die Vorhersagen für 256 und
320 Zellen wurden vor dem ersten Datenlauf festgeschrieben. Die
Kandidaten prognostizieren eine Aufteilung, keine Trefferquote.
Ihre Prüffrage lautet, ob die vorgeschlagene Konfiguration bei
mehr verfügbaren Zellen die extern gesetzten Kriterien erfüllt.

| α | N = 224, I / T | N = 256, I / T | N = 320, I / T | Empfang | Funktion |
|---:|---:|---:|---:|---:|---:|
| 0 | 64 / 32 | 96 / 32 | 160 / 32 | 3/3 | 0/3 |
| 0,5 | 64 / 32 | 90 / 38 | 144 / 48 | 3/3 | 0/3 |
| 1 | 64 / 32 | 85 / 43 | 128 / 64 | 3/3 | 0/3 |
| 1,5 | 64 / 32 | 82 / 46 | 115 / 77 | 3/3 | 0/3 |

Der Anker ist nur einmal gemessen. Zu den neun verschiedenen
Vorschlägen kommen acht weitere Kontrollaufteilungen. Es gab
keinen Fit auf die Prüfpunkte. Das Budget koppelt beide Anteile.
Aus diesem Versuch lässt sich keine unabhängige Wirkung einer
einzelnen regionalen Masse oder ein biologischer Exponent ableiten.

## Versuchsbedingungen

Der [Rust-Lauf](../examples/relay_scaling.rs) erhält Zählwerte,
Seed und Stromvektoren. Alle Kandidaten verwenden dieselben echten
Debian-Stromvektoren der [Belastungsdiagnose](../fixed_vision/LOAD.md)
bei 1280 × 800 und dreifacher Dosis. Der native Erzeuger wird neu
ausgeführt. Seine vollständigen Ein- und Ausgabehashes sowie die
Stromhashes werden für 36 Referenzläufe überprüft. Indizes 0/1,
2/3 und 6/7 liefern Basis, Verschiebung und Doppelkonkurrenz.
Diese Zusatzprüfung verwendet neue Graphen, aber dieselben Glyphen
und Projektionen. Sie ist keine unabhängige Prüfung mit neuen Bildern.

Bei festem N bleiben alle Positionen und Polaritäten über die
Aufteilungen identisch. S und C liegen bei x = 0 bzw. 1,5, der
Zwischenraum wird in x-Richtung mit zufälliger Position je Streifen
und freien y/z-Werten besetzt. Die Grenze der Anfangspräferenzen
ändert sich mit I und T. Pro Ziel gibt es acht verschiedene
Eingänge. S zieht frei, sonst bleiben zwei freie Plätze. I
bevorzugt sechs S-Kontakte, T zwei S- und vier I-Kontakte, C drei
I- und drei T-Kontakte. Freie Verbindungen dürfen Stufen umgehen.
Die festen Maßeinteilungen dienen der Konstruktion und Auswertung.
Im Gewebe laufen gewöhnliche synaptische Ereignisse auf einem
Graphen. Kein Exponent oder Prüfkriterium steuert eine Zelle.

Jede der sechs Einzelproben beginnt vom identischen Ruhezustand,
mit einmaligem Eingang bei 1 ms und Ende bei 32 ms. Sämtliche
Gewichte sind eingefroren. Diese Messung prüft keine Plastizität,
kein Gedächtnis und keine Lernverbesserung. Acht Kontakte je Zelle
bedeuten 1792, 2048 bzw. 2560 Kontakte. Bei konstanter Ausdehnung
verändern sich auch Dichte, Ausgangsgrade und Verteilung der
Weglängen. Fester Zielgrad hält diese Größen nicht konstant.

## Messung und Grenzen

Gezählt wird der Empfang bei mindestens einem Spike in T bzw. C pro
Basisreiz. Beide Gruppen müssen jeweils mindestens 36/72 erreichen
und dürfen unter Doppelkonkurrenz höchstens 7/72 Reaktionen mit
mindestens 90 % rekrutierten Zellen zeigen. Das Kriterium ist in
diesem Versuchsbereich wenig selektiv. Zudem haben größere Gruppen
mehr Gelegenheiten für mindestens einen Spike.

| N | Konfigurationen | Empfang C /72 | Empfang T /72 | Basistrennung /36 | Transfer mit qs /36 |
|---:|---:|---:|---:|---:|---:|
| 224 | 4 | 51–58 | 64–70 | 16–22 | 0 |
| 256 | 7 | 54–59 | 58–71 | 19–23 | 0 |
| 320 | 6 | 51–59 | 65–72 | 17–22 | 0–1 |

Die Spannweiten umfassen alle Aufteilungen je Größe. Die
funktionalen Kriterien fordern mindestens 18/36 Basistrennungen und
mindestens 4/36 Übertragungen unter zwei konkurrierenden Nachbarzeichen.
Für beide Richtungen müssen mehr exklusive C-Zellzeitmerkmale
ihre Selektivität bewahren als umkehren. Stille und Gleichstände
scheitern. Die [Definition](../fixed_vision/analysis.py) ist die
gleiche wie im Hauptversuch. Bei N = 320 erreichten sowohl T = 16
als auch T = 77 jeweils 1/36. Gegen T = 32 ergibt das je +2,8
Prozentpunkte mit einem 95-%-Intervall von 0 bis +16,7 Punkten.
Gekreuzter Bootstrap wie in Fixed Vision mit 4000 gemeinsamen
Ziehungen aus je sechs Netz- und sechs Paarindizes. Die Intervalle
sind explorativ. Eine Häufung gleicher Nullen beweist weder
Gleichwertigkeit noch Unmöglichkeit.

Ein weiterer Versuch sollte die Anzahl voneinander unterscheidbarer
T-Codes und die beidseitige Basistrennung als getrennte Ziele
verfolgen. Ein weniger anspruchsvoller Konkurrenzreiz und
zurückgehaltene Zeichenpaare könnten zeigen, ob vor dem
Zusammenbruch des Transfers überhaupt eine regionale
Austauschbeziehung identifizierbar ist.

## Wiederholung

Die 612 Sitzungen mit 3672 Einzelproben liefen ohne Abbruch.
Ein [vollständiger Replay](results/replay.json) reproduzierte
alle Anfragen, nativen Ausgaben, Graphen und Zeitmasken. Darin
enthalten sind die gesondert nachgerechneten Projektionen als
Eingangsprüfung. Die 612 Simulationsprozesse benötigten summiert
8,07 CPU-Sekunden bei höchstens 50588 KiB RSS je Prozess.
Die vorgelagerte Neuberechnung der 36 Eingangsfälle zählt separat.

Ab `NERVA_Modell/research` mit der Python-Umgebung aus LR-0074.
Die Kurzprüfung berechnet die Vorhersagen und Auswertung erneut.
Die vollständige Variante benötigt keine laufende VM.

```bash
PYTHON=python3 bash relay_scaling/verify.sh --quick
PYTHON=python3 WORKERS=6 bash relay_scaling/verify.sh
```

[Manifest](results/manifest.json.gz), [Sitzungsdaten](results/runs.csv.gz),
[Zeitmasken](results/windows.csv.gz) und [Ressourcen](results/costs.csv.gz)
liegen im Repository. Die Masken verwenden je Gruppe die Bitposition
Gruppengröße · Zeitbin + lokaler Zellindex für acht 4-ms-Bins.
Die unveröffentlichten Rohoutputs liegen im lokalen Labor unter
`FixedVision-01/scale/raw`. Für einen neuen Rohordner und eigene
Auswertung genügen nach dem Build
`python3 -m relay_scaling.study NEUER_ORDNER` und
`python3 -m relay_scaling.analyze NEUER_ORDNER NEUE_TABELLEN`.
