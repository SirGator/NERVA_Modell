# Warum sinkt der Durchsatz von der Netzhaut bis zur Motorik?

## Festlegung vor den Eingriffen

Ausgangspunkt ist [die fortlaufende Linie](LINE_RESEARCH.md) mit
vier gesicherten Checkpoints. Bei der Auswahl der Fenster sind die
Aktivität und die sinkende Gewichtssumme bereits bekannt. Der
Ausgang der folgenden Gegenproben ist offen.

* Dieselben ersten 200 auf die Sicherung folgenden Fenster je Alter
  verwenden, je 10 s mit realen Bildern und den ursprünglich
  ausgeführten Aktionen samt Rückmeldung über Zeigergrenzen. Es sind
  jeweils 200 Fenster der ersten freien Phase. Bei Abschnitt 5
  steht die Sicherung noch aus. Seine ersten 200 Protokollzeilen
  sind über SHA-256 `c04ea5a48281a5a9a9496c0517841ca492abadabade9fb6f8b9200abb317dfb7`
  festgelegt. Die unberührte Kopie muss die Aufzeichnung wiedergeben.
* **Erlernte Gewichte.** Die 1.024 Sehgewichte und die 105 Gewichte
  zum Motor getrennt übertragen. An den drei späteren Ständen dient
  der erste als Spender. Am ersten Stand die umgekehrte Richtung mit
  dem vierten Stand prüfen. Beim Sehpfad zusätzlich den halben Weg
  zwischen Empfänger- und Spendergewicht prüfen. Die Zellzustände,
  laufenden Impulse und übrigen Kontakte bleiben beim Empfänger.
  Erwartet werden gleichgerichtete Änderungen von Sehgewichtssumme
  und Kernaktivität in beiden Übertragungsrichtungen.
* **Motorik.** Den negativen Eigenstrom der Motorzellen auf null
  setzen, einzeln und gemeinsam mit dem Tausch der Sehgewichte.
  Die Wirkung auf das Ausbleiben von Motorimpulsen und Aktionen
  getrennt zählen. Nur auf eingefrorenen Kopien mit der gleichfalls
  eingefrorenen Referenz vergleichen. Als weiteren Vergleich alle
  Verbindungen innerhalb des Kerns blockieren.
* **Entstehung.** Ganze Regelung, ohne Gewichtslernen, nur Paar-STDP,
  nur Paar-STDP mit der im Modell vorhandenen lokalen Ratenkorrektur
  (2 s) und vollständig eingefrorene Kopie vergleichen. Für die
  beiden reinen STDP-Zweige dieselbe Umschaltung verwenden. Die
  Korrektur startet ohne bereits eingeschwungene Ratenschätzung.
  Erklärt zeitlich ungerichteter Hintergrund einen Teil des Verlusts,
  könnte die Korrektur den Abfall der visuellen Gewichtssumme dämpfen.
  Die Zeitverschiebung von Impulsen im aufgezeichneten Verlauf wäre
  ein zusätzlicher deskriptiver Vergleich.
* Kern- und Motorimpulse pro Fenster, leere Ausgaben und die
  Gewichtsveränderung über die zehn Sekunden getrennt berichten.
  Gleichheit der externen visuellen Ereignisse innerhalb jedes
  Alters prüfen. Unterschiede zwischen Altern können durch die
  verschiedenen Bildfolgen beeinflusst sein. Die wichtigsten
  Kontraste liegen innerhalb eines Alters. Eine Wiederherstellung
  hoher Aktivität ist kein Nachweis für besseres Verhalten.

Keine Übertragung von Testergebnissen in die Hauptlinie. Keiner
der Eingriffe sendet Aktionen zurück an die VM.
