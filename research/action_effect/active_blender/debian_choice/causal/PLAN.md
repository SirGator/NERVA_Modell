# Welcher neuronale Pfad löst den Randwechsel aus?

In beiden bereits ausgewerteten Lernläufen verließ NERVA den neu erreichten Rand in Schritt 21 erstmals. Die damalige Gegenrichtung gewann ohne sichtbaren Spike des Opponenten. Die genauere Prüfung fragt, ob Rückweghemmung oder Wirkungsabruf die Wahl im jeweiligen fortgesetzten Zustand bestimmt.

Das Protokoll rekonstruiert alle 64 freien Entscheidungszustände aus dem unveränderten Archiv `452a4b6f00af03005d40164ae6f464382f2b6e8fd80fec0eaffc0378c18b3d36`. Der vorhandene native Host hat SHA-256 `3ab6834b476ebc2bda2c37c84f0cbddf54a94605d782f8c327569d1c4cf5946d`. Vier diagnostische Kopien desselben Zustands erhalten das identische tonische Bild. Der Hauptpfad schreibt nur seine ursprüngliche quittierte Aktion und reale Rückmeldung fort.

- Referenz mit tatsächlichem Vorgänger und vollständigem Gewebe.
- Ausschalten der motorischen Hemmkontakte vom Opponenten zum Motorquorum mittels bestehendem `relay: false`. Die gespeicherte Vorgängerwirkung bleibt erhalten.
- Leere Vorgängerwirkung unter derselben Motorkopie.
- Vorzeichenwechsel der Vorgängerimpulse bei gleicher Adresse bis auf das Vorzeichenbit, gleicher Zeit und gleicher Motorkopie.

Jede unveränderte Kopie muss sämtliche archivierten Merkmals- und Motorantworten bei abgesehen von der Protokollmarke identischem Inhalt wiederholen. Keine Kopie setzt Gewichte des laufenden Graphen. Primär wird der erste reale Randwechsel beider Lernläufe in Schritt 21 untersucht. Zweitens werden für alle 64 Zustände Wahl- und Quorumsänderungen, gewonnene oder verlorene Bewegungsmöglichkeiten und der unmittelbare Rückweg gezählt. Die Umgebungseffekte von Alternativtasten werden aus der fünfstufigen Bildgeometrie extern berechnet. Geänderte Wahlen bleiben unbetätigte Gegenproben. Ein Verhaltenseffekt über mehrere Entscheidungen erfordert einen neuen physischen Lauf.
