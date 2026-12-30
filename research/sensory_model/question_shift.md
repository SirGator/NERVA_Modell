# Wie viel der alten Regel wird wieder abrufbar?

Bei großer Zielgrenze scheitern in der offenen Suche nach
dem Weiterlernen alle 108 alten Fälle. Wenn wir die Schwellen
der Vorhersagezellen auf einer Kopie um 0,55 anheben,
gelingen **33 Fälle** wieder. **18 davon** bestehen auch
die Gegenprobe mit entgegengesetzter erster Übung. Sämtliche
20.192 Verbindungsgewichte jeder Kopie stimmen mit dem eigenen
Original überein.

[Am gespeicherten Modell ausprobieren](thresholds.md) ·
[Versuch](question_shift.py) · [Archiv](results/question-shift.jsonl.xz) ·
[Fallmasken](results/question-shift-estimates.json.gz) · [Nachrechnung](audit_question_shift.py) ·
[Plan für neue Starts](SHIFT_PLAN.md) · [Ergebnisse auf 24 neuen Starts](question_shift_confirmation.md)

![Wieder abgerufene alte Fälle bei einfacher Prüfung und bei entgegengesetzter Vorgeschichte](../sensory_organization/figures/question-shift.svg)

## Warum zwei Vorgeschichten wichtig sind

Ein einzelnes Netz könnte die alte Antwort nach einer
Schwellenänderung zufällig bevorzugen. Wir nehmen deshalb
zwei Netze mit gleichem Start, die anfangs für dieselbe Frage
entgegengesetzte Bildpositionen wählen lernen. Die ersten
96 Übungen mit w und g enthalten dieselben Bilder. Nur das
Bewegungsbeispiel unterscheidet sich. Bei den anschließenden
192 Übungen mit u und f sind auch die gezeigten Bewegungen
identisch. Nach dem Weiterlernen bleiben alle Gewichte fest.

Wir zählen eine Rückkehr mit Gegenprobe nur dann, wenn
beide Netze anfangs ihre jeweilige Regel beherrscht haben,
nach dem Weiterlernen beide daran scheitern und auf den
veränderten Kopien beide die eigene Regel wieder zeigen.
Ein Fall verlangt richtige Bewegungen und Stille bei leeren
Positionen für beide Bedeutungen und beide Reihenfolgen eines
Zeichenpaars. Wir tauschen u und f in einem zweiten Durchgang.
Bei sechs Paaren, drei Ansichten, zwei Zuordnungen und drei
Starts ergeben sich 108 Fälle je Bedingung.

## Drei verschiedene Gewichtsgrenzen beim Lernen

Die Schwellen verändern sich nur auf einer Kopie beim Test.
Die Zahl der Eingriffe und die verwendeten Bereiche stammen
aus der offenen Suche. Jede Einstellung verschiebt alle
32 Zellen der jeweiligen Region gleich stark. Die Messung
mit zweimal null muss sämtliche Impulse der unveränderten
Schaltung wiederholen.

| Lernbedingung | Gewichtssumme | Geprüfte Einstellungen | Beide anfangs richtig | Später beide gescheitert | Höchste einfache Rückkehr | Höchste Rückkehr mit Gegenprobe |
|---|---:|---:|---:|---:|---:|---:|
| Große Zielgrenze | 166,4 | 25 | 108 | 108 | 36 | 18 |
| Kleine Zielgrenze | 66,4 | 20 | 108 | 78 | 30 | 0 |
| Grenze je Quelle | 166,4 | 25 | 108 | 30 | 0 | 0 |

Nur zwei der 70 Einstellungen bringen die alte Regel bei der
strengen Prüfung zurück. Bei beiden steigt die Schwelle der
Vorhersage um 0,55. Bei unveränderter Auswahlschwelle gelingt
die Rückkehr in 18 Fällen, bei einer zusätzlichen Erhöhung um
0,40 in zwölf. Gerade die zweite Einstellung liefert mit 36
die meisten einfachen Rückkehrfälle. Sie gewinnt nach der
Gegenprobe weniger Fälle als die erste.

Bei kleiner Zielgrenze bringt eine Erhöhung um 0,03 an der
Auswahl und 0,12 an der Vorhersage 30 alte Fälle in der
ersten Vorgeschichte zurück. Gleichzeitig gehen neun alte
Fälle verloren. Keiner der 30 neuen Erfolge erfüllt die
Anforderungen der Gegenprobe. Die Gewichtsgrenzen und die
durchsuchten Schwellenbereiche unterscheiden sich. Diese
Suche kann keine Rangfolge aller Schaltungen begründen.

## Erhöhung um 0,55 nur in der Vorhersage

| Netzstart | Alte Fälle | Einfache Rückkehr | Mit Gegenprobe |
|---|---:|---:|---:|
| 31300 | 36 | 6 | 6 |
| 31301 | 36 | 18 | 12 |
| 31302 | 36 | 9 | 0 |
| **Gesamt** | **108** | **33** | **18** |

Bei jeder Zuordnung von u und f kehren neun Fälle mit
Gegenprobe zurück. Alle 18 liegen in der Ansicht `bold`.
In `joint` gelingen neun einfache Rückkehrfälle und in
`zoom2` keiner. Nach der anderen [Messung mit einer Begrenzung
der Gewichte](question_recall.md) lagen die strengen Erfolge
auf anderen Starts nur in `joint`. Der spätere
[direkte Vergleich](question_paths.md) prüft beide Eingriffe
an denselben Starts und Fällen.

Bei exakter innerer Auswahl bestehen 24 von 108 Fällen die
Gegenprobe. Für die drei Zeichen h, r und y ohne gelernte
Bewegung sind es zwölf von 54. Die ursprüngliche Vorgeschichte
erreicht nach diesem Eingriff in keinem Fall auch die neue
Regel. Die gezeigte Rückkehr liefert einen Hinweis auf noch
abrufbare Information über die erste Übung. Die Suche liefert
keinen Nachweis, dass die übrigen Fälle unwiederbringlich
verloren sind. Die Einstellung wurde hier ausgewählt und
braucht deshalb die gesonderte Prüfung an neuen Starts.

## Nachrechnung

Die zweite Auswertung prüft 72 Netze mit 1.680 zusätzlichen
Abrufkopien, 107.520 Einzelschwellen, 614.184 Folgen und
143.114.013 Impulsen. Sie berechnet die erwarteten Schwellen
mit der Rundung der einzelnen Rechenschritte und leitet die
Antworten aus den tatsächlichen Ereignissen ab.

~~~sh
cd research
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/question-shift
python3 -B -m sensory_model.question_shift "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_question_shift "$p.jsonl.xz" "$p-estimates.json.gz"
python3 -B -m sensory_organization.question_shift_figure
~~~
