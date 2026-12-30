# Früheres Lernen hilft nach Gegenübungen, ein frisches Netz ist schneller

Die frühere Erfahrung mit einer inzwischen verlorenen Zuordnung
macht bei der Rückkehr einen messbaren Unterschied. Verglichen
mit derselben Folge von 192 Gegenübungen ohne diese Vorerfahrung
gewinnt das Modell im Zeitmittel **7,03 Prozentpunkte bei der
Positionsregel** und **6,62 Punkte bei der Motorik**. Ein frisch
initialisiertes Netz liegt seinerseits um 6,74 und 8,91 Punkte
vor dem zurücklernenden Modell.

[Vorab veröffentlichter Plan][plan] · [Versuchsablauf](reacquisition.py) ·
[Vergleiche](reacquisition_confirmation.py) · [Archiv](results/visual-savings.json.gz) ·
[Auswertung](results/visual-savings-estimates.json.gz) · [Nachrechnung](audit_reacquisition_confirmation.py)

![Rückkehr zur ersten Zuordnung nach Gegenübungen im Vergleich mit frischen Netzen](../sensory_organization/figures/reacquisition.svg)

## Was als Verlust zählt

24 neue Starts von 30780 bis 30803 lernen in zwei getrennten
Bedeutungen zunächst mit einzelnen Zeichen. Nach 96 Übungen
wechseln entweder die beiden Fragen ihre Bedeutung oder die
Bewegungsziele tauschen innerhalb der Paare i/m und c/x. Auf
192 Gegenübungen folgen 192 weitere Übungen in der ursprünglichen
Zuordnung. Die Tests zwischen den Übungen laufen auf Kopien.
Keine Testantwort ändert den folgenden Lernverlauf.

Ein Fall umfasst 24 geforderte Bewegungen und Ruheentscheidungen
für ein Zeichenpaar in einer neuen Ansicht. Für die Hauptvergleiche
muss der Fall nach der ersten Übung gelingen. Unmittelbar vor
der Rückkehr müssen das Netz und beide vortrainierten Kontrollen
den Fall nach der neuen Zuordnung lösen. Zugleich muss die
ursprüngliche Zuordnung in allen Vergleichsgruppen scheitern.
Für die Auswahl zählen keine Ergebnisse während der Rückkehr.

- Bei der Positionsregel erfüllen 420 von 432 Fällen diese Bedingungen.
  21 Starts tragen 18 Fälle bei, zwei weitere 15 und einer zwölf.
- Bei der Motorik bleiben 384 von 432 Fällen. Zehn Starts tragen
  18 Fälle bei, zwölf weitere 15 und zwei je zwölf.

Jeder Start erhält dasselbe Gewicht. Das Zeitmittel integriert
den Anteil vollständiger Fälle über neun Messungen im Abstand
von 24 Übungen. Die beiden Endpunkte zählen jeweils zur Hälfte.

## Vergleich der Lernverläufe

Die erste Kontrolle erhält ausschließlich die gleichen 192
Gegenübungen. Die zweite übt die Gegenzuordnung durchgehend für
288 Folgen. Damit entspricht ihre gesamte Übungsdauer der des
Wechselverlaufs. Die dritte beginnt ohne jede Übung mit denselben
Anfangsgewichten. Alle vier Netze erhalten ab der Rückkehr die
exakt gleichen 192 Übungen in identischer Reihenfolge.

| Gewechselte Zuordnung | Kontrolle | Rückkehr | Kontrolle im Zeitmittel | Unterschied in Punkten | Intervall von 99,17 % | Starts über +2 Punkten |
|---|---|---:|---:|---:|---:|---:|
| Position | 192 Gegenübungen | 50,01 % | 42,98 % | +7,03 | +5,58 bis +8,40 | 23/24 |
| Position | 288 Gegenübungen | 50,01 % | 43,11 % | +6,90 | +5,52 bis +8,12 | 23/24 |
| Position | Frisch | 50,01 % | 56,74 % | −6,74 | −8,72 bis −4,72 | 0/24 |
| Bewegung | 192 Gegenübungen | 47,55 % | 40,93 % | +6,62 | +5,15 bis +8,19 | 24/24 |
| Bewegung | 288 Gegenübungen | 47,55 % | 40,70 % | +6,85 | +5,35 bis +8,48 | 24/24 |
| Bewegung | Frisch | 47,55 % | 56,46 % | −8,91 | −12,15 bis −5,57 | 2/24 |

Die vier Vergleiche mit Gegenübungen erfüllen beide
[vorab festgelegten Kriterien][plan]. Die Intervalle aus
99.999 Ziehungen ganzer Starts liegen vollständig über zwei
Punkten. Die einseitigen Binomialsummen betragen 1,49 × 10⁻⁶
bei der Position und 5,96 × 10⁻⁸ bei der Bewegung. Gegenüber
frischen Netzen wird keines der beiden Kriterien erreicht.

Der deutlichste Abstand zeigt sich nach 96 Übungen. Bei der
Positionsregel liegen die Rückkehr und die kurze Kontrolle dann
bei 67,66 % und 31,81 %, bei der Motorik bei 62,41 % und 32,59 %.
Das frische Netz hat zu diesem Zeitpunkt in beiden ausgewählten
Teilmengen 100 % erreicht. Am Ende lösen Rückkehr und kurze
Kontrolle beim Motorwechsel jeweils 95,83 %. Die Endmessung
allein würde diesen Unterschied im Verlauf verbergen.

## Innere Auswahl und Bewegung getrennt betrachten

Nachstehend zählen alle 432 Fälle, auch wenn sie die
Auswahlbedingungen für die Hauptvergleiche verfehlen. Die
Zeitangaben beziehen sich auf die Anzahl der neuen Übungen.
Die letzte Spalte zählt Starts mit mindestens 15 von 18 Fällen
an zwei aufeinanderfolgenden Messpunkten.

| Bisherige Übung | 0 | 72 | 96 | 120 | 144 | 168 | 192 | Kriterium erreicht / 24 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Frisch | 0 | 33 | 429 | 423 | 423 | 417 | 423 | 24 |
| Durchgehend ursprünglich | 423 | 423 | 429 | 423 | 423 | 417 | 423 | 24 |
| Wechsel der Position | 0 | 24 | 289 | 361 | 404 | 408 | 423 | 23 |
| Nur Gegenposition, 192 | 0 | 0 | 132 | 322 | 397 | 394 | 418 | 20 |
| Nur Gegenposition, 288 | 0 | 0 | 138 | 322 | 397 | 394 | 415 | 20 |
| Wechsel der Bewegung | 0 | 25 | 234 | 304 | 375 | 384 | 396 | 24 |
| Nur Gegenbewegung, 192 | 0 | 1 | 123 | 262 | 343 | 366 | 393 | 22 |
| Nur Gegenbewegung, 288 | 0 | 1 | 122 | 256 | 343 | 366 | 393 | 22 |

Beim Wechsel der Bewegung scheitern zu Beginn der Rückkehr
alle ursprünglichen Fälle. **Die innere Auswahl bleibt dabei
in allen 432 Fällen exakt.** Auch die Übertragung der Auswahl
auf h, r und y bleibt bei allen neun Messungen in sämtlichen
216 Fällen erhalten. Beim Positionswechsel fällt die
ursprüngliche Übertragung dagegen auf null. 209 der 216 Fälle
gelingen jetzt nach der Gegenregel. Nach der Rückkehr gelingen
212 nach der ursprünglichen Regel.

Die Erfahrung vor den Gegenübungen wirkt also noch auf spätere
Lernschritte. Ob eine bestimmte Verbindung die alte Zuordnung
bewahrt, lässt sich an diesen Kurven allein nicht ablesen. Ein
frisches Netz hat zudem keine konkurrierende Zuordnung zu
überwinden. Die [Wiederherstellung ohne Übung](retention.md)
prüft eine andere Frage. Aus langsamer Rückkehr allein folgt
keine Zerstörung einer erlernten Beziehung.

## Nachrechnung

Die unabhängige Rechnung prüft 384 Simulationen, 3.696
Messreihen, 741.552 Episoden, 163.977.808 protokollierte
Impulse, 77.414.400 plastische Änderungen, 45.416.448
Gewichtswerte und 161.280 Begrenzungsschritte.
Die [Vorserie](results/visual-relearn-estimates.json.gz)
verwendet vier andere Starts.

~~~sh
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/visual-savings
python3 -B -m sensory_model.reacquisition_confirmation "$p.json.gz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_reacquisition_confirmation "$p.json.gz" "$p-estimates.json.gz"
python3 -B -m sensory_organization.reacquisition_figure
~~~

Eine Wiederholung mit dem [verwendeten Rust-Stand][native] ist möglich.

~~~sh
d=$(mktemp -d)
python3 -B -m sensory_model.reacquisition_confirmation "$d/data.json.gz" --estimates "$d/totals.json.gz" \
    --binary target/release/examples/sensory_organization --folder "$d/cases" --jobs 4
~~~

[plan]: https://github.com/SirGator/NERVA_Modell/blob/2c077051bf813c5237ea841377e109e3834add67/research/sensory_model/REACQUISITION_PLAN.md
[native]: https://github.com/SirGator/NERVA_Modell/tree/d093aafe20a84aadac6411f367949d95a95d4bed/research/examples/sensory_organization
