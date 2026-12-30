# Wann die Vorhersage eine falsche Bewegung verhindert

Bei leerer Zielposition schweigen mit der zusätzlichen Region alle
**1.728 von 1.728** Motorantworten. Die ursprüngliche Schaltung
bleibt 1.105 Mal still. Mit besetztem Ziel treffen beide 1.724 von
1.728 Mal. Der Unterschied lässt sich im selben gelernten Zustand
durch die Ankunftszeit der Hemmung ein- und ausschalten.

[Vorabfestlegung][plan] · [Schaltung][reg] · [Prüfung](regulation_confirmation.py) ·
[Einzelmessungen](results/veto.json.gz) · [Auswertung](results/veto-estimates.json.gz) ·
[Nachrechnung](audit_regulation.py) · [Lokales Modell](README.md)

Der [getrennte Vergleich mit RGB-Eingaben](regulation_reload.md)
prüft die Vorhersage auch mit der gelernten Vorstufe und erneuter
Ausführung aus dem gespeicherten Stand.

![Kombinierte Bewegung und Ruhe bei gezielten Eingriffen](../sensory_organization/figures/regulation.svg)

## Was in einem Fall gelingen muss

Die 36 weiteren Starts 30600 bis 30635 laufen in 15 Bedingungen mit
beiden Bedeutungen der Fragebilder. Pro Bedeutung übt das Netz
96 Mal an einzelnen Zeichen in drei Ansichten. Die Prüfung umfasst
sechs Paare in drei anderen Ansichten. Ein vollständiger Fall
verlangt acht richtige Entscheidungen zwischen zwei nacheinander
gezeigten Zeichen und
16 passende Reaktionen auf die einzeln gezeigten Zeichen des Paares.
Bei leerem Ziel ist jeder Motorimpuls ein Fehler. Wiederholungen
derselben Einzelzeichen zählen in mehreren Paaren. Die Auswertung
behandelt deshalb jeden Start als eine Einheit.

| Schaltung oder Eingriff | Zwei Zeichen richtig / 648 | Leeres Ziel still / 1.728 | Ziel besetzt, richtig / 1.728 | Alle 24 richtig / 648 | Alle 24 inneren Muster exakt / 648 |
|---|---:|---:|---:|---:|---:|
| Kleinere Ausgangsschaltung | 629 | 1.105 | 1.724 | 153 | 93 |
| Kleinere Schaltung neu eingestellt | 615 | 1.696 | 1.708 | 559 | 424 |
| Mit Vorhersage | 645 | 1.728 | 1.724 | **645** | **648** |
| Hemmung 1 µs früher | 645 | 1.728 | 1.724 | 645 | 648 |
| Hemmung 1 µs später | 629 | 1.105 | 1.724 | 153 | 93 |
| Hemmung auf der eigenen Seite | 0 | 1.105 | 0 | 0 | 0 |
| Hemmstärke 0,15 statt 1,2 | 645 | 1.728 | 1.724 | 645 | 642 |
| Mit Vorhersage, ohne gegenseitige Hemmung am Bildausgang | 645 | 1.728 | 1.724 | 645 | 648 |
| Einheitliche Vorhersageschwelle | 645 | 1.728 | 1.724 | 645 | 648 |
| Neue Einstellung mit Vorhersage kombiniert | 630 | 1.728 | 1.708 | 615 | 530 |
| Nur mittlere Auswahlschwelle auf 1,12 erhöht | 574 | 1.712 | 1.667 | 530 | 359 |

Beim Start 30609 führt das x im Fettdruck zu einem Gleichstand.
Das innere Feld enthält die richtigen 24 Elektroden. Die vier
Motorgruppen geben jedoch `[3, 1, 3, 2]` Stimmen ab. Ausgang 0 wäre
richtig. Alle drei Paare mit diesem x verfehlen die Vorgabe. Die
übrigen 35 Starts bestehen jeweils alle 18 Fälle. Für die Zeichen
h, r und y ohne geübte Bewegung werden 324 von 324 Paaren intern
korrekt weitergegeben. Auch 108 von 108 Paaren zufälliger Muster
werden exakt übertragen. Das misst die Weitergabe nach einer
gelernten Positionsregel. Es gibt für diese Muster keine geprüfte
inhaltliche Bedeutung.

## Drei vorab festgelegte Vergleiche

| Kontrolle | Gewinn in Prozentpunkten | Intervall mit 98,33 % Abdeckung | Mehr als fünf Punkte Gewinn | Einseitige Binomialsumme |
|---|---:|---:|---:|---:|
| Gleiche Größe, Ausgangshemmung aus | +75,93 | +63,89 bis +87,04 | 36/36 | 1,46 × 10⁻¹¹ |
| Kleinere Schaltung neu eingestellt | +13,27 | +6,02 bis +22,38 | 15/36 | 0,879 |
| Gleiche Größe, Hemmung 50 µs später | +75,93 | +63,89 bis +87,04 | 36/36 | 1,46 × 10⁻¹¹ |

Die zusätzlichen 35 Zellen und 4.256 Kontakte helfen gegenüber
den beiden gleich großen Kontrollen nach beiden festgelegten
Kriterien. Gegen die kleinere, neu eingestellte Schaltung reicht
der mittlere Gewinn für das Intervallkriterium. Das zweite Kriterium
wird verfehlt. Bei 21 Starts ist der Bewegungswert gleich, bei
15 besser und bei keinem schlechter. Bereits 20 Starts der
kleineren Schaltung erreichen das Maximum. Die Angaben beruhen
auf 99.999 Ziehungen ganzer Starts und dem gemeinsamen Grenzwert
0,05 / 3 für die drei Binomialsummen.

## Wo das Signal entsteht

Während der Übung erregen Abzweige der Auswahlzellen die neue
Region. Der gemeinsame motorische Vorimpuls unterdrückt dort die
vorzeitige Aktivierung. Die neue Region besitzt keine Kontakte zu
den Demonstrationszellen. Die erlernten Impulse auf das Fragebild
können im Test bereits bei 7.301 µs eintreffen. Zwei hemmende Zellen
vergleichen die Aktivitäten bei 7.351 µs. Die Hemmung kann damit die
jeweils andere Seite bei 7.401 µs erreichen, zeitgleich mit dem
Signal für die Anwesenheit des Bildes.

Die beiden Vergleichszellen wählen bei 5.184 von 5.184 Versuchen
mit zwei Zeichen und bei 3.456 von 3.456 mit einem Zeichen die
angeforderte Seite. Über alle 72 Kombinationen aus Start und
Bedeutung stimmen die Trainingsspuren und Gewichte mit den
gleich großen Kontrollen ohne Ausgangshemmung, mit anderer
Richtung, schwächerem Ausgang und veränderter Laufzeit überein.
Eine Mikrosekunde früher bleiben alle Prüfspuren gleich. Kommt
die Hemmung eine Mikrosekunde später, kehren alle Prüfspuren der
ursprünglichen 640 Zellen zurück. Dasselbe passiert, wenn das
Lernen der Zusatzregion, ihre erregenden Lehrabzweige oder ihre
Ausgangshemmung ausfallen.

Die unabhängige Rechnung prüft 88.530.785 protokollierte Impulse,
43.407.072 Gewichtsänderungen und 12.386.304 Endgewichte der
1.080 Simulationen. Sie berechnet auch sämtliche Ergebnisse der
Hauptvergleiche erneut. Die Elektroden stammen aus den früheren
Aufnahmen. Die neuen Starts erweitern die Menge der geprüften
Netze. Der Bildbestand bleibt klein.

Die Eingriffe erfolgen in der vorhandenen Simulation mit ihren
festen Verzögerungen. Die scharfe Grenze zwischen 7.401 und
7.402 µs hängt an der Auslösung eines Spikes. Diese Genauigkeit
ist eine Eigenschaft des Versuchsaufbaus. Das Experiment liefert
keine Aussage über die Toleranz gegenüber schwankenden Bildzeiten.

## Wiederholen

Im Verzeichnis `research` mit NumPy laufen die Prüfungen wie folgt.

~~~sh
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/veto
python3 -B -m sensory_model.regulation_confirmation "$p.json.gz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_regulation "$p.json.gz" "$p-estimates.json.gz"
~~~

Mit dem [nativen Stand][native] lässt sich die gesamte Messung in
einem neuen Verzeichnis wiederholen. Die Vorserien verwenden
`sensory_model.omission` und `sensory_model.regulation`. Die
[Abbildung](../sensory_organization/regulation_figure.py) entsteht
mit `python3 -B -m sensory_organization.regulation_figure` und Matplotlib.

~~~sh
d=$(mktemp -d)
python3 -B -m sensory_model.regulation_confirmation "$d/data.json.gz" \
    --estimates "$d/totals.json.gz" --binary target/release/examples/sensory_organization \
    --folder "$d/cases" --jobs 8
~~~

[plan]: https://github.com/SirGator/NERVA_Modell/blob/792d75a504f755310761b6ca2a605929c2babc61/research/sensory_model/REGULATION_PLAN.md
[native]: https://github.com/SirGator/NERVA_Modell/tree/6dc6c9e186b3a056d28fe1d6c81faa91e3bf1686/research/examples/sensory_organization
[reg]: ../examples/sensory_organization/timed_visual/regulator.rs
