# Gemeinsame Messung am laufenden visuellen Modell

Das Objektlabor, die Python-Synthese und der erfolgreiche A/D-Transfer
sind hybride Kontrollen. Die Millionenzellprobe zeigte eine einseitige
Tastenausgabe. Am freien Desktop dominierte die Rücktaste. Wir prüfen
deshalb zuerst, ob sich das Verhalten des bestehenden rekurrenten Netzes
zwischen verschiedenen sichtbaren Umgebungen unterscheidet und welche
Signale überhaupt an der Motorik ankommen.

## Vor dem ersten Lauf

* Ein Hostprozess, ein unverändertes Netz über alle Phasen. Der Gast
  bootet Debian Live ohne Netz und ohne gemeinsame Verzeichnisse.
  Ein eigener Snapshot erlaubt wiederholte Starts. Die Kamera liest
  ausschließlich die gesamte RGB-Fläche. Ausgeführte Modellaktionen
  lösen die vorhandenen Aktionskopien aus.
* Die Versuchsperson ist das Modell. Die Versuchsleitung öffnet per QMP
  Thunar und einen Texteditor. Diese externen Aktionen stehen gesondert
  im Protokoll und werden nie dem Modell zugerechnet. Keine Objekt-,
  Ziel- oder Phasenmarkierung gelangt in den Lernstrom.
* Direkte Messungen betreffen Spikezeiten, Aktivität der Eingabe,
  der räumlichen Teilgebiete, der Motorik und Aktionskopien,
  gerichtete Ankünfte, lokale Gewichtsänderungen, Homöostase und
  Kantenbildung oder -abbau. Ein räumlicher Teilbereich ist zunächst
  eine Messgruppe. Auch eine hohe Korrelation belegt keine Funktion.
* Prüfe die passive Beobachtung mit identischen Eingaben und vollständigem
  Zustandsvergleich gegen den ursprünglichen Modellschritt. Prüfe ebenso
  das Fortsetzen aus dem gespeicherten Eingabeverlauf. Das ist eine
  Aussage über den Zeitverlauf der Simulation. Der reale Gast hat eine
  eigene Uhr und kann auf variierende Laufzeit reagieren.
* Gegenproben mit identischen Bildern, abgeschalteter Plastizität,
  getrennter Rückkopplung, anderen Seeds und einem unabhängigen
  Zufallsvergleich. Vergleiche Aktionsvielfalt, Auslassungen, Änderungen
  der Motorentscheidung gegenüber der Ausgangsdynamik und Reaktionen
  auf identische Wiederholungen. Höhere Aktivität oder häufigeres Tippen
  gelten für sich genommen nicht als Nachweis eines Fähigkeitserwerbs.
* Originale Messungen, verlustfreie Eingaben, Zustandsprotokolle und
  Filme bleiben im privaten Messverzeichnis. Die Oberfläche liest nur.
  Zeitliche Glättung ist im Grundversuch ausgeschaltet.

## Gegenproben vor der regionalen Intervention

* Neuer geschlossener Lauf mit Zeiger statt kurzer Tastenimpulse.
  Reihenfolge Ristretto, Mousepad, Thunar. 120 Fenster pro Anwendung,
  Seed 43, gleiche RGB-Messung, 256 interne Zellen, Zustandsvergleich.
  Richtungskanäle bewegen den Zeiger, Enter und Escape klicken,
  Rücktaste scrollt. Für das absolute QEMU-Gerät Start in der Mitte
  und Schritte von 1/32 der Bildschirmachse. Keine Objektkoordinaten.
  Prüfe am Gastbild, welche Programme tatsächlich starten. Ein Fehlschlag
  wird als solcher dokumentiert.
* Visueller Kontrast im unveränderten Modell. Ausgangslauf mit Seed 42,
  gleiche Bild- und Aktionseingaben auch für Seeds 43 und 44. Nach
  0, 180, 360 und 540 Schritten identische Kopien einfrieren. Dieselben
  drei realen Bildreize aus der Mitte der ersten beiden Phasen des
  Ausgangslaufs und der ersten Phase des Zeigerlaufs verwenden.
  Pro Reiz vier Fenster ohne neue externe Aktionskopien bei erhaltener
  interner Rückkopplung. Kein Zurückschreiben in den laufenden Versuch.
* Vergleiche die Sequenzen der Motorzählungen und entschlüsselten
  Aktionen. Reagiert das Netz auf einen Bildwechsel? Unterscheidet es
  die Bilder schon vor der Erfahrung? Wieviel bleibt am Ausgang sichtbar?
  Scheinblockade und vollständige Trennung des visuellen Eingangs als
  Kontrollen. Je Oktant alle ausgehenden Kernkanten sperren, außerdem
  möglichst viele mit gleichem Ziel und gleicher Ausgangspolarität wie
  Vergleichskanten aus anderen Oktanten paaren und die Hälften einzeln
  sperren. Gewichte und Laufzeiten bleiben mögliche Störgrößen.
* Zähle für jedes ungeordnete Bildpaar getrennt verlorene und neu
  entstehende Unterschiede. Eine bloße Änderung der Grundaktivität reicht
  nicht. Die drei Bilder und vier Zeitpunkte sind wiederholte Messungen
  und keine unabhängigen Stichproben. Die Vorhersage ist ein Verlust
  wenigstens eines Kontrasts, der mit einer gepaarten Vergleichssperre
  erhalten bleibt. Zur Spezialisierung wären unabhängige Replikationen
  und eine funktionale Aufgabe erforderlich.
