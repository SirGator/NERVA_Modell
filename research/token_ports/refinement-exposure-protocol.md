# Wo entstehen die Ausfälle bei schwachem Licht?

Der [Eingriff an den gewachsenen Kontakten](refinement-formed.md)
hatte wenig Einfluss auf das Ausbleiben der Zielspikes bei dunklen
Bildern. Die bestehende [Belichtungsregel](../../Modell/src/model/sensory/exposure.rs)
passt bereits vor der Impulserzeugung die Kanalraten an die bisherige
Helligkeit im jeweiligen Gebiet an. Das ist eine Kontrolle an der
Eingabe. Sie enthält eine vorgegebene Verstärkungsregel. Ein Gewinn
wäre kein Nachweis für eine selbstorganisierte neuronale Regelung.

## Vier Kombinationen und Zeitpunkt der Änderung

40 neue Graphen 22371 bis 22410. Pro Graph und Zuordnung gelten
die [bisherigen Reize](refinement-order-light-protocol.md) mit
210/255 gemischt, ursprünglichem Eingangsfaktor 2 und der identischen
Nachbarregel. Gleiche 512 innere Zellen und Symbolports. Es gibt
weder eine Auswahl unter mehreren Zeiten noch eine Änderung der
Übungsmasken.

1. Unveränderte Referenz.
2. Kurzfristige synaptische Abschwächung an der visuellen Projektion
   mit voller Nutzung und 6 ms Erholung, wie im [früheren Versuch](refinement-release.md).
3. Belichtungsregel vom ersten Bild an.
4. Beide Mechanismen vom ersten Bild an.

Bei der dritten Variante messen wir außerdem die Sperrung der neuen
erregenden bzw. hemmenden Kontakte während des aktuellen Bildes und
zufällige Quellwahl gleicher Polarität je Empfänger. Eine weitere
Kontrolle aktiviert die Belichtungsregel erst am Übergang in die
Prüfung der statischen Referenz. Ihre Struktur und Gewichte bleiben
gleich. Der Helligkeitszustand wird bei dieser späten Aktivierung
durch die letzte Helligkeit des Encoders initialisiert, bei früher
Aktivierung steht bereits der ganze Verlauf zur Verfügung.

## Entscheidung

Primär vergleichen wir Bedingung 3 mit 1 sowie 4 mit 2. Ergänzend
vergleichen wir 4 mit 3 sowie 3 mit dem späten Einsatz. Wir verlangen
jeweils 384 zusätzliche vollständig gelöste Positionen von 7.680,
positive Differenz auf mindestens 26 der 40 Graphen und höchstens
76 verlorene Positionen auf den mittleren Stufen zusammen. Bei den
Kontrollen der Quellwahl und der Sperren genügen die ersten beiden
Bedingungen. Die Änderung der Anzahl ausbleibender Zielspikes und
der mitfeuernden Ausgänge pro Helligkeit dient der Diagnose. Alle
Bedingungen werden separat berichtet.
