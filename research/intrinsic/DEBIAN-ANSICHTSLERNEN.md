# Aktive Plastizität und Transfer im Debian-Gast

## Vor der Ausführung festgelegt

Der Versuch beginnt für beide Arme beim fortgesetzten H275-Zustand mit
Takt 36.016. Ein Beobachter mit demselben archivierten NERVA-Rust-Kern
erhält eine begrenzte Erweiterung für zeitliche Zuordnung in visuellen
Feldern. Die alten Vorlagen und Gewichte bleiben erhalten. Die neue
Zuordnung lernt aus zwei benachbarten Bildschirmbildern ohne
Tastendemonstration, Zielzeichen, Fragetext als Datenfeld oder
Erfolgsrückmeldung. Der Versuchsaufbau zeigt nacheinander zwei sichtbare
Fassungen derselben Frage. Die semantische Entsprechung wird damit
durch die Reihenfolge der Darbietung vorgegeben.

Die beiden bekannten H277-Listen dienen als Lernumgebung. Bei jeder
Liste erscheint für beide Rollen zuerst die bekannte Formulierung
„Give the first/last letter …“ und unmittelbar danach die in der
früheren Debian-Messung gescheiterte Form „Take the initial character …“
bzw. „Take the final character …“. Insgesamt entstehen vier Übergänge
und acht Eingabebilder. Die Bilder beider Arme sind bytegleich und in
derselben Reihenfolge. Ein Arm aktualisiert die neue Zuordnung, der
andere beobachtet sie mit deaktivierter Plastizität. In dieser Phase
werden keine neuronalen Tasten an den Gast gesendet.

Eine Zuordnung darf entstehen, wenn genau ein aus dem vorhandenen
Beobachter abgeleitetes Bildfeld sein Muster ändert, seine direkte
Übereinstimmung verliert und die übrigen Felder sowohl optisch als
auch in ihren direkten Kandidaten gleich bleiben. Zwei unabhängige
Übergänge auf den zwei Listen müssen dasselbe Ursprungssignal
bestätigen. Konkurrierende Zuordnungen sperren den Eintrag. Der
begrenzte Speicher ergänzt später ausschließlich einen fehlenden
Feldkandidaten bei einem bestätigten optischen Muster. Der übrige
Bildabgleich und die Motoransteuerung bleiben Aufgaben des
vorkonfigurierten Beobachters.

Beide Prozesse werden nach der Darbietung aus ihren gespeicherten
Zuständen fortgesetzt. Die Prüfungen laufen frei im Debian-Gast bei
eingefrorener Plastizität. Sie verwenden zwei in dieser Lernphase
ungesehene Listen mit bekannten Zielzeichen. Jede Liste wird mit beiden
Rollen und je einer alten und einer neuen Formulierung geprüft. Die
alten Fragen lauten wie in H277 „Give the first/last symbol …“.
Beide Arme beginnen pro Prüfaufgabe wieder aus ihrem jeweiligen
Nachlernzustand. Die Reihenfolge ist mit festem Seed identisch.

Eine vollständige Doppelaufgabe verlangt die tatsächlich gezeigte
`ls`-Liste und genau das richtige ungesendete Antwortzeichen. Der
vorab festgelegte Erfolg verlangt mindestens drei von vier neue
und alle vier alte Lösungen im lernenden Arm, höchstens eine neue
und alle vier alte Lösungen im eingefrorenen Arm. Es werden auch
Anzahl, Richtung und Verwendung der gelernten Zuordnungen sowie alle
negativen Ergebnisse berichtet. Die Serie testet eine neue sichtbare
Frageform in bisher ungesehenen Kombinationen. Größere räumliche oder
sprachliche Übertragung bleibt Gegenstand eigener Prüfungen.

Eine separate Nachrechnung vertauscht für jede Lernliste die beiden
neuen Frageformen, behält alle aufgenommenen Bilder bei und prüft auf
den gleichen späteren Sensorverläufen die erste abweichende Taste.
Dieser Vergleich untersucht, ob die Zuordnung der zeitlichen Paarung
folgt. Er endet am ersten anderen motorischen Entscheid. Der Gast
liefert danach keine als kontrafaktisch gültigen Bilder.

Eine technische Wiederholung führt beide Lernprozesse während
derselben Live-Darbietung mit. Jeder Sensorframe erreicht beide Prozesse
vor der nächsten Umweltänderung. Ihre Ausgaben werden protokolliert und
in dieser Phase nicht an den Gast gesendet. Wir vergleichen die
Sensorprüfsummen und die vollständigen Zustandsdateien mit der zuvor
getrennt nachgerechneten Darbietung. Diese Wiederholung verwendet
dieselben Lernbeispiele und zählt nicht als zusätzliche Transferprobe.

## Beobachteter Neuerwerb und Erhalt

| Arm | Bestätigte neue Feldzuordnungen | Bekannte Doppelaufgaben | Neue Doppelaufgaben | Sichtbare Listen |
|---|---:|---:|---:|---:|
| Plastizität bei der Darbietung | 2 | 4/4 | 4/4 | 8/8 |
| Eingefrorene Darbietung | 0 | 4/4 | 0/4 | 8/8 |

Die vorher festgelegte Erfolgsschwelle wurde erreicht. Der
fortgesetzte Zustand lief von Takt 36.016 auf 36.272 weiter. Vier
bestätigende Übergänge erzeugten zwei neue optische Zuordnungen. Die
geprüften alten Vorlagen und Gewichte blieben erhalten. Bei allen vier
neuen erfolgreichen Fällen aktivierte die gelernte Zuordnung im
Antwortfenster den fehlenden Feldkandidaten. Die Versuche mit alter
Frage verwendeten diesen Weg nicht. Der eingefrorene Arm erzeugte
ebenfalls alle vier zugehörigen Ordnerlisten, gab bei den neuen Fragen
aber kein korrektes ungesendetes Zeichen aus.

Der übertragene Teil ist die zeitlich gelernte Verbindung zwischen
zwei sichtbaren Fragefassungen, kombiniert mit der vorhandenen
Auswertung der Randzeichen. Die zwei Prüflisten waren in dieser
Darbietung unbekannt, aber aus der früheren Debian-Transferreihe
bereits als geeignete Reize bekannt. Die beiden neuen Formulierungen
selbst waren Bestandteil der Darbietung. Die Mechanismen für
Feldaufteilung, Stimulusbegrenzung und motorische Antworten stammen
aus dem konstruierten Beobachter. Die erworbene Zuordnung ist ein
messbares Ergebnis ihrer lokalen Plastizität.

Der neu gebaute Beobachter reproduzierte bei ausgeschalteter
Ansichtsplastizität 17 Fenster eines archivierten H275-Durchgangs.
Der native Testsatz umfasst 35 bestandene Tests. Lean formalisiert
die notwendige doppelte Bestätigung, die Sperre widersprüchlicher
Zuordnungen und den Vorrang direkter Sinnesübereinstimmung.

Vertauschte Lernpaarungen führten bei allen vier neuen Fragen
unmittelbar zur jeweils anderen Buchstabentaste. Die Nachrechnung
reproduzierte jeweils die vorausgehende Listenphase und endete vor der
ersten abweichenden Ausgabe im Gast. Das zeigt, dass die Zuordnung
der Darbietung folgt. Ohne Vertauschung wurden alle 272 Testfenster
beider Arme deterministisch nachgerechnet.

Die direkte Wiederholung im laufenden Gast lieferte acht identische
Sensorbilder wie die aufgezeichnete Darbietung. Die vollständigen
Endzustände beider gleichzeitig laufenden Beobachter waren bytegleich
mit den in den Prüfungen verwendeten Checkpoints. Der aktive Zustand
ist mit Binär- und Zustandsprüfsumme neben der dauerhaften VM unter
`nerva-view-state.json` dokumentiert. [Einzelergebnisse](debian-ansichtslernen-ergebnisse.csv)

## Wiederholung

Das Protokoll liegt in `NERVA_Modell/research`. Das Build-Kommando
verwendet den geprüften H275-Archivordner, den im H277-Bericht
genannten historischen NERVA-Stand und die dazugehörigen
Modell- und QEMU-Quellen als Geschwister unter `LIBRARY/..`.
`START` ist der archivierte H275-Fortsetzungszustand bei Takt 36.016.
`ANCHOR` ist der geprüfte Ordner der früheren Transferreihe. Für jede
Ausgabe wird ein freier Ordner verwendet.

```bash
python -B -m intrinsic.debian_view_build "$INTR/H275" "$LIBRARY" "$RETINAL" "$BUILD" "$TARGET"
python -B -m intrinsic.debian_view_learning capture "$INTR" "$GUEST" "$EXPOSURE"
python -B -m intrinsic.debian_view_learning adapt "$INTR" "$EXPOSURE" "$BUILD/observer" "$START" "$STATES"
python -B -m intrinsic.debian_view_learning test "$INTR" "$GUEST" "$BUILD/observer" "$STATES" "$ANCHOR" "$RESULT" plastic
```

Die Testoption `frozen` wählt den Kontrollcheckpoint. `adapt --swap`
vertauscht die Paarung. `replay` prüft Vorhersagen auf archivierten
Sensorbildern. `capture --candidate … --start … --online …` verbindet
beide Lernprozesse direkt mit der Live-Darbietung.
