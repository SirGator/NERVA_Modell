# Zwei Abrufhilfen am selben gespeicherten Modell vergleichen

Im Modus `recall` kann man jede Bildfolge an drei Kopien
desselben Lernstands prüfen. Die erste zeigt das gewöhnliche
Ergebnis. Auf der zweiten liegen die Schwellen der
Vorhersagezellen um 0,55 höher. Auf der dritten begrenzt
`--question-cap 1.3` die Gewichtssumme an jeder Frageelektrode.
Die beiden Eingriffe erfolgen getrennt und erfordern keine
weitere Übung.

## Gegenprobe mit zwei entgegengesetzten Vorgeschichten

Nach dem [Build](README.md#direkt-ausprobieren) im Verzeichnis
`research` ausführen. Die Befehle verwenden bewegte RGB-Bilder
und die örtliche Vorhersage. Sie üben zunächst w und g, danach
einmal u und f, im zweiten Lauf f und u.

~~~sh
for pair in uf fu
do
    python3 -B -S -m sensory_model recall --seed 31580 --motion 111 \
        --regional --questions "$pair" --question-cap 1.3
done
~~~

`comparisons` zeigt die [Schwellenprobe](thresholds.md),
`cap_comparisons` die [Gewichtsbegrenzung](question_recall.md).
In `overlap` ist jeder Fall genau einer Gruppe zugeordnet.
Beide Vorgeschichten müssen die jeweilige erste Regel nach
96 Übungen beherrschen, nach insgesamt 288 Übungen daran
scheitern und sie mit dem jeweiligen Eingriff wieder zeigen.

| Feld in `overlap` | Bedeutung | u, f | f, u |
|---|---|---:|---:|
| `shift_only.correct` | Rückkehr nur mit erhöhter Schwelle | 6 | 6 |
| `cap_only.correct` | Rückkehr nur mit begrenzten Gewichten | 0 | 0 |
| `shared.correct` | Jeder der beiden Eingriffe hilft einzeln | 6 | 0 |
| `neither.correct` | Beide Proben verfehlen die Rückkehrbedingung | 6 | 12 |

Bei u und f liegen die sechs gemeinsamen Erfolge in `joint`.
Die vollständige innere Auswahl gelingt in diesen sechs Fällen
nur mit der Gewichtsgrenze. Das sieht man an
`overlap.cap_only.by_view.joint.internal`. Die sechs Erfolge
mit der Schwelle allein liegen in `bold`. Die zweite Zuordnung
verändert diese Verteilung. Für die [Prüfung auf 24 Starts](PATHS_PLAN.md)
sind daher beide Zuordnungen festgelegt.
Die [Ergebnisse aller 24 Starts](question_paths.md) zeigen auch
Fälle, in denen ausschließlich die Gewichtsgrenze hilft.

`shared` bedeutet hier, dass zwei getrennte Kopien die alte
Regel wieder zeigen. Ob die neue Regel zugleich erhalten
bleibt, misst `both` für jede Probe einzeln. Für die ungeübten
Zeichen h, r und y zeigt `transfer` die Auswahl der richtigen
Elektroden. Dafür zählt die Gegenprobe neun Paare pro Durchgang.

## Ein eigenes gespeichertes Modell

Bei einer Bildfolge mit den [gespeicherten Lernständen](thresholds.md#ein-einzelnes-bild-an-den-gespeicherten-ständen-prüfen)
kann man den normalen Abruf mit der Gewichtsbegrenzung vergleichen.

~~~sh
python3 -B -S -m sensory_model predict "$p/later-0" --input "$p/image.json" \
    --question-cap 1.3
~~~

Die normale Antwort bleibt in der obersten Ebene der Ausgabe.
`probe.answer` enthält die Antwort der Messkopie.
`probe.step` nennt den Stand der Übungen, `probe.cells` die Zahl
der geprüften Quellen und `probe.limited` die Zahl der Quellen
über der Grenze. `probe.changed` zählt alle geänderten Kontakte,
`probe.removed` die insgesamt abgezogene Gewichtssumme. Bei
`--question-cap 64` bleiben im gezeigten Modell alle Gewichte
unverändert. Diese Kontrollmessung muss sämtliche Impulse
wiederholen.

Die Schaltung braucht eine lernende Auswahl und Vorhersage.
Bei den gespeicherten Schaltungen teilen sich 32 Kontakte zur
Auswahl und 32 zur Vorhersage eine Grenze pro Quelle. Der
Simulator erhält einen Sockel je Kontakt und verkleinert den
darüber liegenden Anteil im selben Verhältnis. Motor- und
Zeitgewichte bleiben unverändert. `predict` prüft je Aufruf
einen Eingriff auf einem Modell ohne `--selective`. Der
Befehl schreibt keinen Modellstand.

[Prüfung der Gewichte](question_cap.py) · [RGB-Vergleich](recall_demo.py) ·
[Tests mit gespeicherten Modellen](test_question_cap.py)
