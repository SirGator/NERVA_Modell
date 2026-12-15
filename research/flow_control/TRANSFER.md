# LR-0084 · Belastungsprobe nach der Hauptauswertung

Erkundung auf neuen Starts, geplant nach dem Ergebnis der vier Alternativen.
Die Ausgangsregel soll mindestens vier, möglichst acht getrennt erworbene
Zuordnungen überbrücken. Vier gemeinsame und zwölf eigene Zellen je Reiz.
Neun Stufen belegen mit **zwei** Alternativen 252 von 256 Zellen.
Diese Aufgabe ist separat auszuwerten. Sie reduziert die Zahl der gleichzeitig
konkurrierenden Alternativen. Es gibt keine anatomisch vorgegebenen Pfade.

Zweimal vier Graphen mal drei Belegungen (84201–04 × 8421–23 und
84211–14 × 8431–33). Je Zuordnung zufällige Bijektion, 16 Durchgänge
mit beiden Eingaben in zufälliger Folge. Wie im Haupttest 32-ms-Fenster,
1000 und 3000 µs, k=128, Ausgangsfaktor 3 alle sechs Fenster. Nach jeder
Stufe vier weitere Fenster, nach der letzten Stufe zusätzlich 30 leere.
In zwei Armen füllen wir die vier Zwischenfenster mit dem ersten Hinweis
(jede Alternative zweimal) bzw. je 16 zufälligen Zellen. Keine Folge
wird eingespielt. Das ist extern angestoßene Wiederholung. Eine spontane
Reaktivierung würde eine getrennte Messung erfordern.

Basis ohne Budget, Budget, eingefroren, durchmischt, zwei Wiederholungsarme
und drei Zeitstörungen mit Budget. Gleichverteilte ganzzahlige Abweichung
je Impuls um bis zu 150 µs im Erwerb, beim Abruf oder in beiden Phasen.
Abrufstörung für jeden Reiz über alle Prüfpunkte gleich. Alle Leitungszeiten
bleiben 1500 µs. Primär pro Stufe das Intervall ±700 µs um 1000 + 1500·d,
zusätzlich der exakte Zeitpunkt. Mindestens vier verschiedene eigene Zellen
und strikter Vorsprung vor der Alternative. Dieselben Kriterien zu Beginn,
direkt vor Erwerb, danach bei jeder früheren Bindung und jedem Präfix,
nach 960 ms Pause sowie mit vier fehlenden eigenen Hinweisen wie im
[Hauptversuch](PLAN.md). Richtige ganze Präfixe müssen am jeweiligen
Lernstand und nach der Schlussruhe vorliegen. Zusätzlich gezielte und
gleich große fremde Y-Sperre. Leere Prüfungen getrennt ausweisen.

Eine Tiefe gilt hier als aussichtsreich, wenn in jeder Serie mindestens
12/24 Fälle bis dahin strikt bestehen, die abgeglichenen Vorteile gegenüber
unreguliert, eingefroren und durchmischt je mindestens zehn Prozentpunkte
mit positiver unterer Grenze betragen und im Test nach Ruhe die passende
Sperre bei identischer erster Welle die Präfixe um mindestens zehn Punkte
häufiger unterbricht als die fremde. Dieselben Grenzen für den kombinierten
Zeitversuch gegenüber zeitlich gleich gestörten Kontrollarmen. 4000
gekreuzte Bootstrap-Ziehungen über Graph und Belegung, Seed 8409.
Die beiden Fälle bleiben zusammen. Keine Aussage über beliebige Tiefe,
freies Handeln oder variable physische Laufzeiten.
