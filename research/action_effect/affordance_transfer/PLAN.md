# LR-0090-I · Darstellungstransfer im Debian-Leseraum

## Vorab festgelegte technische Frage

Bleiben die 21 Ansichten und 84 physischen Tastenübergänge des
[bisherigen Leseraums](../affordance_lab/PLAN.md) bei zwei neuen
Darstellungen kontrollierbar und mit unverändertem Rezeptorfeld
messbar? Diese Aufnahmen sind für spätere physische Transferprüfungen
vorgesehen. Hier werden weder Lernarme ausgewählt noch neuronale
Strategien oder Erfolgsquoten gemessen.

## Zwei getrennte Darstellungen

- `palette` behält alle Positionen und Schriftgrößen. „DejaVu Serif“
  ersetzt „DejaVu Sans“. Die Farben wechseln von Blaugrün zu Violett
  und Gold. Hintergrund, aktive Fläche, heller Text, Nebeninformationen,
  inaktive Fläche und Seitenfortschritt verwenden jeweils die RGB-Werte
  (44, 36, 64), (240, 192, 94), (249, 239, 221), (210, 201, 223),
  (62, 55, 83) und (145, 78, 40). Schrift- und Farbwirkung sind in
  diesem Arm gemeinsam verändert.
- `shift` behält Schrift, Farben und Größe. Der komplette Inhalt
  verschiebt sich starr um 32 Pixel nach rechts und 20 Pixel nach
  unten. Dies entspricht je einem Fünftel einer 160×100 großen
  Rezeptorfläche. Die Verschiebung findet beim Zeichnen im Gast
  statt. Kein vorliegendes Bild wird verschoben oder beschnitten.

Der durchgehende Bildschirmhintergrund und die bestehende
Fokusprüfung bleiben ortsfest. Der Fokusrahmen behält in beiden
Varianten seine Originalfarbe. Es werden ausschließlich die genannten
Zeichenoperationen in einer temporären Kopie des Gastprogramms
angepasst. Alle Dateien, Inhalte, Funktionen und Tastenzuordnungen
bleiben identisch. Insbesondere gibt es keine zustandsspezifische
Änderung der Darstellung durch den Experimentator.

## Physische Prüfung

Zwei isolierte Debian-Live-Gäste ohne Netzwerkzugang spielen die
identische 748 Schritte lange Referenzfolge mit den vier QEMU-Tasten
`up`, `down`, `ret` und `esc`. Je Gast gibt es 64 Schritte der
festen Referenzfolge, 84 einzeln geprüfte Tasten und 600 Eingriffe
zur Navigation und Rückkehr. Jede Quittung enthält allein die
empfangene Taste und den Hardwarecode. Die ursprüngliche
Zuordnung von Zustandsnummer und Bildprüfsumme wird nur in der
externen Auswertung verwendet.

Die Erfassung behält vollständige 1280×800-RGB-Bilder im privaten
Labor. Die unmodifizierten nativen Sensoren erzeugen tonischen
Kontrast ×1 aus wiederholt gemessenem bzw. unverändert erneut
eingelesenem Vorbild und phasische Differenzen ×8 mit alter sowie
[zuvor kalibrierter Schwelle](../debian_goal_choice/saturation_detail/PLAN.md).
Die Schwelle bleibt in beiden Varianten fest. Es gibt keine
Nachkalibrierung, nachträglich ausgewählten Bildausschnitte oder
Ersatzmessungen für technische Ausfälle.

## Kriterien und Auslöser einer Abweichung

Für jede Variante müssen alle 748 physischen Sendungen, Quittungen,
aufeinanderfolgenden Vor- und Nachbilder und Rückkehren konsistent
sein. Alle 21 Zustände benötigen verschiedene eigene Bildprüfsummen.
Keines der neuen Bilder soll mit einer der 21 ursprünglichen Ansichten
identisch sein. Die 84 Einzelprüfungen müssen den ursprünglichen
Tastenübergängen über die vollständige externe Zuordnung entsprechen.

Jede der 49 wirksamen Tasten muss eine kalibrierte Differenz erzeugen,
alle 35 wirkungslosen Tasten müssen dabei stumm bleiben. Alle 21
exakten tonischen Impulsfolgen sollen innerhalb einer Variante
unterscheidbar sein. Adressmengen, Pulsanzahl und die Ähnlichkeit
der Adressmengen zur ursprünglichen Ansicht werden gesondert
berichtet. Diese Kriterien messen die Reizübertragung.

Für die reine Verschiebung wird bei verfügbaren ursprünglichen
Rohbildern zusätzlich der gesamte innere Bildbereich mit der
vorab festgelegten Verschiebung Byte für Byte verglichen.
Freigewordene Ränder müssen die ursprüngliche Hintergrundfarbe
tragen. Abweichungen werden dokumentiert. Die Prüfung ändert weder
die Rohbilder noch die Reizeingaben.
