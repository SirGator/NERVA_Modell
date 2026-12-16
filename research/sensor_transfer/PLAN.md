# LR-0087 · Vorabplan zur lokalen Konvergenz

Bei N = 16.384, dem ersten stillen Messpunkt aus LR-0086,
prüfen wir, ob sich die optische Übertragung mit vorhandenen Kontakten
und ohne Verbreiterung des äußeren Reizstroms erhalten lässt.
Keine höheren Netzgrößen. Alle Veränderungen erfolgen nur bei der
Initialisierung. Das Gewebe bekommt weder die Reizfolge noch die
Prüfzugehörigkeit mitgeteilt.

## Design

Die [Referenz](../ndm_scale/PLAN.md) bleibt bestehen. Dieselben 16.384
stationären Zellen, 64 innere Eingänge je innerem Ziel, 448 Kontakte zu
Motoren, 112 von Kopien, Zeitkonstanten, Schwellen, synaptische Laufzeiten,
lokale Paarregel und Gewichtsgrenzen. Zehn Takte zu 100 ms mit Wirkung
der vorigen Aktion auf das Bild, dann alle Gewichte fest. Zunächst
14 serielle Prüfungen nach LR-0086. Sieben vollständige 4 × 4-Kacheln
gegen Schwarz und sieben Teilansichten mit vier Auslassungen.
Anschließend separat 14 Prüfungen mit gleichem Umfang und über 240
Stellen zufällig verstreuten, disjunkten Quellmengen. Der zweite Block
prüft die Abhängigkeit von der Reizgeometrie unter fortgesetztem Zustand.
Er enthält keine neuen motorischen Folgen. Alle Prüfungen nutzen
dieselbe Transduktion. Der zusätzliche Block beeinflusst keine früheren
Ergebnisse. Die neuronale Architektur wird allein aus dem Netzseed
erstellt, die Bilder allein aus dem separaten Umweltseed.

Für einen Eingriff berücksichtigen wir alle 240 Rasterstellen der
ersten 15 vollständigen Zeilen der 242 sensorischen Zellen. Für jede
Stelle werden g bislang sensorisch unverbundene innere Empfänger an
derselben x-y-Koordinate gewählt. Jede dieser 240g Zellen erhält k = 16/g
verschiedene Rezeptorquellen anstelle von k ihrer 64 bisherigen
Eingänge. Bei g = 1, 2, 4, 8 werden stets genau 3.840 Kontakte von
Rezeptorzellen verlagert. Im Gegenzug übernimmt jeweils die verdrängte
Quelle das alte Ziel. Alle Ein- und Ausgangsgrade bleiben einzeln gleich.
Weder Schleifen noch Doppelkontakte dürfen entstehen.

Die ersten k von 16 gleichbleibenden räumlichen Versätzen definieren
die Quellorte mit periodischen Rastergrenzen. Die physische Dämpfung
bleibt euklidisch, auch am Rand. Die Rasterverschiebungen balancieren
den Ausgangsgrad jeder Quelle ohne Kenntnis der tatsächlich aktiven
Reize. Im räumlich durchmischten Kontrollarm werden nur diese neuen
Quellbelegungen innerhalb derselben Polarität permutiert. Empfänger,
Anzahl und Vorzeichen je Kontaktplatz bleiben dabei gleich. Die Gruppe
der 240g Empfänger ist eine Messmenge. Im Betrieb gibt es keine
Funktion, die ihr Inhalte zuweist.

| Familie | Eingriff | Kontrolle |
|---|---|---|
| base | unveränderte Referenz | zusätzlich eingefroren |
| carry | g = 1, starke Kontaktplätze, das Gewicht wandert mit der Quelle | durchmischt, zusätzlich lokal eingefroren |
| strong | g = 1, 2, 4, 8, starke Kontaktplätze, Gewicht bleibt am Ziel | je g durchmischt, zusätzlich g = 1 lokal eingefroren |
| plain | g = 1, erste k Plätze der zufälligen Ziehung, Gewicht bleibt am Ziel | Vergleich mit strong |

Je Quellzelle werden die stärksten für einen gültigen Tausch
verfügbaren inneren Ausgänge verwendet. Bei den starken Empfängerplätzen
werden die höchsten ursprünglichen Gewichte zuerst gewählt. In
`carry` bleiben sämtliche anfänglichen Gewichtssummen je Quelle exakt
gleich, die Verteilung je Ziel kann sich ändern. In `strong` und
`plain` bleiben die anfänglichen Gewichtssummen je Ziel exakt gleich,
die Verteilung je Quelle kann sich ändern. Die Verteilung der
Gewichte im ganzen Graphen bleibt immer erhalten. Auch beim Mischen
in `carry` wandert das Gewicht mit der Quelle. Räumliche Dämpfung,
Hemmung, tatsächliche Ankünfte und Entladungen werden separat gemessen.
Ereigniszahlen und absolute Impulssummen sind Kostenindikatoren,
keine physikalischen Energien.

## Prüfkriterien

Ein Referenzlauf mit 86101 × 8611 muss in Aufbau, Aktionen, Spikes
sowie optischen Ausgaben mit LR-0086 übereinstimmen. Pilot mit den
zwei Paaren 87101 × 8711 und 87102 × 8712. Danach separat die Kreuzung
der drei Netzseeds 87201 bis 87203 mit 8721 und 8722, ohne Anpassung
an die Pilotergebnisse. Pro Start alle 15 Bedingungen. Untergruppen
teilen einen Netz- oder Umweltseed und sind keine unabhängigen
Bildstichproben.

1. Primär wird die Wirkung bei konstantem Budget je Quelle in
   `carry` geprüft. Pro Hauptprobe Zuordnung der Teilantwort exakt
   1 ms nach Anregung zu einer der sieben vollständigen Antworten
   derselben Sitzung durch strikt höchsten positiven Jaccard-Wert.
   Bei jeder der sechs Replikationen mindestens vier von sieben
   korrekt und mindestens zwei mehr als sowohl Referenz als auch
   durchmischte Kontrolle. Keine nachträgliche Auswahl des besten Arms.
2. Technische Bedingung für interpretierbare Hauptvergleiche sind
   gleiche Rezeptorladung, 16 bzw. 12 direkt aktive Zellen je Probe,
   gleiche Kontaktzahl und Gradfolge sowie die genannten Gewichts-
   und Raumkontrollen. Gleiche Prüfungen im Zusatzblock mit eigenem
   Ladungsvergleich. Fehler, ungültige Zuordnungen oder Ressourcen-
   abbrüche offenlegen.
3. Mechanistische Vorhersage für `strong` mit g = 8. Bei k = 2 kann
   keiner der gewählten Empfänger drei direkte Beiträge erhalten.
   Keine Entladung dieser Empfänger bei +1 ms erwartet. Die Annahme
   geringer Restanregung ist separat zu beachten. Sonstige Ziele
   bleiben möglich. Die übrigen g vergleichen wir deskriptiv.
4. Eine räumliche Vorstruktur könnte zusammenhängende Eingaben stark
   begünstigen. Daher die getrennte Zusatzprüfung mit verteilten
   Reizen und der Vergleich zur eingefrorenen Variante. Eine Leistung
   bereits im eingefrorenen Netz trägt keinen Nachweis von Lernen.

Die Rohdaten verbleiben in `DebianEntwicklung/Sensor-transfer-01`.
Linux-CPU, höchstens zwei gleichzeitige Läufe mit je 1.600 MiB
Adressraum, 90 s Wandzeit und reduzierter Priorität. Vollständiges
deterministisches Replay, Kosten je Start separat, kein Eingriff in
die VM und keine Änderungen am Kern.
