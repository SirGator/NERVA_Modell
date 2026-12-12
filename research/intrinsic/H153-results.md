# H153 · Stabile Wiederholung kann auch ein stabiler Fehler sein

[Plan](H153.md) · [Berechnung](pattern_probe.py) · [Muster](pattern_counts.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/6d272ecc2248e5995d95ef59b463e9ca39c0230a/research/validation/CheckPooledPattern.lean) · [Nachlauf](H152-reproduction.md)

Die reine Häufigkeit kleiner Bildmuster blieb bei allen 24
Verschiebungen erhalten. Die erste freie Wahl ließ sich so
gegen das Einrücken stabilisieren. Dafür ging bereits in der
Ausgangsansicht die Unterscheidung der neuen langen Sätze verloren.
Die Musterzählung löst das Problem des Lesens nicht.

## Zwei verschiedene Zeitpunkte

Wir haben denselben Ausschnitt der Motorik auf zwei Arten
nachgerechnet. Alle 48 Anfänge stammen aus [H152](H152-results.md).
Alle sechs Sätze von Kontaktstatistiken stammen aus den jeweiligen
96 Bildern der Unterrichtszweige von H149. In den Varianten wurden
nur die Bildwerte für diese Statistik und deren Ablesung ersetzt.
Das übrige Netz bekam keinen neuen Unterricht. Die gemessenen
Kernankünfte und Impulse der Musterzellen blieben erhalten.

1. **Nur im ersten freien Fenster.** Bis zur Löschung verwenden
   wir die tatsächlichen Motorzustände und Ladungen von H152.
   Das ist die direkte Gegenprobe bei festem Eingangszustand
   der Wahl. Keine der 18 Rechnungen änderte auch nur eine
   der 48 ersten freien Antworten. Die Verschiebung änderte
   weiter vier von zwölf Antworten bei großer und zwei von zwölf
   bei kleiner Schrift. In jeder Rechnung waren die Trefferzahlen
   je Ansicht 4, 0, 0 und 0.
2. **Ab dem ersten Bild.** Hier sind die Motorzustände nur vor
   der Vorschau identisch. Bereits während der gesperrten
   Entscheidungen kann die Abnahme der Ladung anders verlaufen.
   Die folgende Tabelle betrifft ausschließlich diesen Fall.

Die beiden Zeitpunkte beantworten unterschiedliche Fragen.
[H154](H154-results.md) trennt die drei Fenster einzeln.

## Ablesung ab der Vorschau

Jedes Feld gibt pro sechs Paaren die Anzahl passender und
vertauschter Reaktionen an, in dieser Reihenfolge. Die letzte Spalte
zählt Wechsel der ersten Wahl durch Einzug bei großer und kleiner
Schrift, jeweils aus zwölf. Eine passende Reaktion verlangt hier nur
die richtige **erste** Wahl in beiden Aufgaben. Spätere Tasten und
Endbilder sind außerhalb der Nachrechnung.

| Vorführungen | Bildwerte | Groß links | Groß rechts | Klein links | Klein rechts | Wechsel groß / klein |
|---|---|---:|---:|---:|---:|---:|
| Passend, beide Folgen je | Helligkeit | 4 / 0 | 0 / 0 | 0 / 0 | 0 / 2 | 4 / 2 |
| Passend, beide Folgen je | count und root je | 2 / 0 | 2 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| Verkehrt, beide Folgen je | Helligkeit | 0 / 4 | 0 / 0 | 0 / 0 | 2 / 0 | 4 / 2 |
| Verkehrt, beide Folgen je | count und root je | 0 / 2 | 0 / 2 | 0 / 0 | 0 / 0 | 0 / 0 |
| Gemischt ABBA | Helligkeit | 4 / 0 | 0 / 0 | 0 / 0 | 1 / 1 | 4 / 4 |
| Gemischt ABBA | count und root je | 2 / 0 | 2 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| Gemischt BAAB | Helligkeit | 0 / 4 | 0 / 3 | 0 / 0 | 0 / 0 | 1 / 0 |
| Gemischt BAAB | count | 1 / 4 | 1 / 4 | 0 / 1 | 0 / 1 | 0 / 0 |
| Gemischt BAAB | root | 0 / 3 | 0 / 3 | 0 / 0 | 0 / 0 | 0 / 0 |

Bei passenden Vorführungen kopierten beide Varianten der
Musterzählung in beiden großen Ansichten bei den bekannten
Sätzen richtig. Bei den langen Sätzen kopierten sie unter
beiden Anweisungen. Bei kurzen Sätzen und bei kleiner Schrift
blieben sie immer still. Selbst die gemischten Vorführungen
ABBA ergaben dasselbe Bild. Die Reihenfolge ist also weiterhin
eine mögliche Erklärung.

## Kontrollen und Grenze

Die 4096 Helligkeitskanäle enthielten im Unterricht jeweils 84
veränderliche Werte. Bei den 512 Musterkanälen waren es 140 für
count und 138 für root. Beide Varianten verwenden alle 1 024 000
Bildorte und weder eine Textmaske noch eine Zeichenklassifikation.
Wir rekonstruierten die ursprünglichen Kontaktzähler aller sechs
Unterrichtsfolgen exakt. Die direkte Berechnung über die Zeit und
die laufende Kontaktstatistik ergaben dieselben ganzzahligen Ströme.
Die ursprüngliche Helligkeitsrechnung mit passenden Vorführungen
ABBA reproduzierte in allen 144 Fenstern die tatsächlichen Ströme,
Motorimpulse und Wahlen.

Lean zeigt, was eine bloße Permutation vollständiger
Nachbarschaften erhält. Auch zwei getrennte Zeichen in vertauschter
Reihenfolge können dieselben Häufigkeiten liefern. In H152 stimmten
die 512 ungekürzten Anzahlen tatsächlich bei allen 24 Vergleichen
des ersten Bilds überein. Das ist ein Befund an diesen Bildern.
Die von Positionen abhängige übrige Sensorik blieb aktiv.

H153 ist eine Auswertung der gespeicherten H149- und H152-Daten
ohne neue Gastaktionen. Die zugehörigen Filme zeigen die wirklichen
Versuche. Die Varianten wurden weder als autonomes Verhalten
gefilmt noch in den laufenden Lernmechanismus übernommen.
