# Ein gemeinsamer Impuls bündelt zeitlich verstreute Bilder

Bei unabhängigen Verschiebungen der beiden Zeichen um bis zu
400 µs erhält die neue Zeitregion **alle 426 zuvor gelösten
Fälle**. Dasselbe gelingt bei unabhängigen Abweichungen jeder
einzelnen Elektrode. Die direkte Schaltung löst bei beiden
Störungen keinen der 432 Fälle vollständig. Die Aufgabe bleibt
an die eingeübten Zeitabstände gebunden.

[Vorab veröffentlichter Plan][plan] · [Versuchsablauf](pacing_confirmation.py) ·
[Archiv](results/pulse-held.json.gz) · [Auswertung](results/pulse-held-estimates.json.gz) ·
[Nachrechnung](audit_pacing_confirmation.py)

![Verstreute Impulse einer Folge und vollständige Fälle über alle Starts](../sensory_organization/figures/pacing.svg)

## Was die Schaltung leistet

Die [262 zusätzlichen Zellen][clock] sammeln die Impulse der
128 Elektroden in einem gemeinsamen Zeitfenster. Je ein kurzer
erregender und hemmender Impuls erreicht alle Speicherzellen.
Welche Zellen feuern, hängt davon ab, welche Elektroden kurz zuvor
aktiv waren. Die Zellen geben das erste Bild 600 µs nach dem
Beginn der Frage weiter. Die beiden nächsten Auslesezeitpunkte
liegen 2.400 und 3.600 µs später.

Die Starts 30930 bis 30953 lernen je 96 Folgen in zwei getrennten
Bedeutungen. Auf einem eingefrorenen Stand folgen 156 Prüfungen
pro Zeitverteilung. Bei jeder Prüfung bleibt das erste Fragebild
unverändert. Für die Zeichen werden die Abweichungen gleichförmig
aus den ganzen Zahlen von −400 bis +400 µs gezogen. Die Schaltungen
erhalten für jeden Vergleich dieselben Eingaben.

| Weg zur Auswahl | Pünktlich | Verschiebung je Bild | Streuung je Elektrode |
|---|---:|---:|---:|
| Direkt | 426 | 0 | 0 |
| Speicher mit 420 µs Zeitkonstante | 426 | 1 | 4 |
| Speicher mit 800 µs Zeitkonstante | 426 | **426** | **426** |

Ein Fall umfasst 24 richtige Bewegungen und Ruheentscheidungen
für ein Zeichenpaar in einer neuen Ansicht. Er enthält auch die
Einzelvorlagen mit leerer Gegenposition. Die 432 Fälle teilen sich
Vorlagen. Die statistischen Vergleiche verwenden 24 Netzstarts.

## Ursache und Grenzen

Die 675 Zellen hinter dem Speicher reagieren mit 800 µs bei
**allen 7.488 Folgen je Störung** genau wie bei pünktlichem Eingang.
Verglichen werden Identität und Zeitpunkt jedes Impulses. Auch die
Lernverläufe und alle Endgewichte stimmen nach Berücksichtigung der
festen Verzögerung zwischen allen drei Schaltungen überein. Bei
420 µs erreichen nur 2.648 der verschobenen und keine der verstreuten
Folgen diesen vollständigen zeitlichen Gleichlauf.

Alle 432 inneren Auswahlen sind mit 800 µs exakt. Auch bei den
ungeübten Zeichen h, r und y wird in allen 216 Fällen das gewählte
Muster korrekt weitergeleitet. Die sechs verbliebenen Fehler
liegen hinter der Auswahl. Die Starts 30940 und 30942 liefern
beim einzeln angeforderten x in der Ansicht bold je viermal
Gleichstand. Die Stimmen der vier Motorgruppen sind 2/3/3/1 und
3/3/1/2. Das betrifft jeweils drei Paare mit x.

Die [Vorserie](results/pulse-trial-estimates.json.gz) zeigt die
Grenze der Zeitkorrektur. Bei einer gemeinsamen Verschiebung um
500 µs scheitern alle 72 Fälle. Die feste Folge von Impulsen
lernt hier weder neue Abstände noch die Erkennung eines gestörten
Fragebeginns. Der [Versuch mit mehreren Hemisphären](orienting.md)
untersucht genau diesen Fall. Die Prüfungen beginnen an den Elektroden und verwenden
dieselben aufgenommenen Zeichen wie die vorherigen Untersuchungen.

## Vorab festgelegte Vergleiche

| Störung | Kontrolle | Gewinn in Prozentpunkten | Intervall von 98,75 % |
|---|---|---:|---:|
| Bild | Direkt | +98,61 | +95,83 bis +100 |
| Bild | 420 µs | +98,38 | +95,60 bis +100 |
| Elektrode | Direkt | +98,61 | +95,83 bis +100 |
| Elektrode | 420 µs | +97,69 | +94,44 bis +99,77 |

Alle vier Untergrenzen liegen über 50 Punkten. Bei jedem Vergleich
gewinnen alle 24 Starts mehr als neun Fälle. Die einseitige
Binomialsumme beträgt jeweils 5,96 × 10⁻⁸. Die Intervalle stammen
aus 99.999 Ziehungen ganzer Starts je Vergleich.

## Prüfen und wiederholen

Die zweite Rechnung überprüft in 144 Simulationen 81.360 Episoden,
24.184.708 protokollierte Impulse, 6.635.520 plastische Änderungen,
1.769.472 Endgewichte und 13.824 Begrenzungsschritte.
Der [Nachbau der Zeitregion](clock_replay.py) prüft Impulse und
Sperrzeiten. Die Vorhersage berücksichtigt die Restspannung der
letzten Übung und die Rundung auf 32 Bit. Bei Start 30938 erreicht
eine Zelle genau die Schwelle 0,5. Eine Rechnung mit ungerundeten
Amplituden verfehlt diesen Impuls. Ein [Test](../sensory_organization/test_temporal.py)
sichert den Grenzfall.

In `research` mit NumPy, für die Grafik zusätzlich mit Matplotlib,
lassen sich sämtliche Angaben aus dem Archiv nachrechnen.

~~~sh
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/pulse-held
python3 -B -m sensory_model.pacing_confirmation "$p.json.gz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_pacing_confirmation "$p.json.gz" "$p-estimates.json.gz"
python3 -B -m sensory_organization.pacing_figure
~~~

Eine neue Simulation mit dem [verwendeten Rust-Stand][clock]
schreibt in ein eigenes Verzeichnis.

~~~sh
d=$(mktemp -d)
python3 -B -m sensory_model.pacing_confirmation "$d/data.json.gz" --estimates "$d/totals.json.gz" \
    --binary target/release/examples/sensory_organization --folder "$d/cases" --jobs 3
~~~

[plan]: https://github.com/SirGator/NERVA_Modell/blob/ecdb175e32855fea9f64d3d1ae4dcff837c1d17e/research/sensory_model/PACING_PLAN.md
[clock]: https://github.com/SirGator/NERVA_Modell/blob/21ecbdde830e2ff36d2132f763f92e4244e33e4e/research/examples/sensory_organization/timed_visual/clock.rs
