# LR-0084 · Lokale Signalweiterleitung

Festlegung vor der Kalibrierung. [LR-0081 bis 83](../LINK_ROBUSTNESS.md)
ergaben im dichten Netz trotz 143 von 144 richtigen Einzelübergängen
keine vollständige der 48 überlappenden Ketten. Zwei aufeinander
bezogene Fragen folgen dem [ursprünglichen Plan](../LINK_NEXT.md).

## 1. Bedeutung der Ausgangsmasse

Von der Kalibrierung unabhängige Starts 84001–06 × 8401–04 und
84011–16 × 8411–14, vier gemeinsam gelernte Zuordnungen je Sitzung.
Je Serie 24 Sitzungen, 96 Fälle. Aufbau von
[DenseTransfer](../dense_transfer/PLAN.md), k=128 und vier gemeinsame
Orte auf allen Stufen. Gewichte 2,08/128, unveränderte Paar-STDP,
gegebene Abstände und Zeitfenster. Abschließende synaptische Beträge
und Grade aller 256 Quellen aus der vollständigen nativen Ausgabe
berechnen. Messung ausschließlich nach Ende des Lernens.

Von der gemessenen Y-Welle der vollen X-Probe nach Ruhe behalten wir
die wirklich aktiven vorgesehenen Zellen. Auf ruhenden Diagnosekopien
ohne X untersuchen wir wie [zuvor](../dense_transfer/REENTRY.md)
die Welle, den erhaltenen Teil und neue Zusatzquellen. Acht fest
gezogene Ersatzmengen mit gleicher Anzahl und Polarität je Fall und
acht weitere, bei denen Grad- und Gewichtssumme **je Polarität**
höchstens 5 % von der beobachteten Zusatzmenge abweichen. Kandidaten
außerhalb der vorgesehenen Y-Zellen ohne Zurücklegen innerhalb der
Ziehung. Wiederverwendung einer ursprünglich aktiven Zusatzzelle
zulässig und zu zählen. Erster zulässiger Zug aus bis zu 512 Versuchen
je Polarität und Wiederholung. Leere Polarität bleibt leer. Fehlt
eine passende Menge, den Fall separat kennzeichnen. Keine Auswahl
nach Spikes, Zielzugehörigkeit der Empfänger oder Erfolg. Zusätzlich
konservative Auswertung mit null Erfolgen für fehlende Ersatzziehungen.

Die exakten Eingaben bei 2500 µs müssen die gewünschte Aktivität
erzeugen. Primär Z korrekt nach 4000 µs, sekundär W nach 5500 µs.
Nur private Stellen zählen, ab vier und eindeutigem Vorsprung.
Diagnostischer Vorteil der abgeglichenen Ersatzquellen gegenüber der
wirklichen Welle in beiden Serien mindestens zehn Punkte und positive
untere 95-%-Grenze, auch unter konservativer Auswertung. Die Ziehungen
zunächst innerhalb des Falls mitteln. Vergleich weiterer Vermittlung
über die Gewichtssumme auf den Ziel- und Konkurrenzzellen von Z.
Alle Eingriffe erfolgen extern auf Kopien ohne Lernen.

## 2. Optionale lokale Konkurrenz

Gleiche beiden frischen Serien und Ausgangszustände, gleiche
Eingabeprotokolle. Vor jeder neuen physikalischen Fensterzeit mit
positivem, durch den Takt teilbarem Index vor dem nächsten Reiz und
allen zugehörigen Prüfkopien den lokalen Betrag begrenzen. Ein Fenster
entspricht 32 ms. B je Zelle entspricht einem Faktor mal anfänglicher
Betragssumme der betreffenden Seite. Bei Überschuss proportionale
Kürzung der ungeschützten Masse. Geschützt werden wahlweise 0 oder
bis zum anfänglichen Betrag je Kontakt. Keine Veränderung der
Zellpositionen. Die Reihenfolge bei Kombination ist Ausgang vor
Eingang. Für eingefrorene Netze auch die Kürzung abschalten.

Kalibrierung 84091–93 × 8491–92. Bei vier gemeinsamen Stellen Raster
aus drei Richtungen (Ausgang, Eingang, beide), Faktoren 1, 1,5, 2 und 3,
Reserve 0 oder 1, jeweils Takt 6. Zusätzlich unreguliert, 64er
LR-0080-Referenz und lokale Kurzzeitdepression als Vergleich sofern
ohne Eingriff in die Referenz verfügbar. Takt 1 und 22 mit dem
besten Ausgangsfaktor auf neuen Daten prüfen. Die Kalibrierung ist
explorativ und findet ausschließlich außerhalb des Gewebes statt.
Für jede Richtung zuerst höhere Zahl durchgehend erhaltener Ketten,
dann mehr ganze Ketten mit reduziertem, danach mit vollem Hinweis
nach Ruhe, danach mehr erfolgreiche Einzelbindungen nach Ruhe und
bei Gleichstand den höheren Faktor, dann kleinere Reserve wählen.
Die Auswahl wird gespeichert, bevor Bestätigungsdaten geöffnet werden.

Die ausgewählte Ausgangsregel ist primär. Kontrollen ohne Regel,
mit Eingangsregel, mit beiden Regeln, mit durchmischten Paarungen,
eingefroren und der früheren Referenz von k=64 zu 0,065. Bei
disjunkten Stellen die Ausgangsregel gegen dieselbe 128er-Variante
ohne Begrenzung prüfen. Zusätzlich bei acht gemeinsamen Stellen
die beiden 128er-Arme prüfen. Sekundär Zeitvariation mit demselben
Ausgangsfaktor. Keine nachträgliche Auswahl aufgrund neuer Treffer.
Verlangt wird in beiden Serien bei vier gemeinsamen Stellen ein
Vorteil von mindestens zehn Punkten gegenüber unreguliert und beiden
Lernkontrollen mit positiver unterer Intervallgrenze. Verlust bei
disjunkten Ketten höchstens fünf Punkte in den Punktschätzungen.
Zusätzlich keine Verschlechterung der Zahl isolierter erfolgreicher
Übergänge nach Ruhe von mehr als fünf Punkten. Die volle Y-Sperre
betrifft wie zuvor die privaten Ausgänge des passenden Y. Unterschied
der vollständigen Endketten zur gleich großen Kontrollsperre mindestens
zehn Punkte bei unveränderter erster Antwort. Unterbleibt der Erwerb,
keine Behauptung über erfolgreiche Pfadvermittlung.

Primär `strict_prior`. Jede Bindung muss anfangs und unmittelbar vor
ihrem Erwerb fehlen. Dann jede frühere Bindung, alle Teilketten und
die ganze Kette bis nach Ruhe sowohl mit vollem als auch reduziertem
Hinweis richtig. 16 Impulse, bei Auslassung entfallen vier private.
Leerantworten, Mitaktivierung, Stille und direkte Antworten separat
zählen. Keine Aussonderung erfolgloser Sitzungen.

Für alle Intervalle 4000 gekreuzte gepaarte Bootstrap-Ziehungen
über Netz und Belegung, Seed 8409, Perzentile 2,5 und 97,5.
Alle vier Fälle bleiben zusammen. Keine technische Lücke erlaubt
ein erfolgreiches Gesamturteil. Zeitlimit 90 s pro Rust-Prozess, Adressraumgrenze 2 GiB.
Der Befund bleibt auf die untersuchte Protokollfamilie begrenzt.
