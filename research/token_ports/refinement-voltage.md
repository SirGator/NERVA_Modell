# Membranspannung während des lokalen Lernens

Die [Hypothese](refinement-voltage-protocol.md) erhält hier keine
Unterstützung. Die vorhandene Spannung ist in der Übung bei stummen
Zielzellen im Mittel höher als bei anderen stummen Ausgängen. Aber
ihre zeitgenaue Verwendung beim Lernen verbessert die Benennung neuer
Bilder in diesem Vergleich nicht.

## Entwicklung

Nach jeder Bildpräsentation beobachten wir die vier Ausgangszellen
bis zum Ende des Bildfensters auf Kopien. Damit erhalten wir die
normierte Spannung v oberhalb der Ruhe, begrenzt auf 0 bis 1. Bei
einem frischen Spike ist der Lernwert 1 + κ v, sonst κ v. Liegt
anschließend eine starke Antwort des verbundenen Eingangs auf das
neue Symbol vor, verstärken wir bei Unterschreiten von 1 + κ U.
Andernfalls schwächen wir oberhalb von κ L die Erregung ab. Das
Vorzeichen der Quelle und bei zentrierter Rechnung die Kovarianz
bestimmen die Richtung des einzelnen Kontaktupdates. Die Messung
verändert weder die neuronale Integration noch die Testausgabe.

Die Tabelle zeigt Punkte auf 480 Bildern der zehn Grundgraphen
15481 bis 15490. Jeweils Rate 0,01 und 0,03. Die bisherige zentrierte
Regel mit Spike-Spuren erreicht 376. Die vier Varianten mit κ = 0
sind Kontrollen und von der Auswahl ausgeschlossen.

| κ | L | U | Produkt | Zentriert |
|---:|---:|---:|---:|---:|
| 0 | – | – | 329 / 359 | 274 / 291 |
| 0,25 | 0,25 | 0,25 | 343 / **388** | 270 / 285 |
| 0,25 | 0,50 | 0,50 | 300 / 343 | 275 / 287 |
| 0,25 | 0,75 | 0,25 | 301 / 335 | 273 / 283 |
| 1 | 0,25 | 0,25 | 348 / 302 | 268 / 279 |
| 1 | 0,50 | 0,50 | 290 / 306 | 288 / 306 |
| 1 | 0,75 | 0,25 | 273 / 290 | 273 / 282 |

## Neue Grundgraphen 15491 bis 15510

Nach 64 Präsentationen für die Kontaktbildung und 256 zum Nachlernen
werden 48 ungesehene Bilder je Graph und Benennung geprüft. Für jeden
Fall muss die richtige Zelle einen frischen Spike abgeben und mit ihrer
Aktivitätsspur eindeutig gewinnen. Vier korrekte Benennungen eines
Bildes ergeben einen Punkt. Vier Fehler ergeben −1.

| Lernbedingung | Punkte | Vollständig / 960 | Einzeln / 3.840 | Ziel stumm | Weitere aktiv |
|---|---:|---:|---:|---:|---:|
| Bisherige Spike-Spuren | 561 | 567 | 3.252 | 370 | 328 |
| Ereignisregel ohne Spannung | 605 | 608 | 3.324 | 315 | 390 |
| Mittlere Spannung der Zelle | 622 | 627 | 3.373 | 326 | 273 |
| Um ein Bild verschoben | 626 | 632 | 3.375 | 311 | 299 |
| Aktuelle Spannung | 597 | 601 | 3.351 | 411 | 140 |
| Ohne neue Verbindungen | −959 | 0 | 1 | 3.839 | 0 |
| Zufällige Quellen | 87 | 142 | 2.204 | 1.623 | 45 |
| Unabhängige Benennung | −933 | 0 | 29 | 3.811 | 301 |
| Neue E gesperrt | −960 | 0 | 0 | 3.840 | 0 |
| Neue I gesperrt | 544 | 548 | 3.263 | 380 | 338 |

Die gewählte Variante erzielt gegenüber der bisherigen Regel 36
zusätzliche Punkte und 13 Siege. Gegen die ansonsten gleiche Regel
ohne Spannung sind es −8 und acht Siege, gegen die verschobene
Spannung −29 und vier Siege. Alle vorgegebenen Erfolgskriterien werden
verfehlt. Im Vergleich zur Ereignisregel feuern 250 weitere
Ausgänge weniger. Dafür bleiben 96 zusätzliche Zielzellen stumm.

Bei einem starken Folgereiz blieb die betreffende Ausgabezelle beim
vorherigen Bild in 628 der 20.480 Übungsfälle stumm. Ihr mittlerer
Spannungswert war dabei 0,571. Für die 58.353 stummen Zellen ohne
starken Folgereiz waren es 0,321. Die Spannungen enthalten demnach
unterschiedliche Gruppenmittel in dieser Stichprobe. Ein Vorteil im
Test folgt daraus nicht. Welchen Anteil ein Spannungsabfall unmittelbar
nach einem Spike oder die Position im Zeitfenster hat, ist offen.

## Nachprüfung

Die [Messdaten](refinement_voltage) umfassen je Übungsfenster die
Ereignisse und normierten Spannungen unmittelbar vor der Anwendung
der Regel. Das Prüfskript kontrolliert Kontakte, Gewichte, lokale
Reizzuordnung, Zeitverläufe und alle Testentscheidungen. Die
Wiederholung des älteren Ereignisversuchs mit 15381 reproduziert alle
1.728 Antworten und 36 Verbindungsprotokolle. Für 15481 stimmen nach
der Trennung von Ereignis- und Spannungsberechnung alle 5.568 Antworten
und 116 Verbindungsprotokolle überein. Summierte Laufzeiten 940,61 s
und 546,90 s, höchstes RSS je Prozess 17.552 und 68.880 KiB. RSS kann
den Zustand des Python-Elternprozesses vor Programmstart einschließen.

~~~sh
(cd Modell && cargo test --release --locked --example token_binding)
python3 -B research/token_ports/refinement_voltage.py
python3 -B research/token_ports/refinement_voltage.py --run /tmp/new-voltage --jobs 6
~~~
