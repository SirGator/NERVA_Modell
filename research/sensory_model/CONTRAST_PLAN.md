# Lassen sich ruhende Zeichen mit lokaler Gegenhemmung schützen?

Bei [ruhenden Debian-Bildern](field_debian.md) blieben mit acht
hellen Randpixeln nur 1 von 63 Mustern erhalten. Bei Bewegung
gelang die Entfernung der Störung in allen 63 Bildern. Für den
ruhenden Fall testen wir eine zusätzliche Schaltung mit den
vorhandenen erregenden und hemmenden Zellen.

## Auswahl an bekannten Bildern

Eine offene Vorrechnung untersuchte die lokale Dichte
gleichgerichteter, starker Kontraste an den 63 Debian-Bildern
sowie den 96 bereits verwendeten Buchstaben. Bei ausreichend
vielen starken Nachbarn kann ein kompakter Fleck eine Hemmung
auslösen. Starke Nachbarn im nächstäußeren Ring schwächen diese
Hemmung, um längere Striche durchzulassen. Wir sahen dabei
bereits die Ergebnisse für sechs bis neun Pixel links, für
Längsstreifen und für einen entfernten Block aus 16 Pixeln.

Wir wählen für die Simulation einen mittleren RGB-Kontrast ab
180, mindestens sieben starke Impulse einschließlich der Mitte
und gleich starke Gewichte der Nachbarn im inneren und äußeren
Ring mit entgegengesetztem Vorzeichen. Bei der Auswahl einer
Verschiebung hemmen wir diesen Weg. Der Vergleich umfasst die
Schaltung ohne wirksamen Ausgang, eine ohne äußeren Ring, eine
ohne Abschaltung bei Bewegung und eine mit niedrigerer Schwelle
für die Anzahl der Impulse. Alle haben gleich viele Zellen
und Kontakte. Die gelernte Bewegungsvorhersage bleibt erhalten.

## Welche Störungen übertragen sich?

Im Hauptvergleich untersuchen wir ohne Cursorbewegung kompakte
Flecken auf allen vier Seiten des ursprünglichen Cursorfeldes.
Ein Fleck belegt ein Quadrat von drei mal drei Pixeln mit einer
freien Ecke. Auf jeder Seite liegt die freie Ecke in einer
anderen Richtung. Die Mitte der berührten Kante wird dem
Cursorfeld aus den Aufnahmen entnommen. Die Bildänderung des
Flecks beträgt 206 in jedem Kanal. Diese Kombinationen wurden
in der Vorrechnung nicht ausgewertet.

Vor der Prüfung fordern wir bei der gewählten Einstellung
mindestens 90 % vollständig richtige Felder über alle vier
Seiten je Bildsammlung. Überdies müssen alle sauberen Bilder
sowie alle bisher mit acht hellen Randpixeln bei Bewegung
erhaltenen Bilder vollständig erhalten bleiben. Die Anzahl
der tatsächlich entfernten Zusatzpixel und der verlorenen
Zeichenpixel wird getrennt berichtet. Erfolg verlangt das
gesamte richtige Bildfeld und beide gemessenen Elektrodenmengen.

Wir prüfen auch einen Kontrast knapp unter 180, ein Rechteck
aus zweimal vier Pixeln, einen langen Strich und 16 entfernte
Pixel. Die Ergebnisse beziehen sich auf feste Eingangsbilder
und Störformen. Auch ein absichtlich gezeichnetes kompaktes
Zeichen könnte unter die Hemmung fallen. Diese Grenze prüfen
wir zusätzlich an einem isolierten ausgefüllten Quadrat.
