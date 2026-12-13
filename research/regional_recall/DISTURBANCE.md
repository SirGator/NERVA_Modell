# Dritte Reihe · Abruf nach einer Störung

Nach dem ersten Zeitversuch und dem Schwellenversuch. Neue Starts
29031 bis 29038. Drei Größen wie bisher. Die anfängliche Auslese sieht
weiter ausschließlich die letzte Welle. Sie lernt einmal am ungestörten
Zustand nach einem Schritt. Ab dann keine Änderung ihrer Gewichte.
Die Entwicklung bleibt ohne Aufgabeninformation. Alle Eingriffe
arbeiten auf Kopien desselben Zustands.

* Je A, B und D die unveränderte und die lokal kalibrierte Schwelle.
  Nach dem ersten Schritt drei Arten der Fortschreibung. Normale
  Schwellenregel, zustandsabhängige Schwelle und unveränderte
  Speicherung des Zustands als Kontrolle. Bei der zustandsabhängigen
  Regel benötigen aktive Zellen einen Eingang weniger, inaktive einen
  mehr als regulär. Die letzte Abfrage bleibt in allen Varianten
  unverändert. Eine unveränderte Kopie hat bei ungestörtem Ablauf
  keinerlei Verlust. Sie kann jedoch keine Fehler zurücknehmen.
* Nach acht Schritten jeweils ein Eingriff. Keine Störung, gleichzeitiger
  Tausch von 5 oder 20 Prozent der kleineren Population zwischen
  aktiven und inaktiven Zellen, oder Überlagerung mit einem anderen
  Zeichen. Bei der Überlagerung wird ein drittes, bislang nicht
  aktives Zeichen der ersten Position dargeboten und mit dem Zustand
  vereinigt. Für beide Hinweise dieselbe Störung. Die Zustandskopie
  erhält ihre eigene passende Störung. Alle Bedingungen werden bis
  zum 16. Schritt fortgesetzt. Kein Anspruch auf gleiche Dosis
  zwischen Zuständen mit verschiedenen Aktivitätsanteilen.
* Hauptvergleich ist bei B mit lokaler Schwelle und 20-Prozent-Tausch
  die Änderung des Fehlers relativ zum ungestörten Verlauf derselben
  Regel. Mittlere Hamming-Distanz unmittelbar nach Tausch minus Distanz
  beim Abruf, relativ zur sofortigen Distanz über alle Testfälle des
  Netzes. Null falls keine Veränderung möglich ist, zugleich Dosis
  ausweisen. Vergleich der normalen Regel gegen die unveränderte
  Kopie. Hält der Zustand einen großen Teil der Störung aus, ohne
  die Fähigkeit zum Abruf zu verlieren?
* Zusätzlich den Anteil vollständig wiederhergestellter Zustände,
  Trefferquote bei ungesehenen Paaren, vollständige Vierergruppen
  sowie Gewinn und Verlust relativ zum jeweiligen ungestörten Verlauf
  prüfen. Stille und identische Antworten können trotz scheinbarer
  Erholung nutzlos sein. Die zustandsabhängige Regel ist explorativ.
  Gleiche Statistik über ganze Starts wie in der ersten Reihe.
