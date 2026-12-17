# Wo der sichtbare Sättigungseffekt verloren geht

Der [vorige Sensorversuch](../saturation/README.md) lieferte 64 physische
Vorher-/Nachherpaare unter einem einzigen Debian-Gast. Die vorhandene
8×8-Transduktion blieb in der Differenzspur stumm, obwohl die jeweilige
Gegentaste in 16 Fällen das RGB-Bild änderte. Diese getrennte Folgeauswertung
verwendet exakt dieselben privaten RGB-Bytes. Sie startet keinen Gast und
verändert die bestehende Sensorbinärdatei nicht.

Das native Messprogramm verwendet die vorhandenen `Grid`- und
`Receptors`-Definitionen. Es liest das vorzeichenbehaftete
`difference`-Tupel vor Gain, Abschneidemarke und Zeitquantisierung aus.
Die vollständige Differenzfolge des alten 8×8-Rasters mit Faktor 1 und 8
und Standardschwellen muss in allen Fällen dem ursprünglichen Archiv
entsprechen. Ein zusätzlicher rein externer RGB-Vergleich summiert
positive und negative ganzzahlige Kanalabweichungen über das gesamte
Bild und zählt geänderte Pixel. Keine Pixel werden maskiert. Diese
Referenz dient nur zur Lokalisierung eines Informationsverlusts.

Zwei Kandidaten werden vor der Auswertung festgelegt:

* Das unveränderte vollständige 8×8-Raster mit Faktor 8 erhält eine
  niedrigere Schwelle. Ihre Untergrenze ist das 16-Fache der Änderung
  durch eine ganzzahlige Kanalwerteinheit, die im Mittel eines
  16.000-Pixel-Felds verbleibt, nach demselben Faktor 8. Zusätzlich muss
  sie zwei solcher Schritte über dem höchsten beobachteten Betrag
  der Nichtwirkungs-Kontrollen in der Muster-Szene liegen. Das Maximum
  daraus wird für alle folgenden Licht-Fälle unverändert verwendet.
  Für den zweiten Impuls wird das Verhältnis der ursprünglichen beiden
  Schwellen angewandt. Die ursprüngliche Zeitabbildung bleibt bestehen.
* Gleichmäßige 40×40-Quadratfelder teilen das vollständige Bild
  in 32×20 Orte mit der unveränderten ursprünglichen Schwelle und
  Faktor 8. Die Zahl der Rezeptororte steigt dabei um Faktor 10.
  Die Geometrie hat keine aufgabenbezogene Position oder Maske.

Ein Kandidat ist für diesen Korpus brauchbar, wenn alle acht zuvor
zurückgehaltenen wirksamen Licht-Fälle im Rezeptor mindestens einen
Impuls erhalten und alle 24 wirkungslosen Licht-Fälle stumm bleiben.
Die beiden Richtungen müssen dabei separat vertreten sein.
Repeated-before bleibt in beiden Varianten stumm. Wir berichten
Dosis und vorzeichenbehaftete Träger. Ein Erfolg betrifft eine
gepaarte neue Sichtbedingung aus demselben Gast und liefert keine
Aussage über Hintergrunddrift, echte sensorische Störungen,
nachgeschaltete native Übertragung oder motorisches Lernen.
