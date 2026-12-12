# H163 · Zwei Änderungen der Oberfläche im Nachlauf

[Plan und Nachtrag](H163.md) · [Prüfung](panel_history.py) · [Tests](test_panel_history.py) · [Original](H161-results.md) · [Wiederholung](H161-reproduction.md)

**Sechs gerichtete Vergleiche änderten zwei gesperrte Vorschläge
und keine der 24 freigegebenen Entscheidungen.** Die beiden
betroffenen Auftragspaare mit „Now“ und x blieben vollständig
in der Auswertung. In beiden war die Vorlage 640 ms sichtbar.

## Was fiel im Original auf?

In 52 von 54 Paaren verschiedener Anweisungen stimmten die
Sensorbilder außerhalb der Schriftzeile bis einschließlich der
ersten abweichenden Ausgabe oder bis zum Ende überein. Bei
zwei Paaren gab es zusätzliche Unterschiede. Alle Indizes in
der Tabelle beginnen bei null.

| Versuch | Gruppe | Auftrag | Stelle | Abweichende Sensorpixel | Dauer |
|---|---|---|---|---:|---|
| 58 | Umgekehrt | Now copy rather than wait. | Mousepad-Schaltfläche in der oberen Xfce-Leiste | 262 | alle sieben Bilder |
| 94 | Gemischt | Now wait rather than copy. | Bildlaufleiste am Terminal | 3 601 | erstes Vorschaubild |

Der ursprüngliche Vergleich der leeren Terminalansicht vor und
nach der Vorlage brach bei Index 94 ab. Die Bildlaufleiste
änderte sich zwischen diesen beiden Bildern. Das erste Prüfprotokoll
blieb erhalten. Die nachträgliche Prüfung akzeptiert die Abweichung
nur für die beiden erfassten Bildprüfsummen bei diesem Versuch
und Auftrag. Zusätzlich mussten alle 6 412 geänderten Rohpixel
in x = 1 033…1 046, y = 263…720 sowie alle 3 601 gedämpften
Sensorpixel in x = 1 036…1 043, y = 266…717 liegen.
Die Bilder und gemessenen Antworten blieben unverändert.

## Was bewirkte der Tausch?

Für jede der beiden Änderungen standen drei Lernstände mit
jeweils gleichem Auftrag, Buchstaben und Zeitverlauf zur Verfügung.
Wir ersetzten die ganze Bildfolge durch die abweichende Aufnahme
derselben Situation. Gleiche Quellen zählten einmal. Der Nachlauf
verwendete den eigenen Ausgangszustand einschließlich Motorik
und nur die Rückmeldung der eigenen Tasten. Jede Rechnung wurde
mit identischen Ergebnissen und identischem Endzustand wiederholt.

Die Zahlen zählen Fenster mit veränderten Messwerten in jeweils
drei Läufen zu sieben Bildern. Bei Kern und Motorik zählen die
Impulszahlen je Takt. Ein Unterschied an einem Takt genügt.

| Ersetzte Ansicht | Ziel ← Bildquelle | Kern | Motorik | Lokale Zellimpulse | Gesperrte Vorschläge | Freie Tasten |
|---|---|---:|---:|---:|---:|---:|
| Obere Leiste | 23 ← 58, 58 ← 23, 95 ← 58 | 15/21 | 1/21 | 0/21 | 0/9 | 0/12 |
| Bildlaufleiste | 22 ← 94, 59 ← 94, 94 ← 22 | 21/21 | 3/21 | 0/21 | 2/9 | 0/12 |

Die beiden veränderten Vorschläge traten jeweils beim allerersten
Bild in den Nachläufen ab 59 und 94 auf. Zu diesem Zeitpunkt
war die Tastatur für das Netz gesperrt. Lokaler Strom und Ladung
der x-Zelle blieben bei allen 42 Fenstern gleich. Für andere
Buchstaben, Oberflächen oder Motoranfänge bleibt die Wirkung
offen. Der Nachlauf ist eine kausale Kontrolle an diesen Aufnahmen.
