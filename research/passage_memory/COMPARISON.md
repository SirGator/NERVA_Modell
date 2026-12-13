# Kleine direkte Gegenprobe auf denselben Sachfragen

Noch vor der Testauswertung der beiden Leser wird eine lokale
Vergleichsserie festgelegt. Eine Frage pro Artikel, um lange Blöcke
mit nahezu identischem Inhalt zu vermeiden. Die ersten 48
Artikelschlüssel nach SHA-256 über „5233:“ und den Schlüssel,
jeweils die Frage mit dem kleinsten SHA-256 der dezimalen ID.
Alle verfügbaren Antworten der ursprünglichen Annotationen werden
später wie beim Haupttest berücksichtigt. Gleicher Text, gleiche
Frage und gleiche Normalisierung für alle drei Leser.

Qwen2.5-Coder 7B erhält die ganze Passage und die Anweisung, einen
wörtlichen zusammenhängenden Ausschnitt zurückzugeben. Temperatur 0,
Startwert 71, 8 192 Kontextplätze, höchstens 256 neue Tokens.
Jede Anfrage ohne vorherige Unterhaltung. Keine nachträgliche
Korrektur, auch wenn Erklärungen oder Anführungszeichen erscheinen.
Unvollständig generierte Antworten werden als leere Antwort gewertet.
Modellgewichte und Server sind lokal, ohne Cloudzugriff. Kein Training
auf den 48 Texten. Das Vorwissen des Modells ist nicht kontrolliert.

Diese Stichprobe gewichtet Artikel anders als der Haupttest. Sie
vergleicht die vorhandenen Systeme unter verschiedenen Trainingsbedingungen
und stellt keinen Vergleich mit der gesamten heutigen Modellklasse dar.
