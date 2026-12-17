# Zeitlich gestaffelte Übertragung lokaler Korrespondenzimpulse

Vorab festgelegter Ausgangspunkt ist `8d218ba91ea6cdf39b8ecaf040ad858f34515f61`.
Die bisherige Schaltung liefert je lokalem Feld und Richtung einen Schwellenimpuls
aus gleichzeitigen Korrespondenzen. Zu prüfen ist, ob deren Anzahl mit lokaler
zeitlicher Staffelung an denselben Feldzellen unterscheidbar bleibt. Die beiden
nativen Bewegungsklassen entsprechen weiterhin einem beziehungsweise zwei
horizontalen Rezeptorabständen. Weder Kamerabewegung, Merkmalsidentität eines
Objekts, Tiefe noch die externe Einstufung werden eingespeist.

| `relay` | Ankunft an den Feldern | Stärke erregend / hemmend | Zeitkonstante / Refraktärzeit |
| --- | --- | --- | --- |
| `legacy` | Gemeinsam nach 600 µs | 0,22 / 0,24 | 800 / 1.000 µs |
| `simultaneous` | Gemeinsam nach 600 µs | 1,25 / 0,10 | 40 / 30 µs |
| `serial` | Versetzt nach 600–6.560 µs | 1,25 / 0,10 | 40 / 30 µs |

Der Versatz hängt nur vom relativen horizontalen Mittelpunkt, der relativen
Rasterzeile und dem signierten Kanal im bereits vorhandenen Feldradius ab.
Innerhalb einer Offsetklasse und Richtung gibt es höchstens 5 × 5 × 6 Plätze,
mit je 40 µs Abstand. Für jede Korrespondenz folgt die hemmende Kopie mit
derselben lokalen Phase wie die erregende Ankunft. Die Spiegelzelle behält
ihre 100 µs Zuleitung. Alle Arme verwenden dieselben Zell- und Kontaktmengen.
Die beiden neuen Arme unterscheiden sich ausschließlich im Ankunftsversatz.
Die optionale Transduktion verändert keine Eingaben, keine vorgelagerten
Richtungssignale und keine Gewichte während des Versuchs. Die nachgeschalteten
gemeinsamen Meldungen bleiben bestehen. Die primäre Prüfung erfolgt an den
lokalen `fast`- und `slow`-Feldspikes, da die gemeinsame Meldung mehrere Felder
auf denselben Zeitpunkt abbilden kann.

Der synthetische Test platziert für beide Bewegungsklassen jeweils mehrere
örtlich benachbarte, gleichzeitig eintreffende Korrespondenzen. Beide neuen
Arme müssen an jedem Zielfeld dieselbe erregende und hemmende Paketanzahl
erhalten. Ohne Staffelung liefert diese Eingabe höchstens eine Antwort je
Feld und Richtung. Mit Staffelung soll jede erregende Ankunft in der Prüfung
eine Feldantwort auslösen. Zusätzlich prüft ein Vergleich mit dem alten
Programm das unveränderte Standardprotokoll. Eine separat ausgewertete
physische Prüfung verwendet dieselben ungefilterten nativen Impulse je
Bildpaar in allen drei Armen und analysiert die tatsächlich vom Feld
weitergegebenen Ereignisse. Eine Staffelung kann die im Eingang vorhandene
Rangordnung besser erhalten. Die Lösung von Mehrdeutigkeiten des Bildsignals
oder das Lernen von Tiefe ist eine eigene Fragestellung.
