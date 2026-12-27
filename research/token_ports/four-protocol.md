# Vier Zeichen und überlappende Bilder

Die bisherigen [zwei Bildhälften](README.md) ließen sich bereits anhand einer einzelnen Hell-Dunkel-Differenz trennen. Nun kommen oben und unten hinzu. Je zwei benachbarte Regionen überlappen sich. Wir prüfen, ob auf demselben Ausgangsgraphen je nach Erfahrung jedes von vier Ausgangsneuronen dieselbe Bildklasse eindeutig anzeigen kann.

## Versuchsablauf

Wie beim [kontinuierlichen Versuch](continuous-protocol.md) laufen alle Reize und die Kontaktbildung pro Zuordnung ohne Neustart. Wir übernehmen die 512 Verarbeitungszellen, die anatomische Auswahl der Portpaare nach lokaler Abdeckung und einer vorhandenen Verbindung ab Gewicht 0,25. Diesmal nehmen wir die ersten vier disjunkten Paare. Wir behalten alle Startwerte bei, auch bei schlechter Ausgangslage. Falls weniger Paare verfügbar sind, brechen wir den Lauf ab.

* Die Klassen 0 bis 3 bezeichnen links, rechts, oben und unten. In der 8 × 8 großen Fläche bleiben pro Bild 28 Pixel hell. Bei den horizontalen Hälften wird eine Spalte ausgelassen, bei den vertikalen eine Zeile.
* Wir verwenden vier getrennte Durchläufe mit identischem Graphen. Der Bildklasse c folgt das Token (c + Verschiebung) modulo vier, mit Verschiebungen 0 bis 3. Es gibt keine Lernvorgabe am Ausgang.
* Ein Zyklus ist `0010203112132233`. Einschließlich der Zyklusgrenze kommt jeder mögliche Übergang genau einmal vor. Die Entwicklung verwendet diese Folge, die Bestätigung die rückwärts gelesene Folge. Das Training umfasst vier Zyklen, der Test drei weitere. Zwischen den Bildern der Lernphase gibt es keine Zusatzpause.
* Beim Lernen folgt auf 48 ms Bild ein 50-ms-Fenster mit neun Impulsen am zugehörigen Eingangsneuron und schwarzem Bild. Jede Klasse hat pro Zyklus vier Bilder in der Reihenfolge (0, 210), (0, 255), (1, 210), (1, 255) aus Auslassung und Helligkeit. Beim Test gibt es nur Bilder für je 50 ms, mit den Auslassungen 2 bis 7 in aufsteigender Folge und pro Auslassung beiden Helligkeiten 190 und 235.
* Die lokale Kovarianzregel bekommt insgesamt 64 frühe und späte Beobachtungspaare. Sie darf anschließend pro Runde je Port höchstens einen Kontakt ergänzen. Während des Tests bleiben die Kontakte fest.
* Die Referenz sieht dieselben Reizpaare ohne neue Kontakte. Eine weitere Kontrolle erhält gleich viele zufällige Quellen für dieselben Zielneuronen pro Runde. Bei unabhängiger Beschriftung wird zusätzlich die Zyklusnummer 0 bis 3 zum Token addiert. Damit folgt auf jedes einzelne Lernbild jedes der vier Tokens genau einmal. Auch die Zahl der Präsentationen je Token bleibt gleich.

## Vorab festgelegte Auswertung

Ein Treffer erfordert ein **striktes Maximum** der Ausgangsspur am korrekten Neuron und mindestens **einen neuen Spike** dieses Neurons während des Bildes. Die Hauptmetrik verlangt vier solche Treffer bei identischem Bild und allen vier Zuordnungen. Wir berichten außerdem die Einzelgenauigkeit, den reinen Spurvergleich, die Verwechslungen und die Wirkung des vorangegangenen Bildes. Ein Gleichstand ist ein Fehlschlag.

Mit den zehn Graphen 15071 bis 15080 vergleichen wir 8 oder 16 Runden und 0 oder 50 ms Schwarzbild vor jedem Testbild. Wir wählen die meisten vollständigen Vierertreffer der gelernten Variante. Bei Gleichstand bevorzugen wir die kürzere Pause, dann weniger Kontakte. Die zwanzig neuen Graphen 15081 bis 15100 sehen nur diese Konfiguration. Wir werten einen Erfolg ab 70 % vollständigen Vierertreffern und mindestens 25 Prozentpunkten Abstand zu jeder Kontrolle. Die Einheit für einen unabhängigen Wiederholungsversuch ist der Graph. Es handelt sich um visuelle Klassenzuordnung mit festen neuronalen Ports. Freier Spracherwerb lässt sich daraus nicht ableiten.
