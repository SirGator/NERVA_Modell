# Neue Bildfamilie für eine Dreierfolge in Blender

Die [ursprünglichen Kamerafahrten](https://github.com/SirGator/NERVA_Modell/tree/596b18a/research/action_effect/active_blender/debian_viewport/parallax) bleiben bei einem späteren Lernversuch dem Erwerb vorbehalten. Dieser Versuch sammelt einen neuen physischen Prüfdatensatz. Er misst die Beobachtbarkeit und enthält keinen lernenden Controller.

## Vorab festgelegte Unterschiede

Je eine frische, netzlose Debian-Sitzung mit denselben schreibgeschützten Medien, Blender 4.5.3 und seitlicher Kamerabewegung wie zuvor. Der Abstand zur Bildebene beträgt für die linke und rechte Fläche 4 und 8 beziehungsweise 8 und 4. Die Größe bleibt jeweils 0,16·Z. Die zentrierten Blickrichtungen (x/Z, y/Z) ändern sich von (±0,18, 0) auf (−0,15, +0,07) und (+0,15, −0,07). Links ist jetzt Bernstein und rechts Cyan. Beide Farbtöne, beide Helligkeitskontraste und beide unregelmäßigen 6×6-Muster ändern sich. Alle übrigen physikalischen Einstellungen einschließlich der Schrittweite 0,25 bleiben gleich.

## Bewegungsschema

Beide Gäste beginnen in der Mitte. Je ein Wartefenster steht zwischen den folgenden Blöcken sowie am Beginn und Ende der Sitzung.

| Block | Eingaben | Erwartete Stellungen nach jeder Taste |
|---|---|---|
| 1 | Links, Links | −1, −2 |
| 2 | Links, Rechts, Rechts, Rechts, Rechts | −2, −1, 0, +1, +2 |
| 3 | Rechts, Links, Links, Links, Links | +2, +1, 0, −1, −2 |
| 4 | Rechts, Rechts | −1, 0 |

Jede Sitzung enthält 14 Tasten mit Druck, Freigabe und Blender-Quittung, davon zwölf Bewegungen und zwei Randkontrollen. Die fünf Wartefenster bleiben ohne Eingabe. Alle Tasten und Anzeigen werden in tatsächlicher Reihenfolge erfasst. Die vier direkt aufeinanderfolgenden Rechts- beziehungsweise Linksbewegungen der Blöcke 2 und 3 liefern je zwei vorab ausgewählte, überlappende Dreierfolgen. Der Beginn des Viererschritts und die zusätzlichen Blöcke 1 und 4 dienen der lückenlosen physischen Fahrt. Es gibt keine Auswahl anhand der Impulsfolgen.

* `inner` ist −1 → 0 → +1 oder +1 → 0 → −1. Bei gleicher Fahrtrichtung und vertauschten Tiefen soll Bild B gleich sein, Bild A und Bild C verschieden.
* `outer` ist 0 → +1 → +2 oder 0 → −1 → −2. Bei gleicher Fahrtrichtung und vertauschten Tiefen soll Bild A gleich sein, Bild B und Bild C verschieden.

Je Dreierfolge bezeichnen A, B, C die drei aufeinanderfolgenden vollständigen Kamerabilder. Beiden Änderungen muss dieselbe tatsächliche Motorkopie zugrunde liegen. A oder B allein soll die vertauschte Tiefenbelegung jeweils in einer der beiden Prüfgruppen nicht erkennen lassen. Die Gleichheit wird getrennt nach vollständigen RGB-Bytes, tonischen Zeitfolgen und Adressmengen beider Auflösungen berichtet. Zwei identische Toniken mit verschiedenen RGB-Bytes erlauben ausschließlich eine Aussage über diese Sensoren. Ein Wechsel zwischen zwei Einbildstrategien bleibt denkbar und erfordert gesonderte Eingriffe im späteren Lernversuch.

## Prüfungen und Grenzen

1. Im Zentrum sollen die Tiefenbelegungen vor dem ersten Tastendruck dieselben RGB-Bytes liefern. Die sichtbaren Größen beider Flächen dürfen sich hier um höchstens zwei Pixel je Achse unterscheiden. Für die optischen Verschiebungen, geometrischen Fehler und Texturen gelten dieselben Grenzen wie im [ursprünglichen Plan](../PLAN.md). Der Abstand der beiden horizontalen Blickrichtungen zur Kalibrierung ist hier 0,30.
2. Keine der neuen Vollbildprüfsummen und keine tonische Zeitfolge darf im ursprünglichen Archiv vorkommen. Zusätzlich erheben wir die Überlappung der Adressmengen. Für jede Stellung muss die zeitaufgelöste Tonik aller Besuche übereinstimmen.
3. Die kalibrierte Differenzantwort soll alle 24 Bewegungen und keine der 14 Beobachtungen ohne Bewegung anzeigen. Die gerichteten Übergänge aller fünf Stellungen müssen in beiden Gästen vollständig vorliegen. Sämtliche physikalischen und sensorischen Abweichungen bleiben erhalten. Keine Auswahl anderer Bilder, Abfolge, Kamera, Textur oder Schwellenwerte nach Beobachtung. Technische Abbrüche werden privat protokolliert.
4. Eine Auswertung des künftigen Modellverhaltens darf nur die aufgezeichneten Rezeptorimpulse aus diesen Bildfolgen und die beiden Aktionskopien verwenden. Position, Fläche, Tiefenreihenfolge und Bewertung verbleiben bei Versuchsaufbau und Beobachter. Weiterführende Wirkungsmessungen brauchen eigene Kriterien und ein getrenntes Ausgangsmodell.
