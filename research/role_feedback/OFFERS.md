# Vier mögliche vollständige Aufträge

Explorative Diagnose nach der Auswertung von [PATHS.md](PATHS.md).
Die Testleistungen der bisherigen Varianten sind bekannt. Es wird
kein weiterer Leser trainiert und keine Regel anhand der Lösungen
für die Anwendung ausgewählt.

## Frage

Wie oft fehlt in den zwei besten Aufträgen die passende Absicht,
wie oft ihre passende Ausfüllung? Für dieselben Gewichte und
dieselbe Anzahl vollständiger Angebote sind zwei Richtungen möglich.

* Die vier höchsten Absichtspotenziale mit je der besten zulässigen
  Rollenfolge unter dieser Absicht.
* Die zwei höchsten Absichtspotenziale mit je den beiden besten
  zulässigen Rollenfolgen unter dieser Absicht.

Für MTOP gelten die auf Entwicklung gewählte neue Sequenzstufe
und ihre Mischung, für MASSIVE der beibehaltene ursprüngliche Leser.
Die Ausgabe des Werkzeugs muss jeweils in den beiden ersten Angeboten
enthalten sein. Bei Enthaltung der ersten Stufe bleiben alle Angebote
ohne Absicht. Gleiche Potenziale nach Kanalnummer, gleiche Pfade
nach der vom Ende her gelesenen Folge der Kanalnummern entscheiden.
Alle vier Absichten verwenden dieselben Wortleser. Die Berechnung
der zweiten Folge nutzt dieselben Potenziale wie die der ersten.

## Messung

Erst alle sechs benötigten Angebote ohne Testmarkierungen speichern.
Anschließend auf allen Anfragen und auf den neuen Wortgruppen zählen,
ob mindestens ein Angebot vollständig stimmt. Die beiden Ergänzungen
gegenüber den ersten zwei Angeboten können nie dieselbe Anfrage
berichtigen. Zusätzlich ausweisen, wie oft die richtige Absicht
unter den ersten zwei liegt, aber die Rollen falsch sind. In diesem
Fall nach Anzahl, Grenzen und Rollenarten unterscheiden. Ein
paarweises Intervall wie im [Hauptplan](PLAN.md) vergleicht die
beiden Obergrenzen. Gleiche Anzahl möglicher Ausgaben bedeutet
keine Gleichheit der Rechenzeit.

Eine solche Obergrenze verwendet die Prüfantwort zur Auswahl.
Erreichbare Leistung im Betrieb ist gesondert nachzuweisen.
