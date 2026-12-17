# Beobachterprüfung der Kontextlokalität

Dieser Vergleich verwendet nur bereits archivierte Daten. Keine neuen
neuronalen Proben, Handlungen oder Lernsignale werden erzeugt. Grundlage
sind der Freigabehost `945446bc9558a982d20a56359cc7f2d63ece0430`, seine
[48 Replay-Sitzungen](../recency_release/README.md) und die beiden
[physisch erfassten Übergangstabellen](../transition_bank/README.md).

- Untersuche die gerichteten Graphen der tatsächlich ausgeführten
  Bewegungen. Zähle wiederholt durchlaufene Kanten, Zwei-Schritt-Rückwege,
  Komponenten mit wechselseitiger Erreichbarkeit, Größe der beobachteten
  Endkomponente und Aufenthalte darin während der letzten 32 Gelegenheiten.
  Anschläge bleiben bei der Bewegungstopologie unberücksichtigt und sind
  eine eigene Quote. Die Gleichverteilung bleibt der vollständige
  Vergleichsverlauf.
- Bestimme aus den 25 vollständigen tonischen Adressmengen die tatsächlich
  ausgelösten Merkmale des veröffentlichten Dreifach-Koinzidenzlayouts.
  Dokumentiere gemeinsame Adressen und Merkmale für alle Positionen sowie
  Überlappungen aller Paare. Hier gehen keine Gewichte ein.
- Rekonstruiere den vor jedem Vorschlag vorhandenen lokalen Bestand aus
  der bestätigten Aktionskopie, der echten sensorischen Rückmeldung,
  dem erfassten Merkmalssatz, der Begrenzung und dem Abklingen. Vergleiche
  alle vier Gewichtssummen, Änderungshäufigkeiten und die im Vorschlag
  gemessene Hemmung. Die geometrische Dämpfung ist Teil des Vergleichs.
- Betrachte die wirksamen Ausgänge, deren gerichteter Pfad weder in der
  Übung noch früher im jeweiligen Lauf vorkam. Trenne frühe Quoren
  (+4.000 µs zur Vorbereitung), späte Quoren (+20.000 µs) und sonstige
  beziehungsweise fehlende Quoren. Gib an, ob an einem Zustand mindestens
  ein neuer physischer Weg früh angeboten wurde und ob der Gewinner
  dennoch einen bekannten oder unwirksamen Weg nahm. Die unmittelbare
  Zufallschance ist pro Zustand die Zahl neuer wirksamer Ausgänge geteilt
  durch vier. Sie beschreibt keine neue vollständige Trajektorie.
- Ein “übertragenes Vertrautheitssignal” liegt vor, wenn ein wirksamer,
  bislang nicht so bestätigter Motoranschluss an der aktuellen Position
  trotzdem positive Hemmung empfängt. Wieviel davon auf überall aktive
  Merkmale entfällt, wird getrennt berichtet. Für dasselbe Gewichtsfeld
  und denselben Anschluss berechne auf den anderen 24 Positionen den
  gleichgewichteten Mittelwert und, sofern ungleich, den Wert an der
  gegenüberliegenden Position ((-x,-y)). Dies ist eine Kontrolle der
  Hemmungsmasse und sagt keinen nativen Gegenzug voraus.
- In den 72 vorhandenen gepaarten Kontaktunterbrechungen bleiben Vorzustand,
  Vorbereitung, Vorhersage und alter Ergebnispfad gleich. Vergleiche je
  Anschluss, ob ein neuer, wirksamer Weg erst nach dem Schnitt ein frühes
  Quorum erhält. Werte auch die tatsächlich gewählte intakte und die
  kontrafaktische gewählte getrennte Route am selben realen Zustand aus.
  Beide Bewertungen benutzen die reale Übergangstabelle. Der
  kontrafaktischen Wahl folgt kein weiterer Replayschritt.

Die beiden Tabellen bleiben getrennte Auswertungen derselben Szene. Pro
Tabelle gibt es sechs gekoppelte Netzstarts. Gelegenheit und Kontakt
werden nicht als unabhängige statistische Stichproben behandelt.
