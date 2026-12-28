# Lokale Regulation bei stummen Ausgängen

Bei der [Prüfung der Reihenfolge](refinement_order.md) blieb in 3.390
von 5.421 einzelnen Fehlversuchen die benötigte Ausgabezelle stumm.
Wir testen die [bei Token verwendete Korrektur](https://github.com/SirGator/Nerva-Token/blob/e13f20f/docs/benchmarks/direct-local-offset.md)
auf den vier spikenden Ausgabezellen im gemeinsamen Framework. Die
direkt gereizten Eingänge behalten ihren bisherigen Grundstrom.

## Lokale Zellregel

Alle Bedingungen verwenden die bisherige Bildung und Erhaltung der
Pfade nach 64 Paaren und die gewählte zentrierte Synapsenanpassung
mit Rate 0,01 während weiterer 16 Zyklen zu je 16 Paaren. Änderungen
am Grundstrom erfolgen nur am jeweiligen Zyklusende, gleichzeitig
mit den neuen Gewichten. Die neue Regel nutzt die frischen Spuren
der jeweils eigenen Zelle während Bild f und Folgesymbol z. Keine
Zelle kennt ein Bildmerkmal, die erwartete Benennung, andere
Ausgabewerte oder den Erfolg der letzten Antwort.

    b = intrinsischer Strom · Membranzeit in Sekunden
    b' = clip(b + Rate · Mittel(Sollwert − f), −0,5, +0,5)

Als Sollwerte vergleichen wir 0,5 · z, z und 1,5 · z sowie die
konstanten Vorgaben 0,2 und 0,35. Die Konstanten sind externe
Aktivitätsziele als Vergleich. Die ersten drei Varianten verwenden
nur die eigene Aktivität in beiden Fenstern. Raten 0,03 und 0,15.
Die Schwelle liegt bei 1. Der Grundstrom allein kann beim gewählten
Betrag ein ruhendes, isoliertes Ausgabeneuron nicht dazu bringen,
die Schwelle zu erreichen. Für jede Anpassung wird bis zum Ende
des Zeitfensters unter dem vorherigen Strom integriert.

## Auswahl und Prüfung

Entwicklungsgraphen 15311 bis 15320, Bestätigung 15321 bis 15340.
Die umgekehrte Reihenfolge gilt für alle drei Phasen in beiden
Gruppen. Sie hatte bisher die niedrigere mittlere Leistung.
Zusätzlich zu den zehn Bedingungen messen wir die alte Regel ohne
Stromanpassung. Auswahl unter den zehn nach Punkten, vollständigen
Bildern, einzelnen Treffern, dann kleinerer Rate und obiger
Sollwertreihenfolge. Wir messen auch die Stille der richtigen Zelle.

Auf den neuen Graphen wiederholen wir die Messung der gewählten
Variante und der alten Regel ohne Stromanpassung. Beim Test vergleichen
wir ihre Grundströme mit null und dem Mittelwert über vier Ausgänge bei
festen Gewichten. Wie bisher sperren wir die neuen E- und I-Pfade
separat. Wir vergleichen mit fehlender Bildung, gleicher
Quellpolarität bei zufälliger Wahl und unabhängiger Beschriftung.
Die Zahl der ausgegebenen Symbole oder ihre Häufigkeit wird nicht
nachträglich korrigiert.

Kriterien wie im [vorigen Versuch](refinement-protocol.md). Mindestens
672 vollständige Bilder, mindestens 240 mehr als die drei letzten
Kontrollen. Zum Verfahren ohne Anpassung des Stroms mindestens 96
Punkte Gewinn, Siege auf mindestens 14 von 20 Graphen und mindestens
gleich viele Einzelantworten. Gegenüber dem einheitlichen Grundstrom
mindestens 48 Punkte Gewinn und 14 siegreiche Graphen.
