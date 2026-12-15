# Baby-0 · Zeitfenster und Ressourcen

Die beiden physischen Referenzläufe umfassen je 6000 Takte. Für alle
drei Gäste gilt eine nominelle Hostperiode von 100 ms. Der erste
Vergleich erfolgt nach 600 Takten, der zweite nach 6000. Für die
Fortsetzung bis 864000 werden nur Verlaufsmessungen berichtet. Abbrüche
werden samt Grund festgehalten. Der nächste Start erfolgt höchstens ab
einem geprüften Paar aus Gast und Modell. Maximal 6 GiB und 300 %
CPU pro Gast einschließlich Adapter, 40 Stunden Hostlimit.

## Zusatzprüfung nach dem ersten Minutenfenster

Im ersten Start 86010 × 8610 sahen wir bei joint 191 Blockaden unter
373 Bewegungen und nur drei betätigte Funktionen, bei frozen 111 unter
380 und vier, bei random keine unter 351 und sieben. Dies ist ein
negativer Transferbefund. Die Zuordnung zu Schirmrändern könnte stark
von der anfänglichen Richtungsasymmetrie abhängen.

Auf drei neuen, vorab gepaarten Starts 86401 × 8641, 86402 × 8642,
86403 × 8643 jeweils 600 Takte mit joint, frozen und random. Gleiches
Programm, keine Übernahme. Bericht je Start über Blockaden je Bewegung
und je Takt, Anteil häufigster Richtung, Links-Rechts- und Oben-Unten-
Differenz, tatsächlich betätigte Kacheln und neue Bilder. Nur ein
durchgängig niedrigerer Blockadeanteil bei mindestens gleicher
Funktionszahl wie beide Kontrollen in jedem der drei Starts wäre ein
positives Transfersignal. Kleine gepaarte Zusatzmessung. Keine
nachträgliche Vermischung mit dem ersten Start oder den Rasterserien.

## Explorative Verlaufsdiagnostik ab erstem gemeinsamem Sicherungspunkt

Vor dem ersten 6000er-Abzug zusätzlich festgelegt. Alle 6000 Takte
kann ein lesender Prozess aus dem gespeicherten Graphen je Motorpol die
Antwort 1,5 ms nach einer isolierten Aktionskopie erheben. Hintergrund
abziehen, alle Ausgänge der Kopiezelle mit dem Schnitt am benachbarten
Kanal vergleichen. Rohmengen, Jaccard-Abgleich mit der gleichen
Kopiezelle des ersten 6000er-Abzugs und Eindeutigkeit gegen die übrigen
sechs messen. Nur nichtleere Antworten mit leerem Schnitt und identischer
Antwort beim Kontrollschnitt als stabilen Referenztyp zählen. Zusätzlich
Zeitverlauf der Randversuche, neuen Bildhashes, Wiederholungen und
Kacheln protokollieren. Gespeicherte Bildschirmbilder sind keine
Klassenschablonen. Konstante oder geänderte Kopieantworten belegen
weder eine spezifische Gedächtnisleistung noch ihre Bedeutung.
