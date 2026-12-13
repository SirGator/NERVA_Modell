# Vorabfestlegung · Wann ist eine weitere Formulierung nützlich?

Eine Frage kostet eine zusätzliche Äußerung. Die Hypothese ist,
dass eine gelernte Schätzung der **möglichen Verbesserung** die
Anfragen bei gleichem Aufwand besser auswählt als der bloße
Abstand zwischen den zwei führenden Potenzialen. Die Alternativen
sind eine eigene Schätzung des Fehlerrisikos und eine zufällige
Wahl. Die Versuchsidee knüpft an die Unterscheidung zwischen
Klassifikation und Weitergabe bei [Mozannar und Sontag](https://proceedings.mlr.press/v119/mozannar20b.html)
und an Rückfragen zur Absicht bei [den Hengst et al.](https://arxiv.org/abs/2403.18973)
an. Hier wird weder ein Experte mit sicherem Zielwert noch
eine statistische Deckungsgarantie vorausgesetzt.

## Bereits bekannt

NERVAs frühere Entscheidungen auf der offiziellen deutschen
[MASSIVE-Fassung](https://aclanthology.org/2023.acl-long.235/)
sind bewertet. Diese Daten stecken auch in diesem Versuch.
Neu sind die Perspektive des ersten Texts, die Zweitbeobachtung
und die Wahl der Rückfrage. Beim Verfassen dieses Plans sind
die ungefähre Paarzahl und das Datenformat bekannt. Das Modell
wurde bisher nicht auf die zusätzlichen deutschen Texte angewandt.
Das ist eine interne Untersuchung der Robustheit und keine
unabhängige neue Aufgabenfamilie.

## Zwei Sichten auf dieselbe Quelle

* A stammt aus der [DeepL-Übersetzung der Deutschen Telekom](https://huggingface.co/datasets/deutsche-telekom/NLU-Evaluation-Data-en-de).
  B ist die lokalisierte de-DE-Fassung von MASSIVE. Die
  normalisierte englische Ausgangsfolge muss exakt übereinstimmen.
  Nur ein eindeutiger normalisierter A-Text pro englischer Folge
  ist erlaubt. Die Stelle im MASSIVE-Korpus verbindet Englisch
  und Deutsch. Weder englische Wörter noch fremde Zielkategorien,
  Aufgabenangaben, Entitäten, IDs oder Sprecher gehen in den Leser.
  Das Ziel ist die zur MASSIVE-Anfrage gehörende Absicht.
* Die Ansichten sind unterschiedliche Übersetzungen. Eigennamen,
  Inhalte und vereinzelt auch der intendierte Sinn können abweichen.
  A und B müssen verschiedene normalisierte deutsche Folgen sein.
  Weder deutsche Ansicht noch englische Quelle darf in einer
  vorigen Teilmenge aufgetreten sein. Auch verworfene Zeilen
  zählen zum Ausschluss. Innerhalb einer Teilmenge zuerst
  vorkommende disjunkte Paare verwenden. B wird durch die
  Messumgebung verdeckt gehalten, bis eine Auswahl feststeht.
  Das ist eine Simulation einer Antwort auf die Bitte um eine
  andere Formulierung. Die Antwort hängt nicht vom Fragetext ab.
* Die allgemeine D-Stufe aus dem [vorigen Versuch](../allocation/README.md)
  bleibt eingefroren. Für den Unterricht der Rückfragezellen
  werden in acht Gruppen auf dem ursprünglichen Lernmaterial
  neue D-Modelle mit je sieben Gruppen aufgebaut. Für jede
  Rückfragelektion stammt die Vorhersage von einem Modell ohne
  die Gruppe der Lektion. Verbinde vor der Aufteilung alle
  Lernzeilen mit gemeinsamer englischer oder deutscher Folge
  in einer der Ansichten transitiv. Das Wörterbuch jeder Runde
  gilt nur für die damaligen sieben Gruppen. Keine Nutzung der
  Entwicklungs- und Prüfkategorien in diesen Schritten.

## Lesen und Lernen

Die zweite Sicht trägt zusätzlich ihre 60 Potenziale zum
ersten Vektor bei. Der Beitrag wird mit einem gemeinsamen
Gewicht aus {0, 0,5, 1, 2, nur B} skaliert. Maß ist die höchste
Trefferzahl der im Unterricht ausgelassenen Paare bei ständiger
Rückfrage. Bei Gleichstand die kleinere Gewichtung. Damit hängt
die Kombination nicht von der jeweiligen Fragestrategie ab.

Die frühe Antwort, die spätere kombinierte Wahl und die zugehörige
Lehrkategorie erzeugen drei Ereignistypen. Falsch zu richtig,
richtig zu falsch oder gleichbleibende Richtigkeit. Zusätzlich
ist die Richtigkeit der ersten Wahl einzeln beobachtbar. Eine
lokale Zelle zählt pro aktivem Empfangskanal Darbietungen und
die entsprechenden Koinzidenzen. Auf dem Nutzenweg verstärkt
eine Berichtigung den erregenden, eine Verschlechterung den
hemmenden Kontakt um je eine Zähleinheit. Auf dem Risikoweg
zählt jeder frühe Fehler. Beide Wege teilen durch die Zahl der
jeweils aktiven Darbietungen plus 24 und summieren nur die
aktuellen Kanäle. Das ist beaufsichtigtes Lernen aus einem
später gezeigten Ziel, ohne Rückpropagation oder Testfeedback.
Die Ereignistypen und die Normierung sind konstruiert.

Die Kanäle enthalten nur die erste Beobachtung. Feste monotone
Intervalle für die Abstände der ersten drei Potenziale, absolutes
Maximum, Abstand zum Mittel, Streuung, Anteil bekannter Wörter
und Zeichenmerkmale, Eingangsmenge und Wortzahl. Dazu die
beiden führenden Kategorien, ihr Paar und Verbindungen des
Abstands mit dem Sieger, der Wortabdeckung und der Textlänge.
Jede Messgröße hat einen aktiven Kanal. Die genaue Einteilung
liegt im Quellcode vor Öffnung der Prüfergebnisse fest. Als
einfacher Vergleich dient der kleinste Abstand der beiden
stärksten Ausgänge. Gleiche Werte trennt SHA-256 des ersten
normalisierten Texts mit Präfix 13001.

## Auswertung

* Hauptvergleich ist der Nettogewinn der gelernten Nutzenauswahl
  gegenüber der Abstandsregel auf der neuen A-Ansicht im Test.
  Beide erhalten genau den ganzzahligen Anteil von 20 Prozent
  der Fälle. Geordnet wird nur anhand des ersten Texts.
  Hinzu kommen 5, 10, 40, 100 und 0 Prozent, Fehlerrisiko,
  zufällige Rangfolge und die theoretische Obergrenze unter
  Kenntnis aller Folgen. Jeweils richtige Anfangs- und Endwahl,
  geänderte Entscheidungen, gewonnene und verlorene Treffer,
  erkannte frühe Fehler sowie Anzahl der Fragen ausweisen.
  95-%-Intervall für den gepaarten Unterschied mit 4 000
  Wiederziehungen ganzer Paare, Start 13002. Die Frageauswahl
  bleibt fest. Das Intervall gilt für diese ausgewählten
  Entscheidungen und erfasst keine Unsicherheit über neue Kurse.
* In der fortlaufenden Variante liegt der Grenzwert je Weg
  zwischen dem letzten ausgewählten und ersten ungewählten
  Entwicklungsfall bei 20 Prozent. Gleichstände über die
  gleiche Textordnung. Das tatsächliche Prüfbudget ist dann
  variabel. Die Wahl der im Werkzeug benutzten Strategie
  erfolgt ausschließlich über den Nettoertrag in der Entwicklung
  bei festem Budget. Bei Gleichstand Abstand, Risiko, Nutzen.
  Getrennte Kontrollen für einen bloß kopierten ersten Text
  und für eine zufällig falsch zugeordnete Zweitbeobachtung
  unter denselben Anfragen. Zufallszuordnung durch zyklische
  Verschiebung in der Reihenfolge nach Präfix 13003.
* Vor dem Öffnen der Testziele werden die Erstentscheidungen,
  Rückfragen und danach die Entscheidungen mit Zweitsicht
  in getrennten Dateien gesichert. Die Bedingung mit allen
  Zweitsichten dient auch der nachträglichen Fehleranalyse.
  Die stärkere GELECTRA-Referenz des alten Versuchs erhält
  zur Einordnung dieselben ersten und zweiten Texte. Ihr
  Mischgewicht und ihre Schwelle werden auf der Entwicklung
  bestimmt. Ein relativer Leistungsvorteil ist nicht vorausgesetzt.
  Keines ihrer Signale darf eine NERVA-Lektion steuern.

G19 aus dem Mathematikprojekt verlangt eine vollständige Trennung
der hinreichend sicheren und deutlich falschen Prognosen im
selben Zustand. Ein durchschnittlicher Vorteil von Rückfragen
genügt dafür nicht. Auch die Verzerrung durch selektiven Zugang
zu Rückmeldungen bleibt zu prüfen.
