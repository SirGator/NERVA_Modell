# Stimmen die ausgegebenen Zeilen mit den menschlichen Markierungen überein?

Diese Anschlussuntersuchung folgt auf die Messung der Belegprüfung.
Die binären Ergebnisse sind bekannt. Die Positionen der markierten
Sätze wurden bisher weder zum Lernen noch zur Auswertung verwendet.
Alle Gewichte, Merkmale, Antwortschwellen und fünf Gruppen bleiben
fest. Auch die Schwellen der Vergleichsregeln werden beibehalten.

* Für jede der 666 deutschen Fragen aus [Integreat QA](https://huggingface.co/datasets/digitalfabrik/integreat-qa)
  wählen wir die beste Stelle des Lesers mit MiniLM. Ihre Position
  wird vor dem Einlesen der Satznummern festgehalten. Bei der Prüfung
  der Belege gilt ausschließlich der jeweils zurückgehaltene Teil.
* Hauptmaß ist der Anteil der 666 Fälle mit einer belegten Fundstelle
  oder korrekter Enthaltung. Eine Fundstelle zählt nur dann, wenn
  alle von ihr berührten Zeilen in der Menge markierter Sätze liegen.
  Eine Enthaltung zählt nur bei leerer Zielmenge. Wir trennen diese
  Treffer von falschen Zeilen trotz möglicher Antwort, unbelegten
  Ausgaben und versäumten Antworten.
* Außerdem berichten wir den Anteil belegter Fundstellen unter den
  ausgegebenen Antworten und die Zahl mehrzeiliger Ausgaben. Die
  Annotationen nennen Sätze und enthalten keine genauen Antwortgrenzen.
  Auch bei korrekter Zeile kann der Wortlaut falsch oder unvollständig
  sein. Ein Rückgang der Zahl richtiger Ausgaben bei geringerer
  Fehlerquote ist möglich.
* Für den Vergleich mit der Ausgabe ohne Belegprüfung berichten wir
  auch die gepaarte Differenz nach erneutem Ziehen ganzer Seitengruppen
  mit Zurücklegen. 2 000 Durchgänge mit Startwert 5235, unveränderte
  eigene Kreuzvalidierung. Das Intervall beschreibt die Streuung
  bei festen Lernergebnissen und bereits bekannten binären Treffern.

Die erste Zeile trägt im Datensatz die Nummer null. Das entspricht
der [Nummerierung im Originalcode](https://github.com/digitalfabrik/integreat-qa-dataset/blob/b6c1f48f87c23321f2fe484d40a324bcc8e88c22/evaluation/tools/get_answers_llm.py#L125-L131).
Für Menschen zählt die Zeilenanzeige im Lesewerkzeug ab eins.
