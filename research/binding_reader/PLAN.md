# Zeitliche Bindung von Anfang und Ende eines Zitats

Festlegung am 12. Dezember 2026 vor dem ersten Training. Der
[Seitenversuch](../visual_reader/RESULTS.md) zeigte Antwortwechsel
trotz wörtlich erhaltener Referenz. Hier variieren wir die Verarbeitung
des Texts bei unverändertem Bildeingang. Ist ein aktiver Anfang für
die Wahl eines späteren Endes nützlich?

## Bedingungen

* Grundlage ist der deutsch vortrainierte Diskriminator
  [GELECTRA-base](https://huggingface.co/deepset/gelectra-base),
  Stand `bda804fa52cf5c8205159fb622a436291f88b38f`. Die Vortrainingsaufgabe
  entfällt. Alle Encodergewichte lernen mit. Die Antwortgewichte
  werden neu initialisiert. Dieselben 10 541 GermanQuAD-Fragen zum
  Lernen und 977 zur Wahl der Epoche wie bei den älteren Lesern.
* In der ersten Bedingung verwenden wir zu jedem möglichen Zitat
  die Summe der beiden Randströme. In der zweiten wirken zusätzlich
  16 begrenzte Anfangsströme mit vorzeichenbehafteten Endgewichten
  zusammen. Je vier verwenden Zeitkonstanten von 4, 16, 64 und 256
  Textschritten. Ihr Beitrag ist die Summe der Produkte der
  verbleibenden Anfangspotenziale und der Endgewichte geteilt durch
  vier. Auswahl und unabhängige Nachrechnung nutzen dieselben Eingaben.
* Gleiche Reihenfolge, Anfangsgewichte, Eingabelänge bis 512
  Unterwörter, lange Texte in überlappenden Fenstern mit Schritt
  höchstens 160. Alle zusammenhängenden Ausschnitte im Fenster
  sind zulässig. Enthält ein Fenster keinen vollständigen
  Zielausschnitt, ist die zusätzliche leere Alternative das Lernziel.
  Bei der Antwort gewinnt das größte Übergewicht über diese
  Alternative, da die Aufgaben eine Antwort verlangen.
* Beide verwenden einen gemeinsamen Verlust für das ganze Zitat
  und zusätzliche Verluste für beide Grenzen. Drei Durchgänge,
  AdamW, maximale Lernrate 0,00003, zehn Prozent Anstieg, danach
  linear fallend, Startwert 11301. Die je beste Epoche nach
  Entwicklungs-Wort-F1 gewinnt, bei Gleichstand die frühere.
  Eine zusätzliche Kontrolle lässt beim fertigen gekoppelten
  Leser die zeitliche Verbindung weg. Sie misst den unmittelbaren
  Effekt und ersetzt kein eigenes Training.
* **Hauptprüfung** sind die 1 190 deutschen Fragen aus
  [XQuAD](https://github.com/google-deepmind/xquad), erstmals in dieser
  Versuchsreihe. Primär ist die Differenz im mittleren Wort-F1
  zwischen dem gekoppelten und dem getrennt trainierten additiven
  Leser bei gegebenem Absatz. Gepaarte 95-Prozent-Intervalle aus
  2 000 Ziehungen ganzer Artikel mit Zurücklegen, Startwert 11311.
  Außerdem berichten wir exakte und wörtliche Treffer, Wechsel
  und den Abstand zum bisherigen gemeinsamen Leser.
* Nebenprüfungen auf bekannten Daten sind die 2 204 GermanQuAD-Fragen,
  die 4 517 deutschen MLQA-Testfragen und die unveränderten
  Adwaita-Abschriften des Seitenversuchs. Der bereits festgelegte
  [Vergleich mit Qwen](../visual_reader/COMPARISON.md) verwendet die
  identischen 48 Abschriften und gespeicherten Modellantworten.
  Das [Projektmaß](../passage_memory/measure.py) bleibt durchgehend
  gleich. Keine Wahl einer Regel anhand der Testwerte.

Die Wirkung eines anderen Encoders, des gemeinsamen Trainings und
der neuen Aufteilung in Unterwörter lässt sich im Vergleich mit
dem älteren Leser nicht trennen. Der Vergleich der beiden neuen
Bedingungen isoliert den zusätzlichen Auslesemechanismus beim
gleichen Lernverfahren. Es gibt nur einen Startwert. Die
Übertragung ist auf Fragen nach Zitaten in gegebenen Texten
beschränkt.
