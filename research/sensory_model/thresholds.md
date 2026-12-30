# Den Abruf am gespeicherten Modell prüfen

Zwei Modelle sehen dasselbe Fragebild w und dieselben beiden
Zeichen i und m. Das erste hat anfangs gelernt, i zu wählen.
Das zweite hat m gelernt. Nach denselben zusätzlichen Übungen
bleiben beide still. Ändert man auf je einer Kopie die Schwellen
der Vorhersage, zeigt jedes wieder die eigene frühere Auswahl.

Dieses Einzelbeispiel stammt aus der [offenen Suche](question_shift.md). Der
[Plan für 24 neue Starts](SHIFT_PLAN.md) verlangt zusätzlich
die Gegenprobe mit vertauschten Fragen, leeren Positionen und
beiden Anordnungen der Zeichen.
Bei der [Prüfung auf diesen 24 Starts](question_shift_confirmation.md)
zeigen beide Vorgeschichten in 225 von 864 Fällen wieder ihre
jeweils eigene Auswahl und Bewegung.

## Vollständige Gegenprobe mit einem Befehl

Im Verzeichnis `research` nach dem [Build](README.md#direkt-ausprobieren)
mit den aufgezeichneten Bildern ausführen.

~~~sh
python3 -B -S -m sensory_model recall --seed 31301 --motion 111 --regional
~~~

Der Befehl bildet vier temporäre Modelle für beide Bedeutungen
und beide Vorgeschichten. Sie lernen zunächst w und g. Die
zwei Vorgeschichten erhalten anschließend jeweils identische
Übungen mit u und f. Das Programm prüft die alten und neuen
Fragen an allen drei neuen Ansichten einschließlich leerer
Positionen und beider Anordnungen. Die Standardeinstellung
verwendet `target` und hebt auf einer Kopie die Schwellen der
Vorhersage um 0,55 an.

Unter `comparisons.returned` erscheinen sechs von 18 alten
Fällen mit Gegenprobe und drei von neun Übertragungen auf
ungeübte Zeichen. Alle liegen hier in `bold`. Die einfache
Rückkehr in der ersten Vorgeschichte umfasst zwölf Fälle.
`comparisons.both` bleibt null. Keiner der sechs strengen
Erfolge erhält gleichzeitig die neue Regel in beiden
Vorgeschichten. Die Ergebnisse für die einzelnen Zustände
stehen unter `histories`. Der [Test](test_recall_demo.py) prüft
auch den Vergleich mit den archivierten Elektrodenmessungen.

Mit `--questions fu` lässt sich die zweite Zuordnung der
[offenen Suche](question_shift.md) wiederholen. Die Option
`--view bold` beschränkt die Auswertung auf eine Ansicht.
Für die unveränderte Kopie `--prediction-shift 0` angeben.
Mit [`--question-cap 1.3`](question_cap.md) lässt sich eine
weitere Kopie am gleichen Lernstand mit einer Gewichtsgrenze
statt der geänderten Schwellen prüfen.

## Ein einzelnes Bild an den gespeicherten Ständen prüfen

Nach dem [Build](README.md#direkt-ausprobieren) im Verzeichnis
`research` ausführen. Für beide Lernverläufe verwenden wir
dieselbe Datei mit 192 zusätzlichen Übungen.

~~~sh
p=$(mktemp -d)
python3 -B -S -m sensory_model sample wim --motion 000 --view bold > "$p/image.json"
python3 -B -S -m sensory_model lessons --questions uf --world 1 \
    --offset 2 --blocks 4 --seed 31301 > "$p/second.json"
for w in 0 1
do
    python3 -B -S -m sensory_model train "$p/before-$w" --world "$w" \
        --question-memory target --view bold --seed 31301
    python3 -B -S -m sensory_model learn "$p/before-$w" "$p/later-$w" --input "$p/second.json"
    python3 -B -S -m sensory_model predict "$p/before-$w" --input "$p/image.json"
    python3 -B -S -m sensory_model predict "$p/later-$w" --input "$p/image.json" \
        --prediction-shift 0.55
done
~~~

| Erste Übungen | Nach 96 Übungen | Nach 288 Übungen | Kopie mit angehobener Schwelle |
|---|---|---|---|
| Welt 0 | Motor 3 für i | still | Motor 3 für i |
| Welt 1 | Motor 1 für m | still | Motor 1 für m |

Auf beiden Kopien kehren die jeweils 24 ursprünglich ausgewählten
Elektroden zurück. Vor dem Eingriff leiten beide Modelle dieselben
sechs Elektroden weiter. Auf der ersten Kopie weicht die Zahl
der Stimmen in einem der vier Motorfelder vom Anfang ab. Die
richtige Bewegung und die richtige Bildauswahl verlangen also
keine vollständige Rückkehr aller früheren Impulse.

## Was wird verändert?

`--question-memory target` setzt bei jeder Übung Grenzen für
die Summe der Eingänge an jeder Auswahl- und Vorhersagezelle.
Zusammen dürfen sie 166,4 erreichen. Das Profil `threshold`
verwendet 66,4 mit denselben Schwellen. Das bisherige Profil
`source` erlaubt je Quellzelle 1,3 über beide Ziele zusammen,
insgesamt ebenfalls 166,4. Die [frühere Untersuchung](question_confirmation.md)
beschreibt den Vergleich der drei Einstellungen.

Die Optionen `--prediction-shift` und `--gate-shift` ändern beim
Abruf die Schwellen aller 32 Vorhersagezellen beziehungsweise
aller 32 Auswahlzellen um den angegebenen Betrag. Sie lassen sich
kombinieren. Ohne diese Angaben bleibt die Ausgabe unverändert.
Mit einer Angabe zeigt die normale Ausgabe das Ergebnis des
gespeicherten Zustands und `probe.answer` die Antwort der Kopie.
`probe.step` nennt die Zahl der vorangegangenen Übungen.
`probe.unchanged_contacts` nennt die Zahl der vom Simulator
verglichenen Verbindungen, hier 20.192. Die angezeigte Änderung
in `probe.shift` ist der im Simulator gespeicherte Wert mit
32 Bit Genauigkeit.

Die Schaltung braucht eine Vorhersageregion und positive
Schwellen nach dem Eingriff. Eine gleichzeitige Veränderung
der Motorverbindungen über `--selective` ist bei dieser Messung
ausgeschlossen. Bei `--prediction-shift 0` müssen sämtliche
Impulse von Original und Kopie gleich sein. Weder der aktuelle
Modellstand noch spätere Übungen erhalten die geänderten Schwellen.

Die Rückkehr in zwei entgegengesetzte Richtungen spricht dafür,
dass die erste Übung weiterhin einen Unterschied macht. Sie
belegt weder einen unveränderten inneren Zustand noch einen
dauerhaften Erhalt beider Regeln. Auch ein erfolgloser
Abrufversuch weist keine Zerstörung einer Regel nach.

[Schwellenprüfung](thresholds.py) · [Test an beiden gespeicherten Modellen](test_thresholds.py) ·
[Native Messkopie](../examples/sensory_organization/timed_visual/thresholds.rs) ·
[Frühere Gegenprobe mit geänderten Gewichten](question_recall.md)
