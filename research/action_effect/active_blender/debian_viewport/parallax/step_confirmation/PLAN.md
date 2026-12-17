# Unabhängige Blender-Familie für den Schrittweitenversuch

Der physische Ablauf aus [`step_transfer`](../step_transfer/PLAN.md) bei
NERVA_Modell `c77b091d` bleibt fest. Diese Folgeprüfung ergänzt nur die
dritte Erscheinungsfamilie `confirmation`. Die ursprünglichen 96
Erwerbserfahrungen und die bisher verwendete Prüffamilie gehören
unverändert zur späteren Gewebeprüfung. Dieses Protokoll enthält
ausschließlich Aufnahmen und passive Sensorauswertung.

## Fester Aufbau vor der Aufnahme

Genau zwei frische Debian-Gäste ohne Netzwerk mit derselben Blender-Version
4.5.3 und denselben zwei schreibgeschützten Medien. Pro Gast eine
Tiefenanordnung, links/rechts 4/8 oder 8/4. Beide Flächen behalten
Seitenlängen von 0,16·Z. Die linke cyanfarbene Fläche liegt bei
(x/Z, y/Z) = (−0,190, +0,035), die rechte bernsteinfarbene Fläche bei
(+0,193, −0,094). Die festgelegten Paletten und 6×6-Texturen stehen in
[`prepare.py`](prepare.py). Die Position, Farben und Texturmuster
wechseln gemeinsam. Die Projektionsgeometrie und Farbgrenzen des externen
Beobachters bleiben erhalten. Keine Auswahl nach einer Modellantwort.

Alle acht Blöcke pro Gast und jeder echte Tastendruck folgen dem
eingefrorenen Skript. Ports 0, 1, 2 und 3 sind Rechts (+0,20), Unten
(−0,30), Links (−0,20) und Oben (+0,30). Pro Gast 48 echte Bewegungen,
vier Randanschläge und acht Wartefenster. Je Gast entstehen 16
chronologisch verbundene Tripel und acht Vergleichspaare. Beide Gäste
ergeben insgesamt 32 Tripel und 16 Paare. Die Gäste werden nach
technischen oder optischen Abweichungen nicht ersetzt.

## Vorab festgelegte Prüfung

- Kontrolliere Netzwerkabschaltung, schreibgeschützte Medien, reale
  Tastenempfänge, fortlaufende Aufnahme und vollständige Protokolle.
- Prüfe bei 96 Bewegungen und 24 Kontrollen die bisherigen geometrischen
  Grenzen, gleichen scheinbaren Flächenmaße und phasische Antwort.
- Prüfe pro Paar exakte Gleichheit der vollständigen A- und B-Impulsfolgen
  bei 8×8 und 32×20 samt erster kalibrierter Differenzantwort. RGB-Gleichheit
  getrennt ausweisen. Verlange unterscheidbare C-Impulse, unterschiedliche
  zweite Differenzantwort und größeren realen Versatz auf beiden Flächen.
- Bei gespiegelter Tiefe soll bei den Innenfolgen nur B und bei den
  Außenfolgen nur A tonisch gleich sein. Vergleiche sämtliche RGB-Hashes,
  vollständige Impulsfolgen und exakte Mengen signierter Adressen gegen
  die ursprüngliche Erwerbsfamilie und deren bisherige Prüffamilie. Ein
  exakter Mengenvergleich erlaubt beliebig viele gemeinsam aktive
  Einzeladressen. Zusätzlich berichten wir den maximalen Jaccard-Wert
  pro Auflösung und Vergleichsfamilie.
- Das Archiv enthält die tatsächlich gemessenen Tripel und die
  ungeänderten Sensordaten. Führe eine zweite Auslese der privaten
  Bilddaten aus und vergleiche die öffentliche Ausgabe vollständig.
  Keine Pixelbilder, neuronalen Fits oder modellabhängigen Auswahlregeln.

Ein neuer Erscheinungsfall mit zwei gekoppelten Tiefenanordnungen
erlaubt eine unabhängige Prüfung derselben festen Gewebekonfiguration.
Die 32 teilweise überlappenden Tripel gehören zu einer Erscheinungsfamilie.
