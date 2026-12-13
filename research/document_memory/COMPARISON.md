# Gleiche ausgewählte Quellen für zwei Leser

Ergänzung nach der Hauptauswertung. Dieselben 48 GermanQuAD-Fragen
wie im [zuvor festgelegten Vergleich](../passage_memory/COMPARISON.md),
eine pro Artikelschlüssel. Für 44 Fragen stimmt die von NERVA
gefundene Quelle mit der früher vorgegebenen überein. Hier bleibt
auch die Eingabe für das Sprachmodell identisch. Für die anderen
vier Fragen erhält Qwen2.5-Coder 7B genau den Absatz aus der
eingefrorenen NERVA-Entscheidung mit höchstens acht Lesevorgängen.
Die Schaltung liefert die Quelle, dem Sprachmodell wird keine
vorgeschlagene Antwort gezeigt.

Es gelten der ursprüngliche Wortlaut der Anweisung, 8 192
Kontextplätze, Temperatur 0, Startwert 71 und höchstens 256 neue
Tokens. Eine unvollständige Ausgabe geht als leer in die Wertung
ein. Es gibt keine nachträgliche Bearbeitung. Maßstab ist der
Wort-F1 auf allen 48 Fragen mit denselben Referenztexten wie zuvor.
Der Vergleich gilt für dieses lokale Modell mit dieser Suche. Er
prüft weder einen eigenen Abruf des Sprachmodells noch die
Leistungsgrenze aktueller Systeme.
