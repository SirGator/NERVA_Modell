# LR-0090-I · Vorabplan zur Rezeptorgeometrie bei gleicher Fläche

## Frage und Bezug

Die [physische Reihe](../PLAN.md) lieferte vier fortgesetzte Gäste
und 160 Zweige zu acht Präfixen. Der 8×8-Sensor lieferte für neue
Präfixe unterschiedliche Zeitfolgen, aber beim ersten Übergang
keine unterschiedlichen aktiven Adressen für A und B. Die
Folgefrage lautet, ob eine höhere horizontale Auflösung bei fester
Fläche jedes Feldes die aktiven Adressen trennt. Diese Untersuchung
schließt an bereits vermessene RGB-Sequenzen an. Die neuen Präfixe
waren für den ursprünglichen Erwerb zurückgehalten. Sie sind hier
keine neu erhobene unabhängige Stichprobe.

Flächendeckende rechteckige Raster in Spalten × Zeilen

| Raster | Breite × Höhe in Pixeln | Rolle |
| --- | ---: | --- |
| 8×8 | 160×100 | exakte historische Kontrolle |
| 16×4 | 80×200 | primäre Hypothese |
| 4×16 | 320×50 | vertikale Gegenrichtung |
| 32×2 | 40×400 | zusätzliche horizontale Stufe |
| 2×32 | 640×25 | zusätzliche vertikale Stufe |

Je Raster 64 Orte mit jeweils 16.000 Pixeln und drei Farbkanälen
in beiden Vorzeichen, insgesamt 384 Adressen. Keine Masken,
Ausschnitte oder Verschiebungen. Der native Sensor erhält nur
vollständiges RGB. Die gemessene Zeitschrittdifferenz mit Faktor
8 ist primär. Räumlicher Kontrast mit Faktor 1 bleibt diagnostisch.
Die Schwellen für den ersten und zweiten Impuls bleiben bei 0,013
und 0,045. Jeder Impuls entspräche 1,125 Einheiten. Die natürliche
Impulszahl darf variieren, die jeweilige Dosis wird berichtet.
Es gibt kein nachgeschaltetes Gewebe, Training oder Motorik.

## Auswahl und Kriterien

Für die vier Gäste und alle Präfixe vergleichen wir beim ersten
Schritt jeweils A mit B und der echten Wartefolge. Die zweite
Ausführung desselben ersten Schritts muss exakt übereinstimmen.
Für Schritt zwei vergleichen wir A/B getrennt nach der ersten
Taste. Der zugehörige Wartezustand wird durch unverändertes
Wiederholen des ersten Bildes nach der Taste auf einer Sensorkopie
geprüft. Beide echten Warteschritte müssen dem Wiederholungsfall
entsprechen. Für 8×8 müssen alle gespeicherten alten Impulse und
Änderungszählungen reproduziert werden. Abweichungen sind technische
Fehler.

Primär zählen auf den Präfixen baa, bab, ababa und bbaba die
16 ersten A/B-Vergleiche mit 16×4. Erfolg verlangt zwei nichtleere
unterschiedliche Mengen aktiver Adressen und stummes Warten.
Mindestens 12/16 müssen gelingen, und Warten muss in allen 16 still
bleiben. Sekundär zählen wir ebenso über die übrigen Geometrien,
Präfixe und Schritttiefen sowie exakte Zeitfolgen, 250-µs-Bins und
Impulszahlen je Adresse.

Als Ladungskontrolle nennen wir erstens den Anteil gleich langer
natürlicher A/B-Codes sowie die erfolgreichen Fälle darunter.
Zweitens verwenden wir auf beiden Seiten nur den allerersten
Impuls zur externen Messung. Bei exakter Gleichzeitigkeit desselben
frühesten Zeitpunkts an mehreren Adressen sowie bei Stille zählt
dieser Vergleich als Fehlschlag. Warten muss still sein. Das
kontrolliert eine Einheit je aktiver Seite ohne bevorzugte
Auswahl von Adressen. Es ändert die Signale des Hauptversuchs
nicht. Unterschiedliche erste Adressen bei gleichen Gesamtmengen
können allein vom Timing abhängen und zählen daher nicht als
bestandenes Hauptkriterium. Alle Ergebnisse sind rein sensorisch.
Mehrfach auftretende Positionen und verwandte Zweige bilden keine
unabhängigen Versuche.
