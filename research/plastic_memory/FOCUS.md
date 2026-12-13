# Kann das Netz den nächsten Sinneseingang selbst auswählen?

Anschlussversuch nach den drei Zuordnungsversuchen. Inspiration aus
[Bajcsys aktiver Wahrnehmung](https://doi.org/10.1109/5.5968)
und [Mnih et al. zur Auswahl von Bildbereichen](https://papers.neurips.cc/paper_files/paper/2014/hash/3e456b31302cf8210edd4029292a40ad-Abstract.html).
Geprüft wird die funktionale Schleife aus Wahrnehmen, Auswählen
und gezielter neuer Wahrnehmung in einer kleinen symbolischen
Umgebung. Das Modell hat keinen Zugriff auf eine echte Kamera.

## Vor der Auswertung

* 32 neue Folgen mit Startwerten 6531 bis 6562. Acht Kontextsymbole
  und drei Felder mit je acht möglichen Werten. Pro Kontext ist
  genau ein Feld relevant. Die unbekannte Zuordnung wird je Folge
  zufällig mit Häufigkeiten 3, 3 und 2 verteilt. Für jeden Kontext
  werden vier Werte auf A und vier auf B abgebildet. Der Kontext
  sagt allein nichts über den Ausgang aus.
* Beim Einprägen sind alle Felder sichtbar. Ein Durchgang enthält
  alle acht Kombinationen aus Kontext und relevantem Wert je Kontext.
  Auch in jedem anderen Feld kommt jeder Wert genau einmal pro Kontext
  und Durchgang vor. Die Zuordnung der irrelevanten Werte wird neu
  gemischt. Keine vollständige Szene wird wiederholt. Die Frequenz
  eines Werts bietet somit keinen Hinweis auf das relevante Feld.
  Bei einem Durchgang lassen sich stets alle drei Felder perfekt
  mit dem Ausgang verknüpfen. Erst bei wechselndem Inhalt kann
  die Zuverlässigkeit der Verknüpfungen auseinanderlaufen.
* Wir messen nach einem und vier Durchgängen. Lernregel mit schnellen
  Paaren aus dem zweiten Versuch, außerdem gleiche Lernfaktoren und
  schnelle Paare mit lokalem Schutz. Nur die zeitliche Reihenfolge
  prägt die Ausgänge ein. Das Netz erfährt nie den Zielort.
* Bei der Abfrage sieht das Netz zuerst nur den Kontext. Für jeden
  der acht Werte eines möglichen Feldes wird der Betrag der
  Differenz zwischen beiden gelernten Ausgangsgewichten des
  zugehörigen Paares auf eine erregende Verbindung übertragen.
  Eine eigene NERVA-Schaltung summiert die acht Beiträge pro Feld.
  Der größte Wert bestimmt den nächsten Blick. Bei Gleichstand
  gewinnt die kleinere Feldnummer. Die feste Übertragung der
  Gewichtsdifferenzen und das Auslesen des Maximums sind vom
  Versuchsprogramm vorgegeben. Die Gewichtsdifferenzen selbst
  entstehen durch die lokale Paarregel.
* Die Wahl wird gespeichert, bevor das Messprogramm den Wert des
  ausgewählten Feldes übergibt. Die anderen beiden Werte bleiben
  verborgen. Der zweite Teil liefert beide gemessenen Potenziale.
  Weder Zielort noch erwartete Antwort gehen in die Abfrage ein.
  Erst anschließend folgen getrennte Kontrollen. Alle drei einzeln
  geöffneten Felder liefern den Erwartungswert einer gleichverteilten
  Wahl. Weitere Vergleiche verwenden ein festes Feld mit der höchsten
  mittleren Blickaktivierung, zyklisch verschobene Kontextentscheidungen,
  den Kontext allein, alle Felder und die bekannte Zielposition als
  externe Kontrolle. Die letzte Variante ist nur eine Diagnose.
* Hauptmaß ist der Anteil richtiger Ausgänge aus 64 neuen Szenen je
  Folge nach vier Durchgängen mit schnellen Paaren. Primärer Vergleich
  zur gleichverteilten Wahl bei gleichem Zugang. Zusätzlich messen wir
  den Anteil richtiger Feldwahlen nach einem und vier Durchgängen.
  Für beide Differenzen 2 000 paarweise Ziehungen über die 32
  vollständigen Folgen mit Startwert 6563. Die übrigen Vergleiche
  sind explorativ. Ein Gleichstand beim Antwortpotenzial gilt als Fehler.
