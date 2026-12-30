# Was nach Speichern und Laden erhalten bleibt

Auf 24 weiteren Starts stimmt das geladene Modell in **34.704 von
34.704 Prüfungen** mit der durchgehenden Referenz überein. Beide
Verfahren lösen **429 von 432 Zeichenpaaren** in sämtlichen verlangten
Varianten. Wenn die angeforderte Position leer ist, schweigen die
Motorzellen nur in **795 von 1.152 Fällen**.

[Vorabfestlegung][plan] · [Lokales Modell](README.md) ·
[Versuch](validation.py) · [Einzelwerte](results/reloaded.json.gz) ·
[Auswertung](results/reloaded-estimates.json.gz) · [Nachrechnung](audit_validation.py)

## Wie die zwei Verfahren verglichen wurden

Die eine Schaltung übt und prüft direkt mit den ruhigen
Referenzelektroden. Die andere erhält die vorzeichenbehafteten
RGB-Änderungen. Sie sieht je Ansicht ein bewegtes h zur Eingewöhnung.
Aus drei ruhigen Trainingsansichten folgen 96 Einzelübungen für die
Auswahl und die Bewegung. Nach dem Speichern startet jede Stufe für
die Prüfung in einem neuen Prozess. Das erste Netz vermittelt der
zweiten Stufe ausschließlich die aktiven Elektroden. Die Bildzeiten
stammen aus den Eingaben.

In der Prüfung erscheinen die beiden Zeichen nacheinander.
Frage, erstes und zweites Bild sind um (+1, −1),
(−1, 0) und (0, +1) Pixel versetzt. Jedes Bild kann zusätzlich einen
bewegten Cursor enthalten. Die beiden Verfahren stimmen in allen
Motorstimmen, der daraus gelesenen Entscheidung und den vollständigen
inneren Elektrodenmustern überein. Geprüft wurden genau diese Größen.
Da der Vergleich zugleich den Eingang und den Speicherweg ändert,
prüfen [zusätzliche Tests][tests] das Fortsetzen der Auswahl
separat mit identischen Eingaben.

## Was die Übereinstimmung über die Aufgabe aussagt

| Ansicht | Vollständige Paare / 144 | Bewegung richtig / 9.216 | Intern exakt / 9.216 | r und y vollständig / 24 | Ziel besetzt, richtig / 384 | Ziel leer, still / 384 |
|---|---:|---:|---:|---:|---:|---:|
| Zweifacher Zoom | 144 | 9.216 | 9.168 | 22 | 384 | 308 |
| Schrift und Zoom | 144 | 9.216 | 9.216 | 24 | 384 | 337 |
| Fettdruck | 141 | 9.120 | 9.096 | 22 | 380 | 150 |
| Gesamt | 429 | 27.552 | 27.480 | 68 | 1.148 | 795 |

Ein Paar verlangt alle 64 Kombinationen von Bewegungszuständen
des Cursors, Reihenfolgen, Fragen und Bedeutungen. 23 Starts lösen
alle 18 Paare. Ein Start löst 15. Die 64 Varianten je Paar sind
abhängig und nutzen durch die Vorstufe oft dieselben Elektroden.
Die neuen Netzstarts verwenden denselben kleinen Bildbestand.

Die zusätzlichen Zeichen r und y wurden in keinem der beiden Netze
geübt. Ihre **Auswahl** gelingt in 4.560 von 4.608 Einzelfällen und
in allen Varianten bei 68 von 72 Kombinationen aus Start und Ansicht.
Obwohl für diese Zeichen keine Bewegung geübt wurde, liefert das
Netz in 2.400 Fällen einen eindeutigen Motorentscheid. Für diese
Aktionen gibt es kein richtiges Ziel. Korrekte Weitergabe allein
bedeutet keine Erkennung der eigenen Unsicherheit.

Bei Einzelzeichen unterscheidet der Vergleich eine besetzte und eine
unbesetzte Zielposition. Im zweiten Fall ist das Zeichen an der jeweils
anderen Stelle weiterhin sichtbar. Besonders im Fettdruck führt das
häufig zu einer Bewegung. Bei ganz leeren Eingaben bleiben alle 144
Netze still. Die nachfolgenden Eingriffe müssen daher sowohl eine
richtige Bewegung als auch das Unterlassen einer falschen Bewegung
auf denselben Zeichen prüfen.

## Prüfung und Wiederholung

Die Nachrechnung rekonstruiert 10.305.636 Impulse und 4.004.712
Gewichtsänderungen der durchgehenden Referenzen und vergleicht die
Ausgaben jedes erneut geladenen Modells mit den Referenzspuren.
Die Archive enthalten diese Impulse der Referenz, die Ausgaben der
geladenen Modelle und Prüfsummen der Eingaben. Sie enthalten keine
gespeicherten ausführbaren Modellstände. Aus `research` mit NumPy
lassen sich alle Summen und die native Referenz nachprüfen.

~~~sh
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results
python3 -B -m sensory_model.validation "$p/reloaded.json.gz" --estimates "$p/reloaded-estimates.json.gz"
python3 -B -m sensory_model.audit_validation "$p/reloaded.json.gz" "$p/reloaded-estimates.json.gz"
~~~

Für eine Neuaufnahme mit dem [verwendeten nativen Stand][native]
ein eigenes Verzeichnis verwenden. Bei sechs parallelen Prozessen
benötigte die Simulation 256 Sekunden auf dem Versuchsrechner.

~~~sh
d=$(mktemp -d)
python3 -B -m sensory_model.validation "$d/data.json.gz" --estimates "$d/totals.json.gz" \
  --binary target/release/examples/sensory_organization --folder "$d/cases" --jobs 6
~~~

[plan]: https://github.com/SirGator/NERVA_Modell/blob/38eb0810f29f34bdf5e889acca2ae1a95d11d03d/research/sensory_model/PLAN.md
[tests]: ../examples/sensory_organization/timed_visual/tests.rs
[native]: https://github.com/SirGator/NERVA_Modell/tree/e9f410ccba06a58912becf7236687ebf8c32a097/research/examples/sensory_organization
