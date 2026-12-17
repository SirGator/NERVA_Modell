# LR-0090-G · Lokale Entwicklung visueller Laufzeiten

LR-0090-F stellte die Zuordnung zeitlich codierter
Feinmerkmale durch einen festen Laufzeitversatz von
−80/+80 µs wieder her. Wir prüfen, ob lokale
Beobachtungen während der Exposition Laufzeiten
entwickeln, die auf unabhängigen Darstellungen
unterscheidbare Antworten hervorbringen.

## Gleiche Ausgangsstruktur

Alle Arme beginnen mit dem lokalen LR-0090-F-Graphen.
Er enthält 768 Replay-Eingänge, 96 erregende
und 16 hemmende Zellen bei 9.696 aktiven Kontakten.
Die 9.216 afferenten Kontakte behalten ihre Endpunkte
und Gewichte. Alle üblichen synaptischen Lernregeln
bleiben in diesem Versuchsvergleich eingefroren.
Die Laufzeiten des internen Hemmkreises bleiben fest.
Eine frisch initialisierte Kopie bekommt bei der
Prüfung ausschließlich die erreichten afferenten
Laufzeiten. Dadurch bleibt kurzzeitige Aktivität
aus der Exposition außen vor.

## Lokale Regeln und Kontrollen

Die beiden Entwicklungsregeln erhalten jeweils
128 Fenster mit 24 ms Abstand. Jede Beobachtung
bezieht sich auf den tatsächlich eingetroffenen
ersten positiven Impuls je Kontakt im Fenster.
Alle Änderungen sind auf 20 µs pro Fenster und
95 bis 565 µs Gesamtlaufzeit begrenzt.

- Die vorhandene AESM-Regel richtet die Ankunft auf
  den nächstgelegenen Spike der Zielzelle aus. Zwei
  aufeinanderfolgende Fenster müssen dieselbe Richtung
  stützen. Der Abstand zum Spike muss höchstens
  1.800 µs betragen.
- Eine lokale Verteilungsregel vergleicht für den
  beobachteten Kontakt die Zahl anderer Ankünfte an
  derselben Zelle in einer 35-µs-Nachbarschaft.
  Sie prüft Ankunftszeit und beide erreichbaren
  Positionen nach einem kleinen Laufzeitschritt.
  Bei niedrigerer Überlappung und nach zwei
  gleichgerichteten Hinweisen kann sich die
  Laufzeit ändern. Ein gleicher Vorteil in beiden
  Richtungen wird lokal und deterministisch
  zufällig entschieden. Frühere Ankünfte anderer
  Kontakte gelten hierbei als lokale Beobachtung.

Keine der beiden Regeln liest die Gruppennummer der
visuellen Teilposition, eine Klassifikation oder den
Erfolg einer Ausgabe. Beide Zeitgrenzen sind
Versuchsparameter. Die Zeitwerte können auch bei
unpassender Stimulation an einer Grenze stehen bleiben.

Verglichen werden eingefrorene Laufzeiten, der feste
Teilpositionsversatz aus LR-0090-F und beide lokalen
Regeln. Als zweite Kontrolle werden die erlernten
Laufzeiten innerhalb jeder Zielzelle räumlich neu
zugeordnet, bei gleicher Verteilung. Für die dritte
Kontrolle lernt dieselbe Regel auf einer in jedem
Fenster neu zugeordneten Empfänger-Zeitfolge. Diese
vertauscht vollständige Zeitreihen von Adressen mit
gleicher Zahl aktiver Ereignisse. Zahl pro Adresse
und Menge aller Zeitstempel im Fenster bleiben gleich.
Am Ende werden alle Varianten mit identischen
Empfängerspikes geprüft. Die Varianten der
Prüfbilder stammen aus getrennten Störortbelegungen.

## Pilot, Bestätigung und Erfolgskriterien

Der Pilot kreuzt drei Netzstarts und drei
Reizbelegungen. Die Bestätigung kreuzt sechs andere
Netzstarts und vier neue Reizbelegungen. Die vier
Szenen teilen dasselbe grobe Bild. Die Erkennung
verwendet 250-µs-Bins der Cortexspikes und das feste
Referenzverfahren aus LR-0090-F. Kein Klassifikator
ist Teil der Simulation. Counts, Zahl aktiver Episoden,
das feste strengere Kosinuskriterium und Verteilung
der erlernten Laufzeiten bleiben separate Messungen.
Ein weiterer Vergleich verschiebt jeden Empfängerspike
in der Probe deterministisch um bis zu 40 µs. Die
Referenz bleibt dafür unverändert.

Im Pilot wählen wir die besser zuordnende Regel
unter den Varianten mit mindestens 80 Prozent
aktiven Prüfepisoden. Bei Gleichstand gilt die
vorhandene AESM-Regel. Die Auswahl wird vor der
Bestätigung eingefroren. Für einen bestätigten
Nutzen gegenüber festen Ausgangswerten verlangen wir
einen Vorteil von mindestens zehn Prozentpunkten,
eine positive untere Grenze des gepaarten
95-%-Intervalls und höchstens fünf Punkte Verlust
der aktiven Quote an der relevanten Intervallgrenze.
Stichprobeneinheiten sind Netzstart und Belegung.
Für einen Nachweis des Nutzens der erlernten
Laufzeitzuordnung muss die bestätigte Regel auch
die Kontrollarme mit anderer Zuordnung und
vertauschter Exposition übertreffen. Eine geringe
Restquote unter Störungen wird separat ausgewiesen.
