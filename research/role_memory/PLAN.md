# Vorabfestlegung · Eine Aufgabe vollständig lesen

Stand vor dem ersten Rollenlauf. Die bisherigen Ergebnisse zur
Absicht auf der deutschen [MASSIVE-Teilmenge](https://aclanthology.org/2023.acl-long.235/)
sind bekannt. Bisher wurden dafür keine Rollen vorhergesagt.
Im Lernmaterial wurden das Format, 55 Rollennamen, 75 781 Wörter
und die Zerlegbarkeit der markierten Angaben geprüft.
Die Testannotationen zu den Rollen bleiben bis zur Sicherung
der Vorhersagen geschlossen.

## Gemeinsame Aufgabe

Eine richtige Anfrage enthält die korrekte Absicht und genau
die korrekten Argumente mit Rolle, Anfang und Ende in der
Wortfolge. Das ist die Hauptmetrik. Zusätzlich die Absicht,
exakte Rollen unabhängig von der Absicht und Mikro-F1 der
markierten Spannen zählen. Die Zerlegung folgt der bisherigen
deutschen Wortzerlegung. Leerzeichen, Großschreibung und
Interpunktion sind keine Zielwerte. Jede Rolle hat einen
Beginn und eine Fortsetzung, daneben gibt es Wörter ohne Rolle.
Fehlt zu einer Fortsetzung ihr passender Vorgänger, beginnt
ohne Sequenzsuche eine neue Spanne. Unbekannte Zielrollen auf
der Prüfung müssen als fehlende Treffer zählen. Dieses eigene
Verfahren wird nur intern zwischen den Lesern verglichen.

Alle 2 974 offiziellen Testanfragen sowie die im früheren Versuch
definierten 2 831 strengen Fälle getrennt ausweisen. Zusätzlich
Treffer auf Spannen, deren normalisierte Wortfolge nie als
markiertes Argument im Training auftrat, und auf neuen Paarungen
aus Absicht und Rolle. Keine Aussagen über unbekanntes
Vortraining der Referenz. Paarweise 95-%-Intervalle aus 4 000
Wiederziehungen ganzer Gruppen gleicher normalisierter Texte,
Startwert 14001. Sie lassen den Lernlauf fest.

## Leser aus NERVA-Zellen

Der bestehende eingefrorene deutsche D-Leser bestimmt die
Absicht. Für die Weitergabe an die Rollenstufe während des
Lernens entstehen acht neue D-Leser. Jede normalisierte
deutsche Wortfolge landet über SHA-256 mit Präfix 14002 in
genau einer Gruppe. Ein Leser sieht beim Lernen nur sieben
Gruppen und liefert den Kontext der übrigen. Für alle
Entwicklungs- und Testvorhersagen die bisherige vollständige
Stufe verwenden. Kein wahrer Absichtskanal im Rollenleser.

Dieselbe lokale Regel mit Zielkanal und stärkstem Konkurrenten
wie beim D-Leser. Acht Durchgänge, von der Reihenfolge
unabhängige Stichprobenkennungen, zeitlich gemittelte Kontakte.
Die Wortfolge bleibt je Anfrage geordnet. Vergleiche

1. Wort, Wortanfang, Wortende und Form der Zeichen,
2. zusätzlich Nachbarwörter, Wortteile, Position und Wortpaare,
3. zusätzlich die vorhergesagte Absicht,
4. zusätzlich gemeinsame Kanäle von Absicht und Wortumgebung,
5. zusätzlich gelernte Übergänge vom vorherigen Rollenkanal.

Im fünften Weg sind beim Unterricht die vorherigen Rollen
bekannt. Beim freien Abruf liegen nur die Potenziale vor.
Das beste zulässige Gesamtmuster wird durch dynamische
Programmierung berechnet. Die Grammatik erlaubt die Fortsetzung
ausschließlich nach derselben Rolle. Zusätzlich zum Vergleich
der Wege die letzte Stufe bei unterbrochenen Übergängen und
bei einem zwischen Anfragen verschobenen Absichtssignal prüfen.
Siehe [Collins](https://aclanthology.org/W02-1001/) für die
Vorgeschichte von Sequenzlernen und [Goo et al.](https://aclanthology.org/N18-2118/)
für die Verbindung von Rollen und Absichten. Hier sind
Eingangskodierung und Sequenzsuche explizit vorgegeben.

Wähle die Stufe mit den meisten vollständig richtigen
Entwicklungsantworten, bei Gleichstand die frühere.
Der Hauptvergleich ist diese Auswahl gegen die Stufe mit
Nachbarwörtern ohne Absicht. Zähle zusätzlich die Kontakte.
Ein Vergleich unterschiedlich vieler Kontakte ist kein
isolierter Nachweis für eine bestimmte Verschaltung.

## Referenz und Ablauf

Einen zweiten Leser aus dem vortrainierten
[deutschen GELECTRA-Modell](https://huggingface.co/deepset/gelectra-base)
mit gemeinsamer innerer Darstellung und getrennten Ausgängen
für Satz und Wörter auf denselben Anfragen anpassen.
Je Wort den ersten Teil verwenden. Gleiche Gewichtung der
mittleren Kreuzentropie der Absichten und der nicht aufgefüllten
Wörter. Zwölf Durchgänge mit eigener Entwicklungswahl über
vollständige Antworten wie bei NERVA. Das ist ein interner
Vergleich mit einem spezialisierten vortrainierten Modell.

Kein Nachkommentieren oder Auslassen schwerer Beispiele. Zuerst
alle Einstellungen auf der Entwicklung festlegen und die
Vorhersagen beider Systeme ohne Testrollen speichern. Erst dann
gemeinsam prüfen. Korrekturen und die Entscheidung zwischen
Kontextwechsel und dauerhafter Änderung werden in einem
getrennten Versuch mit eigenem Vorabplan untersucht.
