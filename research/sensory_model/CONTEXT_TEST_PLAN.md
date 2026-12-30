# Bleibt die Frage bei verspäteten Bildern wirksam?

Vorabplan für das reguläre Sensory-Beispiel `sensory_organization --timed-visual`.
Wir prüfen zwei Funktionen, selektive Weiterleitung als Thalamus-Hypothese
und Erhalt des Fragekontexts als präfrontale Hypothese. Das Modell hat hier
eine gelernte Vorhersage mit Rückhemmung und feste Zeitpfade. Es gibt keine
eigens eingebaute präfrontale Gedächtnisregion.

## Versuchsaufbau

* 24 neue Starts 32500 bis 32523, je zwei gegensätzliche Bedeutungen
  derselben Fragen w und g. Je 96 Übungen mit einem Zeichen nach dem
  [bestehenden Protokoll](regulation.md). Alle Netze haben 675 Zellen und
  20.160 Kontakte. Die Testantworten erhalten kein Lernsignal.
* Faktor A ist die Hemmung des konkurrierenden Zeitkanals durch die
  gelernte Vorhersage. Wir vergleichen Ausgangsgewicht 1,2 und 0.
  Trainingsspuren und erlernte Gewichte werden je Zeitplan abgeglichen.
* Faktor B ist das Zeitfenster. Übungen und passende Pfade liegen bei
  2.400 und 3.600 µs oder gemeinsam 600 µs später. Bei diesem zweiten
  Aufbau verkürzen sich entsprechend die beiden Laufzeiten vom Bild
  zur Auswahl und zum Relais. Die Frage bleibt bei null. Diese Schaltung
  lernt separat. Wir zählen auch abweichende Endgewichte.
* Alle vier Netze sehen in der Prüfung dieselben Reize mit 0, 150, 600
  und 1.200 µs zusätzlichem Abstand zur Frage, bei konstantem Abstand
  der Zeichen. Die 1.200 µs entsprechen genau einem Zeichenabstand.
  Eine vollständig leere Folge schließt jede Prüfung ab.

## Vorab festgelegte Auswertung

Hauptmaß sind 18 vollständige Fälle pro Start und Bedingung, über
sechs Zeichenpaare in drei neuen Ansichten. Jeder Fall verlangt acht
richtige Bewegungen bei zwei Zeichen und 16 richtige Antworten auf
Einzelzeichen einschließlich vollständiger motorischer Stille am leeren
Ziel. Ergänzend zählen wir Stille und Treffer getrennt, exakte innere
Weitergabe sowie Übertragung auf drei Paare ungeübter Zeichen h, r und y
in drei Ansichten. Wir prüfen, ob die Vergleichszellen die zur Frage
passende Seite noch vor dem regulären Auswahlzeitpunkt anzeigen.

Wir vergleichen auf denselben Starts den Effekt der Hemmung bei passendem
Standardtakt, den Verlust durch 600 µs Verspätung am unveränderten Netz,
den Gewinn durch passende neue Zeitfenster bei dieser Verspätung und die
Änderung dieses Gewinns durch die Hemmung. Zusätzlich vergleichen wir
beide passend getakteten Bedingungen. Berichtet werden Differenzen und
Zahlen besserer, gleicher und schlechterer Starts. Die wiederholt
verwendeten Bilder sind keine unabhängigen Stichproben.

Ein Vorteil mit passenden Zeitfenstern würde zeigen, dass der längere
Abstand in dieser Aufgabe prinzipiell überbrückbar ist. Eine aktive
Aufrechterhaltung, ihre anatomische Lokalisation oder die Notwendigkeit
einer zusätzlichen Region lässt sich daraus nicht ableiten.
