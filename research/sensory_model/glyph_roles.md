# Die gemischte Bildmessung überträgt sich auf zwei neue Zeichengruppen

Mit einer breiten und einer schmalen Karte gemeinsam steigt das
Mittel aus richtiger Bewegung und richtigem Schweigen gegenüber
der lokalen Messung um **9,84** und **21,31 Prozentpunkte**.
Beide Gruppen überschreiten die vorab festgelegten fünf Punkte.
Die Auswertung umfasst auch Bilder, auf denen ein einzelnes
Verfahren verschiedene Buchstaben gleich misst.

[Plan](GLYPH_PLAN.md) · [Festgelegte Schwellen](GLYPH_THRESHOLDS.md) ·
[Überprüfung der Kalibrierung](retinal_calibrated.md) · [Versuch](glyph_roles.py) ·
[Archiv](results/glyph-roles.jsonl.xz) · [Auswertung](results/glyph-roles-estimates.json.gz) ·
[Nachrechnung](audit_glyph_roles.py)

![Richtige Bewegung und Schweigen bei geübten und ungeübten Buchstaben, getrennt für beide Gruppen](../sensory_organization/figures/glyphs.svg)

## Was das Netz hier übertragen muss

Die [neuen Vorlagen](glyph_inputs.py) zeigen andere Buchstaben
als die Debian-Aufnahmen. Auch die beiden Fragebilder wechseln von
w und g zu u und f. Für jede Gruppe trainieren wir jede Auswahl
von vier Buchstaben in beiden Fragebedeutungen von Anfang an.
Pro Netz gibt es 96 Übungen mit einem einzigen Zeichen, drei
Trainingsansichten und drei weitere Ansichten im Test. Der
Test kombiniert Zeichen, die während der Übung nie zusammen
vorkamen. Die drei ungeübten Zeichen haben keine zugeordnete
Bewegung. Bei einem solchen Ziel soll die Motorik schweigen.

Die ersten zwei Prozentspalten enthalten je Messung und Gruppe
11.760 Entscheidungen bei geübtem und 8.820 Entscheidungen bei
ungeübtem Ziel. Das Mittel zählt jede Rolle zur Hälfte. Ein
vollständiger Fall verlangt alle 24 Entscheidungen für ein
geübtes Paar und seine Leerpositionen in einer Ansicht.
Die innere Auswahl verlangt exakt die passenden 24 Eingänge
des Zielzeichens. Leere Zielpositionen blieben in allen zehn
Bedingungen jeweils 2.940 Mal innen und motorisch still.

| Zeichen | Messung | Bewegung | Stille | Mittel | Fälle / 630 | Innen geübt | Innen ungeübt |
|---|---|---:|---:|---:|---:|---:|---:|
| adklotv | Lokal | 77,62 % | 66,35 % | 71,98 % | 382 | 100 % | 100 % |
| | Eine Karte | 80,96 % | 90,99 % | 85,97 % | 324 | 92,56 % | 92,73 % |
| | Zwei breite | 75,48 % | 64,13 % | 69,80 % | 346 | 100 % | 100 % |
| | Zwei schmale | 80,00 % | 83,49 % | 81,75 % | 433 | 100 % | 100 % |
| | Gemischt | 87,14 % | 76,51 % | 81,83 % | 479 | 100 % | 100 % |
| benpqsz | Lokal | 73,10 % | 61,59 % | 67,34 % | 344 | 100 % | 100 % |
| | Eine Karte | 76,63 % | 85,53 % | 81,08 % | 315 | 94,29 % | 94,21 % |
| | Zwei breite | 98,33 % | 82,22 % | 90,28 % | 609 | 100 % | 100 % |
| | Zwei schmale | 96,19 % | 79,37 % | 87,78 % | 582 | 100 % | 100 % |
| | Gemischt | 99,52 % | 77,78 % | 88,65 % | 624 | 100 % | 100 % |

Die gemischte Messung verbessert beide Rollen gegenüber der
lokalen Messung. Je nach Zeichengruppe erreicht eine andere
Messung das höchste Mittel. Bei der einzelnen Karte fallen
dabei korrekte innere Weiterleitungen aus. Eine stille Motorik
bei ungeübtem Ziel kann also mit einem verfehlten Bild einhergehen.
Die gemischte Messung erreicht in beiden Gruppen die meisten
vollständigen Fälle. Bei ungeübten Zeichen löst sie jedoch noch
in mehr als einem Fünftel der Entscheidungen Motoraktivität aus.

## Welche Muster wiederkehren

Im Hauptvergleich zeigt nur das größere o in DejaVu Sans Mono
bei der gemischten Messung dasselbe Muster wie zwei Übungsvorlagen.
Wir entfernen nachträglich dieses eine Ziel in dieser Ansicht für
beide Messungen, unabhängig von seiner Rolle. Für die verbleibenden
20 Ziele der ersten Gruppe beträgt das Mittel 82,42 % gegenüber
73,63 %. Die Differenz beträgt dann 8,79 Punkte. Die Vorlage kann
in diesen Aufgaben noch als ablenkendes Bild vorkommen.
In der zweiten Gruppe ändert sich nichts.

Die [Liste der gleichen Messungen](results/glyph-field-estimates.json.gz)
enthält einschließlich der Fragen für die lokale Messung null,
für die einzelne Karte zwei, für die beiden breiten sieben und
für die beiden schmalen vier verschiedene wiederholte Prüfvorlagen.
Bei zwei breiten Karten ergeben zudem l und t im Fettschnitt und
t und f in Liberation Mono untereinander dasselbe Muster. Die
[Nachrechnung](audit_glyph_roles.py) prüft die tatsächliche
Reihenfolge der Messungen und bewahrt beide Fälle.

## Ein einzelnes Zeichen kann vollständig ausfallen

Bei der gemischten Messung gelingen unter den geübten fetten
Zeichen für k **0 von 560**, für l **56 von 560** und für t
**504 von 560** Bewegungen. Die lokale Messung erreicht beim
fetten k alle 560. Die [Diagnose der Auslöseschwelle](glyph_release.md)
prüft, ob die Motorverbindungen trotz des vollständigen Ausfalls
noch ein passendes Signal erhalten.

Die beiden Gruppen teilen sich jeweils dieselben Bilder. Die
35 Auswahlen sind deshalb kein Maß für die Zahl unabhängiger
Schriftarten. Der Vergleich gilt für diese Raster und den
ruhenden Cursor. Eine [getrennte Prüfung](FIELD_TRANSFER_PLAN.md)
untersucht Bewegung und Störpixel.

## Reproduktion

Die 700 Netze umfassen 303.100 Übungs- und Prüffolgen einschließlich
Leerproben. Die unabhängige Nachrechnung bestätigt 67.397.439 Impulse
und 32.256.000 synaptische Aktualisierungen.

~~~sh
cd research
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/glyph-roles
python3 -B -m sensory_model.glyph_roles "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_glyph_roles "$p.jsonl.xz" "$p-estimates.json.gz"
python3 -B -m sensory_model.glyph_errors "$p-estimates.json.gz" sensory_model/results/glyph-field-estimates.json.gz
python3 -B -m sensory_organization.glyph_figure
~~~
