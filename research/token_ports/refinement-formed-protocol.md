# Kann das Netz die Wirkung kurzer Impulsfolgen am neuen Kontakt selbst begrenzen?

In der [vorherigen Prüfung](refinement-release.md) lag die Gewichtssumme
der neuen Kontakte im statischen Modell bei allen 640 Symbol-Eingängen
über 1,499, bei den Ausgängen in sieben Fällen. Auch das im visuellen
Bereich abgeschwächte Netz erreichte diese Grenze bei allen Eingängen
und bei nur fünf Ausgängen. Wir prüfen, wie sich schnelle lokale
Änderungen an den neu gebildeten Synapsen auf den Lernerfolg auswirken.

## Unveränderte Bildung, vier Orte der Freisetzung

Grundgraph, 64 Lernpaare, Nachbarregel, 256 weitere Paare mit gemischtem
Licht 210/255, Zuordnungen, vier Prüfhelligkeiten und Bewertungsfenster
wie in der [Lichtreihe](refinement-order-light-protocol.md). Keine
kurzfristige Abschwächung am visuellen Eingang. Die vier Eingriffe
nach der Bildung verwenden denselben Graphen mit denselben neuen
Kontakten. Wir variieren die Erholungszeit der neuen Synapsen mit
Nutzung 1 und ohne Fazilitation. Alle übrigen bleiben unverändert.

* input betrifft die neuen erregenden Kontakte zu den vier
  Symbol-Eingängen.
* output betrifft die neuen erregenden Kontakte zu den vier Ausgängen.
* excitation betrifft alle neuen erregenden Kontakte.
* all betrifft alle neuen erregenden und hemmenden Kontakte.

Das Profil bleibt über die Übungs- und Prüffolge aktiv, auch während
der Pausen und Zeichen. Die lokale Wahl der Quellzellen bleibt gleich.
Ihre spätere Gewichtsänderung hängt weiterhin von den tatsächlichen
Spuren ab. Die Einrichtung eines Profils und die nachfolgenden
Gewichtsanpassungen dürfen den gerade laufenden Zustand der übrigen
Kontakte nicht verändern.

## Auswahl und Bestätigung

Auf 22321 bis 22330 kreuzen wir die Orte in obiger Reihenfolge mit
den Zeitwerten 4, 8, 12, 16, 24 und 32 ms. Die statische Referenz läuft
mit. Auswahl unter den 24 Eingriffen zuerst nach vollständigen
Positionen, dann Einzelantworten, bei Gleichstand nach Ort und
anschließend aufsteigender Zeit. Die Referenz bleibt auch bei
schwacher Vorauswahl der Vergleich für die Prüfung.

Auf 22331 bis 22370 vergleichen wir für die gewählte Zeit alle vier
Orte mit der Referenz. Für den Gewinner messen wir zusätzlich die
Wirkung des Profils nur beim Lernen oder nur während der Prüfung,
zufälliger Quellen gleicher Polarität, sowie getrennter Sperren
aller neuen E und I beim aktuellen Prüfbild. Die Kriterien entsprechen
der [vorherigen Prüfung](refinement-release-protocol.md). Ein Vorteil
gegenüber der Referenz bzw. jeder beschränkten Einsatzzeit erfordert
384 zusätzliche vollständige Positionen von 7.680, positive Differenz
auf mindestens 26 Graphen und höchstens 76 verlorene Positionen auf
den beiden mittleren Lichtstufen zusammen. Bei den Kontrollen der
Quellwahl und der Sperren genügen 384 zusätzliche Positionen und
26 positive Graphen. Die übrigen Orte bei gleicher Zeit und die
Änderungen der Gewichtssummen dienen der Diagnose.
