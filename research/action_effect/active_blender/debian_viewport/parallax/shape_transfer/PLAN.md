# Unbekannte Umrisse und Tiefentausch bei freier Bewegung im Innenraum

Die Prüfung erfasst echte Kamerafolgen in sechs frischen Debian-Gästen
ohne Netzwerk. Die Gäste laufen nacheinander. Beide Medien sind
schreibgeschützt. Die dauerhafte VM nimmt an der Messung nicht teil.
Es gibt keine Modellantwort, auf deren Grundlage eine Taste,
eine Aufnahme oder ein Ergebnis gewählt wird.

## Szenen vor der Aufnahme

Zwei neue Erscheinungsfamilien bestehen jeweils aus zwei verschieden
geformten, frontoparallelen, zweifarbigen Flächen. In jeder Familie
skaliert die gesamte räumliche Anordnung einer Fläche mit ihrem
Abstand vom Mittelpunkt der Kamera. Die Geometrie, Textur und Farbe
auf der jeweiligen Bildseite bleiben beim Tausch der Tiefen gleich.
Die Fläche links beziehungsweise rechts steht bei Z=4 oder Z=8.
Die folgende Anordnung ist unabhängig von den früheren visuellen
Erwerbs- und Prüffamilien.

| Familie | Links (x/Z, y/Z) | Rechts (x/Z, y/Z) | Grundreihenfolge |
| --- | --- | --- | --- |
| `arcs` | Cyan, Achteck (−0,177, +0,054) | Bernstein, Keil (+0,174, −0,049) | Oben, Warten, Unten |
| `prongs` | Bernstein, Kreuz (−0,154, +0,086) | Cyan, Gabel (+0,187, −0,060) | Unten, Warten, Oben |

Beide Familien verwenden neue festgelegte Zweitonpaletten und
8×8-Texturen. Die Flächen passen in ein normiertes Quadrat der
Seitenlänge 0,16. Bewegungen und Formen bleiben vollständig im
Beobachterfenster. `arcs` und `prongs` werden jeweils in beiden
Tiefenlagen unter Translation aufgenommen. Beide Tiefenlagen
von `arcs` werden separat in einer Wiederholung der realen
Tastenfolgen mit reinem Gieren erfasst. Der Kameraursprung ist
bei Gieren fest. Die Winkel und Tasten sind in beiden
Tiefenlagen gleich.

## Reale Tasten

Jeder Vergleich beginnt in der mittleren Stellung. Die Taste Unten
führt zunächst zu A (Kameraindex −3), Oben zurück nach B (Index 0).
Danach wird die für die Gelegenheit festgelegte Taste gesendet oder
gewartet. Oben führt von B nach +3, Unten nach −3. Nach einer
Bewegung führt die jeweils umgekehrte Taste zurück zur Mitte.
Die dritte Aufnahme C stammt direkt aus der ausgeführten
Zweithandlung. Damit entstehen pro Gast drei Tripel und elf
Beobachtungsfenster einschließlich eines Wartefensters. Keine
Bewegung erreicht einen Anschlag. Eine Aufnahme mit einer
technischen oder sensorischen Abweichung wird dokumentiert
und nicht neu begonnen.

Die Kamera bewegt sich bei Translation um 0,10 Szeneneinheiten
pro Index. Bei reinem Gieren ändert sich nur die Drehung um Y
mit −Index·atan(0,30/6)/3. Warten bleibt ohne physische
Tastenauslösung. Der echte Tastendruck, Freigabe und die passende
Blender-Quittung werden geprüft.

## Externe Auswertung vor Modellprüfung

- Die drei A- und drei B-Aufnahmen je Sitzung werden auf bytegleiche
  RGB-Daten, vollständige Zeitfolgen beider Auflösungen und
  vollständige Mengen signierter Adressen geprüft. Beide
  Bewegungsausgänge müssen sich auf beiden Gittern unterscheiden.
  Geringe Zeitabweichungen bleiben echte Abweichungen.
- Innerhalb jeder Familie soll dasselbe B über beide Tiefenlagen
  erhalten bleiben. Bei seitlicher Translation soll die A-Aufnahme
  genug Tiefeninformation tragen, um die beiden Tiefenlagen in
  beiden Gittern zu unterscheiden. Die Rollen von näherer und
  fernerer Fläche müssen sich bei beiden Folgeschritten in der
  gemessenen horizontalen Verschiebung vertauschen. Bei einem
  Versatz um 0,30 wird |Δu|=f·0,30/Z geprüft. Erlaubte Abweichung
  1,5 px horizontal und unter 2 px vertikal.
- Für Gieren wird die Gleichheit der Tiefentauschpaare von A, B
  und C bei gleicher Taste geprüft. Asymmetrische Formen und
  Blickrichtungen dürfen unterschiedliche Verschiebungen auf
  den beiden Bildseiten erzeugen. Das Prüfkriterium ist die
  Unabhängigkeit von der Tiefenzuordnung. Warten soll das
  Bild geometrisch unverändert lassen. Bewegungen und Warten
  werden über die unveränderte phasische Kalibrierung geprüft.
- Vergleiche RGB-Hashes, vollständige Zeitfolgen und Adressmengen
  gegen die ursprünglichen Schrittweitenfamilien und die spätere
  physische Bestätigungsfamilie. Die Außenmaße, Formbeschreibungen,
  Tiefe, Position, Szenenkennung und Wirkungszuordnung gehören
  nur in das Beobachtungsprotokoll. Eine spätere Gewebeprobe kann
  die reinen A/B-Impulse und den gewählten Motoranschluss erhalten.
- Die öffentliche Aufnahme enthält Tripel, sensorische Impulse,
  äußere optische Messungen und Aggregate. RGB-Bilder,
  vollständige Tastenjournale und lokale Pfade verbleiben privat.
  Ein zweiter Pass aus denselben privaten Bildern muss die
  öffentlichen Messdaten exakt reproduzieren.
