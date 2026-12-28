# Wann braucht die gelernte Schaltung ihre Eingabedynamik?

Im [ersten Versuch](refinement-exposure.md) ergaben die lokale
Belichtungsregel am Encoder und die kurzfristige synaptische
Abschwächung zusammen die meisten korrekten Positionen. Die Sperrungen
waren auf die Variante mit Belichtungsregel allein beschränkt.
Wir prüfen den Beitrag der selbst gebildeten Kontakte für die
Kombination und trennen den Zeitpunkt der beiden Eingriffe.

## Feste Bedingungen

40 neue Graphen 22411 bis 22450, 512 innere Zellen, vier Zuordnungen,
dieselben [Erfahrungen und Prüfungen](refinement-order-light-protocol.md)
mit 210 und 255 gemischt. Keine Auswahl neuer Parameter.
Mit der bestehenden Nachbarregel entstehen Kontakte zu den festen
Ausgabeports. Eingangsverstärkung 2, bei aktivierter Abschwächung
volle Nutzung und 6 ms Erholungszeit an den 256 visuellen Kontakten.

* Vier Ausbildungsbedingungen aus allen Kombinationen der beiden
  Änderungen am Eingang. Jedes System wird wie ausgebildet geprüft.
* Zusätzlich prüfen wir alle vier mit beiden Änderungen aktiv. Bei
  spätem Einschalten verwenden wir dieselben erlernten Gewichte und
  Kontakte wie vor der Umschaltung. Die neue Belichtungsregel startet
  aus der letzten Helligkeit, die späte synaptische Abschwächung mit
  vollen Ressourcen. Ein Unterschied erfasst auch den bis dahin
  entstandenen Zustand.
* Beim durchgängig kombinierten System unterbrechen wir nach dem
  Lernen getrennt die neu gebildeten erregenden bzw. hemmenden
  Kontakte während jedes Prüfbilds. Eine weitere Kontrolle ersetzt
  die gewählten Quellen vor der Gewichtsübung zufällig mit gleicher
  Polarität und gleichem Empfänger. Schließlich deaktivieren wir
  nur die Abschwächung nach der kombinierten Ausbildung.

## Vorab festgelegte Auswertung

Primär muss das kombinierte System gegenüber jeder einzelnen Sperre
sowie gegenüber zufälliger Quellwahl mindestens 384 zusätzliche
Positionen von 7.680 vollständig lösen, mit Zugewinn auf mindestens
26 der 40 Graphen. Für den Einfluss des Zeitpunkts vergleichen wir
es getrennt mit den drei späten Aktivierungen. Dafür und für die
Vergleiche mit den Einzeleingriffen, der Referenz und der spät
deaktivierten Abschwächung verlangen wir zusätzlich höchstens 76
verlorene Positionen auf den mittleren Helligkeiten zusammen.

Wir berichten alle Vergleiche, Anzahl der einzelnen richtigen
Entscheidungen, fehlende Zielspikes und mitfeuernde Konkurrenten.
Die Belichtungsregel ist vorgegeben. Selbstorganisation betrifft
die Auswahl und Gewichtung der Verbindungen im Graphen.
