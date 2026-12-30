# Wenn der Bildausschnitt um einen Pixel verrutscht

Nach einer einzigen [Übung](spread.md) mit h rekonstruiert NERVA bei
bewegtem Cursor alle **448 um einen Pixel versetzten Bilder**. Ein
fester Rückweg an die gelernte Position verfehlt alle 448. Das Ergebnis
gilt für die acht direkten Nachbarpositionen. Bei zwei Pixeln Abstand
gelingt keine der 224 Korrekturen.

![Widersprüche und tatsächliche Ausgangsmuster der Vorstufe](figures/alignment.svg)

## Was das Netz selbst auswählt

Der [Versuch](alignment.py) verschiebt die gesamte vorzeichenbehaftete
RGB-Änderung einer Aufnahme. Die äußere Reihenfolge wechselt zwischen
Bildlagen, bewegtem und ruhendem Cursor. Für die sieben Ansichten
gibt es je eine eigene Übung und acht zurückgehaltene Zeichen. Alle
Versetzungen sind rechnerische Änderungen an diesen Aufnahmen. Das
Netz erhält nur Pixelpositionen und RGB-Änderungen. Jede Messung
verlangt die richtige Bildlage **am neuen Ort**. Ein einfaches
Zurückschieben des ganzen Bilds würde die Pixelprüfung verfehlen.

Die [neun Wege][wire] haben feste relative Versetzungen. In der Mitte
bleibt das Bild am selben Ort. Die acht anderen Wege bringen gelernte
Vorhersagen zu horizontal, vertikal und diagonal benachbarten Zellen.

1. Jede beobachtete Änderung ab 48 Stufen erregt je eine Vergleichszelle
   pro Weg. Wenn das passende Vorzeichen vorhergesagt wurde, erreicht
   die Zelle gleichzeitig ein hemmendes Signal. Sie feuert bei 221 µs
   nur im Fall eines Widerspruchs.
2. Jeder Widerspruch hemmt seine zugehörige Auswahlzelle. Bei Stärke
   0,5 genügt ein einzelner. Wenn mehrere Wege aktiv bleiben,
   unterdrückt eine gemeinsame Zelle alle Weiterleitungen.
3. Nur eine eindeutige Auswahl lässt die erregenden und hemmenden
   Kopien der Vorhersage am neuen Ort wirken. Das gemessene Bild wird
   mit ihnen bei 301 µs verrechnet. Die Eingewöhnung, die beiden
   Vorzeichen und das Zeitfenster entsprechen dem vorigen Versuch.

Die neun Möglichkeiten und die Regel für Widersprüche sind durch die
Verschaltung vorgegeben. Lernen findet an den Kontakten zur lokalen
Vorhersage statt. Die Auswahl der aktuellen Lage ergibt sich aus den
Spikes. Die Prüfung kontrolliert, dass sich bei Änderungen des
Rückwegs sämtliche gelernten Gewichte decken.

## Wo die Leistung verloren geht

| Rückweg | Ausgangslage exakt / 56 | Richtiger Weg vor der Projektion / 448 | Versetztes Bild exakt / 448 | Ruhender Cursor exakt / 504 |
|---|---:|---:|---:|---:|
| Vergleich aller Lagen | 56 | 448 | 448 | 504 |
| Fester Rückweg | 56 | 0 | 0 | 504 |
| Ausgang zur Gegenseite gekreuzt | 56 | 448 | 0 | 504 |
| Alle Wege ohne Hemmung, Gleichstand | 0 | 0 | 0 | 504 |
| Keine Gewichtsänderungen | 0 | 0 | 0 | 504 |
| Keine schnellen Nachbarimpulse | 0 | 0 | 0 | 504 |
| Schwächere Hemmung je Widerspruch | 56 | 448 | 448 | 504 |

Im gekreuzten Fall wählt das Netz durchgehend die richtige Lage.
Bei den 448 versetzten Bildern fällt die äußere Leistung vollständig
aus. Die Ursache liegt hier nachweisbar im Ausgangsweg. Bei zwei
Pixeln Abstand bleibt im normalen Vergleich das eintreffende Muster
in allen 224 Fällen unverändert.

## Was ein einzelner Störpixel bewirkt

Ein zusätzlicher dunkler Pixel weit außerhalb des Zeichens blockiert
mit Hemmstärke 0,5 alle 56 Korrekturen der nach rechts unten versetzten
Bilder. Bei Stärke 0,1 übersteht die Auswahl diesen Widerspruch.
Alle 56 Felder entsprechen dem ruhigen Zeichen **einschließlich**
des zusätzlichen Pixels. 42 ergeben noch die exakt gleichen
Elektroden wie das vollständig störungsfreie Zeichen. In einer zweiten
Kontrolle erhält ein ruhendes Bild 16 entfernte dunkle Pixel. Beide
Vergleiche verhindern bei allen 56 Bildern die irrtümliche
Cursorkorrektur. Der fest auf die Mitte gelegte Rückweg scheitert in
allen 56 Fällen.

Die parallelen Wege sind aufwendig. In den tatsächlich berechneten
Feldern liegen je nach Ansicht 44.311 bis 76.695 Zellen und 148.766
bis 259.874 Kontakte. Die unveränderten Kontrollbudgets gelten je
Ansicht. Diese Anordnung beantwortet die Frage nach dem Mechanismus.
Sie wäre für den ganzen Bildschirm teuer. Die Prüfungen betreffen
eine sensorische Vorstufe und ihre Elektroden. Ob eine Bewegung
ausgelöst wird, ist eine eigene Messung.

## Nachrechnung aus `research`

[Einzelereignisse](results/shifted.json.gz) · [Ergebnisse](results/shifted-estimates.json.gz) ·
[Prüfer](audit_alignment.py) · [Abbildung](alignment_figure.py)

Die Nachrechnung rekonstruiert aus den ursprünglichen Aufnahmen und
den relativen Positionen alle 25.377.797 Spikes der 49 Netze bei 9.555
Präsentationen. Enthalten sind je eine Übung, 192 Prüfungen, ein leeres
Bild und die erneute Präsentation des ersten Prüfbilds. Sie überprüft
auch die 80.640 lernfähigen bzw. in der Kontrolle eingefrorenen Gewichte.

~~~sh
export OPENBLAS_NUM_THREADS=1
p=sensory_organization/results
python3 -B -m sensory_organization.alignment "$p/shifted.json.gz" --estimates "$p/shifted-estimates.json.gz"
python3 -B -m sensory_organization.audit_alignment "$p/shifted.json.gz" "$p/shifted-estimates.json.gz"
python3 -B -m sensory_organization.alignment_figure
~~~

[wire]: ../examples/sensory_organization/foreground/alignment.rs
