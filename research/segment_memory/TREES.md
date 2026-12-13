# Wenn eine Angabe eine eigene Absicht enthält

Vor der ersten Auswertung der inneren Bäume, nach Sichtung des
deutschen MTOP-Unterrichts. 1 020 von 13 424 Trainingsanfragen
enthalten eine weitere Absicht. In 596 Anfragen kommt mindestens
ein Blattwert nach NFC-Normalisierung und Kleinschreibung mit
`casefold` als Wortfolge im Satz nicht vor. Beispielsweise fällt
in der Markierung eine Genitivendung fort. Eine bloße Kopie
von Wörtern hat hier eine nachweisbare Grenze.

## Zielgröße

Die siebte Spalte beschreibt eine verschachtelte Bedeutung.
Jede Absicht hat eine Multimenge von Angaben. Deren Werte sind
entweder eine geordnete Wortfolge oder eine eigene Absicht mit
Angaben. Die Reihenfolge der Geschwister wird kanonisiert, da
sie im Unterricht oft von der Textreihenfolge abweicht. Gleiche
Angaben bleiben auch mehrfach erhalten. Blattwerte als NFC und
`casefold` vergleichen. Hauptgröße für diesen Teil ist der exakte
kanonische Baum einschließlich aller Wörter. Zusätzlich denselben
Baum ohne Wörter und die bloße Erkennung einer Verschachtelung
ausweisen. Das ist eine eigene Metrik. Die äußeren Spannen aus
Spalte drei werden im gesonderten Grenzversuch weiterhin exakt
nach Position bewertet.

## Unterricht

Die äußeren Rollen mit Positionen sind im Training gegeben.
Bei mehreren Vorkommen derselben Rolle den Teil mit der besten
Übereinstimmung der Blattwerte für den inneren Auftrag nehmen.
Die darin enthaltenen Angaben über zusammenhängende Blattwerte
positionieren. Für tiefer eingebettete Absichten den Bereich von
der ersten zur letzten zugeordneten Angabe wählen. Mehrdeutigkeiten
deterministisch behandeln. Falls die inneren Grenzen nicht alle
gleichzeitig darstellbar sind, die übergeordnete Zuordnung
beibehalten und die fehlenden inneren Lektionen zählen. Keine
Anfrage aus der Entwicklung oder dem Test auslassen.

Ein Leser entscheidet, ob die Angabe als Wert stehen bleibt
oder eine bestimmte Absicht enthält. Als Eingänge dienen
Rolle, bisherige Absicht und lokale Wörter der Angabe. Ein
Kontrollleser erhält nur Rolle und Absicht. Eine geteilte
Schaltung liest in eingebetteten Aufträgen die Rollen. Sie
verwendet denselben Mechanismus auf jeder Tiefe, acht Durchgänge
und das Verfahren für vollständige Pfade wie zuvor. Der Kontext
dieser Schaltung ist die bekannte innere Absicht beim Lernen,
die geschätzte beim Abruf. Die maximale Tiefe kommt aus dem
Unterricht. Kein rekursiver Aufruf darüber hinaus. Auch ein
Auftrag über exakt denselben Wortbereich kann damit enden.

## Kontrollen

* Den bisherigen flachen Ausgang ohne und mit der auf Entwicklung
  gewählten Kombination von Anfangs- und Endsignalen auswerten.
* Für die gewählten äußeren Angaben einen exakten Nachschlagespeicher
  mit Schlüssel aus Absicht, Rolle und Wortfolge anlegen. Übernehme
  bei identischem Schlüssel die häufigste zugeordnete Struktur
  des Unterrichts, ansonsten die wörtliche Angabe.
* Kontextleser und vollständigen Leser einzeln auswerten. Schwelle
  des Vorsprungs über den Ausgang für eine wörtliche Angabe auf
  Entwicklung aus −0,75, −0,5, −0,25, 0, 0,25, 0,5, 0,75 wählen.
  Strenger Vergleich. Größte Zahl vollständig korrekter Bäume,
  danach kleinster Betrag der Schwelle, dann größere Schwelle.
  Für die Anwendung zwischen flach, Speicher, Kontext und
  vollständigem Leser in dieser Reihenfolge bei Gleichstand wählen.
* Als getrennten Vergleich dieselbe gelernte innere Verarbeitung an
  den bereits gesicherten äußeren GELECTRA-Antworten prüfen.
  Keine Verwendung dieser Referenz zur Einstellung der Leser.

Hauptkontrast ist der vollständige Leser gegen den exakten Speicher
bei gleichen äußeren Angeboten. Weitere Vergleiche gegen flach und
Kontext. Entwicklung und Prüfung mit getrennten Schritten.
Vorhersagen vor der Zielauswertung sichern. Gruppenintervalle wie
im [Grenzversuch](PLAN.md). Neben den vollständigen Daten die
verschachtelten Fälle, bisher ungesehene Wortgruppen und neue
Baumformen gegenüber dem Unterricht getrennt ausweisen.
Die bisherigen flachen Ausgaben auf diesen Fragen sind bekannt.
Die äußeren Leser werden für diesen Vergleich nicht nachtrainiert.
