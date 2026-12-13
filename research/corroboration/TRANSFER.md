# Vorabfestlegung · Übertragung auf Bildurteile

Der Textversuch ist bereits bekannt. Dort erreichte die adaptive
Rückfrage auf 800 Paaren 736 Treffer mit 1 751 von 8 000 möglichen
Urteilen. Das rechtfertigt eine unabhängige Gegenprobe.

Die zweite Aufgabe nutzt die [Bluebird-Urteile](https://github.com/welinder/cubam/tree/public/demo/bluebirds)
von [Welinder et al.](https://papers.nips.cc/paper_files/paper/2010/hash/0f9cafd014db7a619ddb4276af0d692c-Abstract.html).
Anzahl, Dateiformat und vollständige Abdeckung durch 39 Personen
sind geprüft. Hierzu liegt noch keine Leistungsauswertung vor.
Die Eingabe umfasst nur die Berichte zur Bildklassifikation.
Die Bilder selbst sieht das Netz nicht.

Unverändert bleiben der Rang nach lokalem Gewichtsunterschied,
die Orientierung, der Vergleich mit zufälliger Auswahl, die Rückfrage
bei Widerspruch, die fünf Gruppen mit SHA256 auf der Kennung und
die gemeinsame Auswertung einschließlich aller Fehler.
Jede der 108 Bildkennungen bildet eine Gruppe für die Wiederziehung.
In der Lernphase bleiben nach Auslassen einer Person 38 Urteile.
Bei Gleichstand der übrigen 38 entfällt das jeweilige Lehrereignis.
Hauptvergleich ist der Trefferunterschied zur zufälligen Reihenfolge
mit demselben Nachfragen. Die Mehrheit aller 39, der einzelne
erstplatzierte Kanal und eine einfache Ordnung nach geglätteter
Übereinstimmungsrate mit den übrigen dienen als Kontrollen.
Diese letzte Kontrolle wird auch bei den Texturteilen ergänzt.
Sie prüft, ob die zwei getrennten Meldungsrichtungen nötig sind.

Eine weitere Kontrolle nimmt zufällig genau so viele Urteile
wie der adaptive Ablauf, je Fall zwei oder drei. Bei zwei
unterschiedlichen Stimmen bleibt die erste. Da die Zahl erst nach
Kenntnis der aktiven Abfrage vorliegt, ist das eine Diagnose.
Die voll beobachtete offen zugängliche Tabelle simuliert die
Rückgaben. Zahl der Lernmeldungen und der Prüfmeldungen getrennt
angeben. Für die spätere Verwendung wären stabile Herkunftskanäle
und Daten zur Einübung erforderlich.
