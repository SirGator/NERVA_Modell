# Vorabfestlegung der Textmerkmale

Die Urteile der beiden Personengruppen sind ausgewertet. Die
800 Antworten des lokalen Qwen sind bereits aufgezeichnet und
vor der Auswertung versiegelt. Die Auswertung ihrer Treffer und
der Lauf des mehrsprachigen Folgerungsmodells stehen noch aus.

## Eigenständige Eingaben bei der Prüfung

Für die drei Textvarianten enthält die Testeingabe nur Prämisse
und Behauptung. Das mehrsprachige Modell wird mit beiden Segmenten
in dieser Reihenfolge aufgerufen, ohne Veränderung seiner Gewichte.
Die Stärke des Folgerungskanals nach Softmax wird in zehn gleich
breite Intervalle eingeteilt. Der stärkere der beiden übrigen
Kanäle (neutral oder widersprüchlich) verdoppelt die Zahl der
möglichen Adressen auf 20. Der Impuls an der gewählten Adresse
entspricht der direkten Entscheidung des Lesers.

Für den Oberflächenkanal bestimmen die folgenden Merkmale die
Adresse. Anzahl verschiedener in der Behauptung fehlender
Textbelege als Anteil ihrer Wörter in fünf gleich breiten
Intervallen, Übernahme aller Ziffernfolgen, Übereinstimmung
der expliziten Negation. Ein lokaler Impuls pro Merkmalgruppe.
Der Oberflächenkanal steht als einfache Kontrolle auch allein zur
Verfügung. Die Merkmale sind für die englischen Textpaare gewählt.
Der entsprechende Eingang der kombinierten Variante feuert im
selben Fenster wie der Folgerungskanal. Die Kontakte beider
Gruppen lernen aus den zehn getrennten Urteilen der Trainingspaare,
je eine Darbietung pro Urteil. Keine Wiederholung mit umgekehrten
Wahrheitswerten in dieser Reihe. Die Prüfeingaben der fünf
zurückgehaltenen Gruppen erscheinen bei den jeweils trainierten
Kontakten nur zum eingefrorenen Abruf.

Hauptvergleich der Textvarianten ist die kombinierte Ausgabe
gegen die direkte Entscheidung des vortrainierten Lesers. Zudem
getrennt beide Einzelkanäle, Qwen ohne Beispiele, ungewichtete
Entscheidung und die bisherige Abfrage externer Beobachter zeigen.
Qwen dient ausschließlich als fester Vergleich und wird weder zum
Erzeugen von Antworten noch zum Unterrichten der eigenen Kontakte
verwendet.

Die im [Plan](FIELD.md) genannte gemeinsame Prüfung addiert zu
beiden erlernten Textsignalen die zehn bereits gemessenen
Personenstrompaare aus dem unbestätigten Unterricht. Die Werte
werden über dieselben echten neuronalen Eingänge erneut simuliert,
ohne nachträgliche Gewichtung. Der Abruf setzt hier die externen
Urteile voraus. Er ist kein Maß für eigenständiges Textverständnis.
Die Hypothesen betreffen diese Merkmalsdefinition. Eine positive
Wirkung der Textgewichtung wird nicht vorausgesetzt.
