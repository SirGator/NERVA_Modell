# E7b · Vorhersage der sensorischen Wirkung

Festlegung vor den E7-Terminalaufnahmen. Die motorische Reproduktion
in [E7](E7.md) könnte auch ohne jede Kenntnis der Wirkung gelingen.
Wir ergänzen die Vorhersage der nächsten sichtbaren Veränderung in
einem getrennten Nachlauf aus demselben motorischen Lernstand.

## Anordnung

Das eingefrorene E7-Netz verarbeitet wieder die vollständigen Bilder.
Es erzeugt die Tasten selbst und führt die vorige motorische Wahl
intern zurück. Jede Wahl muss mit dem realen Lauf übereinstimmen.
Es gibt pro Fenster nur die zwei Vollbilder, keinen Tasten-, Aufgaben-
oder Phaseneingang. Der Prozess gibt die Prognose aus, bevor das
Labor ihm die nächste Bildbeobachtung sendet. Der Nachlauf greift
nicht in die VM ein.

Ein nachgeschaltetes NERVA-Netz erhält dieselbe motorische Wahl
und die aktiven Kanäle derselben Netzhaut. Es hat einen eigenen
Simulationszustand mit derselben lokalen Wachstumsregel. Eine feste
Beobachtungsleitung verbindet jeden der 1.152 Sensorkanäle mit einer
analogen Vorhersagezelle. Aus der motorischen Vorgeschichte können
Verbindungen zu diesen Zellen wachsen. Die Prognosen werden an
keinen Motor weitergereicht. Der gemeinsame Speicherstand enthält
Motorik, letzte Wahl, Wirkungsnetz und beide Modelluhren.

* Die Abstände der motorischen Rückmeldungen betragen 50 ms.
  Wie in E6d hat jede zusätzliche Zelle einen starken Eingang mit
  Gewicht 0,92 und zwei schwache mit 0,84 aus drei verschiedenen
  zufälligen Aktionskopien. Laufzeit 10 µs am starken Eingang. An
  den schwachen Eingängen 49.410 µs, damit die zurückliegende
  Aktion 600 µs vor der aktuellen ankommen kann. Die Schaltung kennt
  keine Bedeutung einer Taste. Diese Taktabstimmung ist vorgegeben.
* An jedem Zeitschritt trifft die Sensorkopie der sichtbaren Folge
  nach 8.000 µs ein. Angelegte Vorhersageleitungen benötigen 7.500 µs.
  Die Prüfung des Potenzials erfolgt nach 7.510 µs und damit vor der
  Beobachtung. Die Abstände bis zur Bestätigung betragen 500 oder
  510 µs. Es gilt dasselbe Fenster von 800 µs wie in E7.
  Das Netz sieht auch die Effekte der einzelnen Buchstaben, Ruhe
  und Anfangsreize. Es erhält kein besonderes Signal für Enter.
* Je Gast lernen wir an den zwei ersten Verzeichnissen in der
  Originalreihenfolge, also Heimatordner und /usr. Die 96 Fenster
  enthalten vier Ausführungen je Kombination. Neustart mit eingefrorenem
  Zustand vor dem dritten Verzeichnis /var mit 48 Fenstern. Aus
  demselben Zustand gesonderte Prüfung des Heimatordners und von
  /usr als bekannte Ansichten. Keine Wahl nach Treffern.
* Primär 4.096 zusätzliche Zellen bei Verdrahtung 91, außerdem
  256, 1.024 und 16.384 bei gleicher Verdrahtung. Vergleich ohne
  Zusatzpopulation, mit Blockade ihrer gewachsenen Ausgänge nach
  der Übung, mit zu kurzer Leitungslaufzeit (10 µs statt 49.410 µs)
  und ohne Wirkungsübung. Auch bei abweichenden Vorhersagen muss
  die motorische Wahl identisch bleiben. Eine unterbrochene
  Verarbeitung soll nach dem Laden dieselben Ergebnisse liefern.

## Unabhängige Auswertung

Nur außerhalb der Schaltung ordnen wir die nach Enter aktiven
80 Kanäle den vier Eingaben je Block zu. Die Summe der prognostizierten
Potenziale auf den tatsächlich aktiven Kanälen muss größer sein als
auf den drei alternativen Ausgaben desselben Blocks. Gleichstand zählt
nicht. Eine unveränderliche Prognose kann höchstens einmal pro Block
streng gewinnen. Zusätzliche Auswertungen betreffen die Rangfolge
gegen die jeweils andere Gruppe aus gültigen bzw. ungültigen Eingaben,
die Überlappung der 80 stärksten Kanäle bei fairer Behandlung von
Gleichständen und alle 24 möglichen Neuordnungen eines Blocks.

Ein positives Transfersignal für das Primärnetz verlangt pro Gast in
beiden Blöcken von /var mindestens drei von vier strikten Treffern
und jeweils mehr als die vier Kontrollen. Vorhersagen zu identischen
Ausgaben und dieselben wiederholten Befehle sind keine unabhängigen
Proben. Dies prüft die Ähnlichkeit einer räumlichen Veränderung mit
dem vorhergesagten Muster. Eine korrekte Vorhersage von Dateinamen,
Fehlererkennung oder die Auswahl eines Befehls nach einem sprachlich
beschriebenen Ziel sind gesonderte Aufgaben.
