# Vorabfestlegung · Urteile aus Text und Beobachtungen

Die veröffentlichten [800 englischen Textpaare](https://github.com/copenlu/aggregating-crowd-annotations-ood/tree/main/data/RTE)
tragen zehn [Urteile je Paar](https://aclanthology.org/D08-1027/)
und einen gemeinsamen Referenzwert. Es handelt sich um die erste
PASCAL-Aufgabe. Das Ziel ist die Entscheidung, ob die Aussage aus
dem Text folgt. Die Datenprüfung vorab betrifft Anzahl, Verteilung,
Kennungen und übereinstimmende Referenzen. Es wurden noch keine
Ausgaben der Versuchsmodelle ausgewertet.

## Trennung

Gleiche normalisierte Texte oder gleiche normalisierte Hypothesen
bleiben transitiv zusammen. Maßgeblich sind Kleinschreibung,
Interpunktion und Leerraum entfernt. Der SHA256-Wert des kleinsten
Paarbezeichners jeder Komponente mit Präfix `nerva-12411:` gibt
modulo fünf die Gruppe an. Fünf Durchläufe. In jedem wird eine
Gruppe vollständig zurückgehalten. Alles zum Lernen Verwendete
liegt jeweils in den vier anderen Gruppen. Kein Abstimmen von
Schwellen an den zurückgehaltenen Paaren. Externe Vortrainingskorpora
sind damit nicht gegen Überschneidungen abgesichert.

## Drei getrennte Bedingungen

1. **Nur Urteile.** Pro Person zwei Eingänge für Ja und Nein.
   Die feste Schaltung lernt für jeden aktiven Eingang zwei Kontakte
   aus gleichzeitigen und zeitlich nachfolgenden Impulsen. Zwei
   Unterrichtsarten getrennt zeigen. In der Hauptbedingung lehren
   die neun übrigen Stimmen die ausgelassene Person, ohne Zugriff
   auf die Referenz. In der zweiten wird das bestätigte Ergebnis der
   Lernpaare verwendet. Der Test umfasst alle zehn Urteile mit
   stabilen, pseudonymen Personenkennungen ohne Text. Vergleiche
   mit ungewichteter Mehrheit und einem statistischen Schätzer.
   Bei gleichen Stimmen gilt Nein, zusätzlich halbe Treffer für
   Gleichstände als Sensitivitätsanalyse.
2. **Nur Text.** Ein lokal ausgeführtes Qwen2.5-Coder 7B antwortet
   einmal je Paar, ohne vorherige Beispiele und ohne Urteile. Nur
   die Wörter YES und NO gelten, Großschreibung und äußerer
   Leerraum unerheblich. Falsches Format zählt als Fehler.
   Daneben ein festes [mehrsprachiges Modell](https://huggingface.co/MoritzLaurer/mDeBERTa-v3-base-mnli-xnli)
   zur Erkennung von Folgerungen. Sein direktes Ja entspricht der
   größten der drei Ausgaben auf dem Kanal für Folgerung.
   Dieselbe neuronale Gewichtung wie in Bedingung 1 lernt aus
   festen Textmerkmalen und diesem vortrainierten Signal. Für
   den Hauptversuch unterrichten nur die zehn Urteile der
   Lernpaare. Für neue Paare liegen keinerlei Urteile vor.
   Den Unterschied zum direkten Signal separat berichten.
3. **Zusammen.** Die zehn menschlichen Urteile und die Textsignale
   gleichzeitig auf dieselben zwei Ausgänge geben. Vergleich zu
   beiden Einzelbedingungen. Dieser Zugang zu weiteren
   Beobachtungen ist ein Informationsvorteil.

Hauptkontrast ist der Unterschied der Trefferrate mit ausschließlich
menschlichen Beobachtungen und Lernen aus den jeweils neun anderen
gegenüber einfacher Mehrheit. Die beiden Textversuche sind
zusätzliche Prüfungen. Die Rolle der fünf Gruppen, Korrekturen und
Verschlechterungen je Verfahren, ausgeglichene Treffer,
Enthaltungen und eine Deckungskurve berichten. Gepaarte Intervalle
über die Komponenten aus 4 000 Ziehungen mit Start 12416.
Dies beschreibt die Streuung bei den trainierten Schaltungen.
Gemeinsame Personen und überlappende Lernmengen bleiben Abhängigkeiten.

Das zeitliche Lernen ist in diesem Versuch beaufsichtigt oder
durch andere Beobachtungen angeleitet. Eine Änderung der Paarregel,
der Auswahl, der Trennung oder der Definition von Erfolg nach
Kenntnis der Resultate muss getrennt ausgewiesen werden.
