# Gleichmäßige Schwellen nach LR-0090-B

Wir prüfen, ob eine einheitliche Grundschwelle den Signalzugang
aus LR-0090-B reproduziert. Zellzahl, aktive Synapsen, Laufzeiten,
Hemmung, Exposition und alle Prüfimpulse bleiben paarweise gleich.
Die schnelle Schwellenanpassung pro Spike bleibt aktiv.

- **Mittelwert** ersetzt die 384 lokalen Grundschwellen in O nach
  der Exposition und der anschließenden Pause durch ihren eigenen
  Mittelwert. Startzustand des Eingriffs ist genau der lokale Arm.
- **Festwert** setzt die Grundschwelle aller O-Zellen bereits vor
  der Exposition auf denselben Wert. Er wird einmalig aus den
  mittleren Endschwellen des in LR-0090-B ausgewählten Arms in
  der ursprünglichen Raster-Auswahlserie bestimmt und auf zwei
  Dezimalstellen gerundet. Die langsame Anpassung ist deaktiviert.
- **Lokal**, **schnell** und **umgeordnet** stammen aus der
  archivierten Bestätigungsserie. Die lokale Exposition wird
  erneut berechnet und ihre Spuren und Schwellen abgeglichen.

Die Diagnose wiederholt 60 Netz- und Reizpaare mit beiden
Hemmungslagen. Die vier Bildbelegungen aus Debian stammen
aus LR-0090-B. Die Auswertung nutzt dieselben Baselines
und bewertet die vorgehaltenen Prüfimpulse.

Primär prüfen wir strikte richtige Zuordnung und Stille bei
schwachen Reizen. Für die Zuteilung zum selben Bild messen
wir die Differenz zur jeweiligen lokalen Paarprobe. Eine
Verlusttoleranz von fünf Prozentpunkten gilt je Reizfamilie,
Hemmungslage und Hintergrundbedingung. Die untere Grenze
des gepaarten 95-%-Intervalls muss mindestens −5 betragen.
Die Stille darf gegenüber lokal um höchstens fünf
Prozentpunkte zunehmen. Die obere Intervallgrenze zählt.
Ohne Hintergrund müssen Leerreize weiter stumm bleiben.
Die Intervalle resampeln Netzstarts und Reizbelegungen
gekreuzt wie in LR-0090-B. Zusätzlich berichten wir das
feste Ähnlichkeitskriterium, Aktivität auf den Hintergrund
und Zuordnung starker Reize. Ein Gleichstand bei richtiger
Rangfolge lässt mögliche Unterschiede zwischen Darstellungen
oder bei den Zuordnungsmargen offen.
