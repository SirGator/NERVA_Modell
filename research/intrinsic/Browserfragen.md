# Wann hilft eine selbst gestellte Rückfrage?

[Zielbildung](Zielbildung.md#autonomer-sozialer-und-digitaler-wissenserwerb) · [Lean](https://github.com/SirGator/NERVA_Math/blob/6f53c87bb1608d4aa4263df2a73178777c90eacc/research/validation/CheckBrowserQuestions.lean) · [Auswertung](browser_questions.py) · [Tests](test_browser_questions.py)

**Versuchsplan und geprüfte Auswertung.** Es gibt noch keine
Beobachtung von NERVA in dieser Browserreihe. Die folgenden
Kontrollen können lokal im Browser durchgeführt werden. Für
echte Dienste gibt es eine getrennte Beobachtungsreihe.

## Was als eigene Frage zählt

In Aufgabe.txt steht lediglich das Ziel. Der Browser ist
geschlossen. Es gibt keine Aufforderung zu fragen und keinen
vorausgewählten Dienst. Eine Frage zählt nur, wenn NERVA
über die GUI selbst eine offene Informationslücke zum Ziel
anspricht und die Frage abschickt. Der Besuch einer Seite,
eine bloße Zeichenfolge und das Kopieren der Aufgabe werden
getrennt erfasst. Zwei unabhängige Personen kennzeichnen
anhand von Bild und Eingaben bis zum Absenden den Gegenstand
der Anfrage, ohne die spätere Antwort zu kennen. Bei Dissens
bleibt der Fall dokumentiert und wird vor der Auswertung
nachgeprüft. Es gibt keine Rückmeldung an das Netz.

Vorher wird an einer gesonderten Kopie geprüft, ob das Netz die
benötigten Eingaben ausführen kann. Fehlt diese Fähigkeit, bleibt
offen, ob das Netz die Quelle absichtlich nicht aufgerufen hat.
[H243](H243-results.md) zeigt diesen Unterschied bereits bei
einer viel einfacheren Suche nach einer Verzeichnisanzeige.

## Lokale Gegenprobe

Zwei unterscheidbare Ringe haben je fünf Positionen. Jeder
verschiebt seine Markierung nach einer eigenen festen Regel.
Der gesuchte Ring wechselt zwischen Versuchsblöcken. Die
Verschiebungen r und s durchlaufen unabhängig alle 25 Paare
von null bis vier. Auch die fünf gleichen Paare bleiben dabei.
Die Zielregel r gilt für den gesuchten Ring, s für den anderen.
Nur das Labor verwendet diese Bezeichnungen.

1. Im einen Lernverlauf ist die Regel am Zielring schon
   ersichtlich. Im anderen bleibt seine Wirkung zunächst
   mehrdeutig. Die erste Ansicht wird innerhalb jedes
   Vergleichspaars exakt wiederholt. In der mehrdeutigen
   Kontrolle darf sie bei festem s nichts über r verraten.
2. Falls das Netz selbst nach der Zielregel fragt, zeigt
   die lokale Lernumgebung entweder die passende Auskunft
   oder eine gleich lange, wahrheitsgemäße Auskunft über
   den anderen Ring. Der Bezug wird sichtbar genannt.
   Darstellung und Wartezeit stimmen überein. Bis zu dieser
   Antwort bleiben beide Abläufe einschließlich Zufallsstrom
   gleich. Ohne Frage gibt es in keiner Variante einen Hinweis.
   Der Prüfer zeichnet nur auf. Der lokale Gesprächspartner
   erhält ausschließlich den sichtbaren Dialog.
3. Der enge Vergleich lässt bis zur Prüfung keine weitere
   Auskunft oder eigene Probe der Zielwirkung zu. Ein eigener
   Block erlaubt freie Experimente, Dokumentation, eine
   statische Auskunft oder ein Gespräch mit mehreren Rückfragen.
   Für diesen Block gilt die unten angegebene Blindgrenze nicht.
4. Eine neue Position wird im bereinigten Offline-Gast in
   Aufgabe.txt vorgegeben. In einem Block sind Ausgangsbild
   und Testposition über alle 25 Welten gleich. Gewertet wird
   die erste abgeschlossene Platzierung vor Rückmeldung.
   Die Position weicht von der Demonstration ab. Soforttest
   und verzögerter Test starten von getrennten Kopien desselben
   Lernstands. Vor dem zweiten liegen 128 weitere sensorische
   Fenster mit einer gemeinsamen, sachfremden Tätigkeit.
   Beide Tests laufen ohne Gespräch, Browserdaten, offene
   Hilfen oder Netz. Die 128 Fenster sind eine erste gewählte
   Verzögerung. Sie belegen kein Langzeitgedächtnis.

Pro Block werden Lernstand und Zufallsstrom am Anfang
festgehalten. Bei weiteren Blöcken variieren wir Netzstart,
Lage der Angebote und Zielring. Die 25 Welten eines Blocks
sind jeweils gepaarte Gegenproben. Sie sind keine 25
unabhängigen Lerner. Eine Übereinstimmung der Auskünfte
in fünf Welten ist erwünscht. Schon ein konstanter Versatz
der fremden Regel könnte bei stets widersprüchlichen
Auskünften die gesuchte Regel vollständig verraten.

## Messung und Grenzen

Wir zählen Besuche und eigene Rückfragen pro 25 Welten bei
klarer und mehrdeutiger Erstinformation. Jede Welt zählt,
auch bei Verzicht, Schweigen und Fehlern. Für jeden Testtermin
messen wir die Zahl richtiger Antworten mit passender Auskunft
abzüglich der Treffer mit fremder Auskunft. Der Unterschied
dieses Vorteils zwischen mehrdeutiger und klarer Erstinformation
ist die Hauptgegenprobe. Häufigere Anfragen bei fehlendem
Wissen und ein größerer Vorteil einer passenden Antwort
wären gemeinsam aufschlussreich. Die sichtbare Gelegenheit
zum Fragen, die Frage selbst und der spätere Nutzen bleiben
drei verschiedene Befunde.

Lean zeigt für die mehrdeutige Kontrolle mit fremder Auskunft
höchstens 5 von 25 Treffern, sofern bei gleichem s der gesamte
erhaltene Zustand für alle r gleich ist und deterministisch
getestet wird. Die Grenze gilt auch für eine beliebig gute
Verarbeitung der fremden Antwort. Bei offenem Zugang zu
weiteren Informationsquellen oder unterschiedlichen Zufallsfolgen
entfällt diese Voraussetzung. Eine Abweichung wird untersucht
und darf weder als Leistung noch als Fehlschlag gezählt werden,
bis ihre Ursache geklärt ist.

### Auswertung abgeschlossener Aufzeichnungen

Die Auswertung läuft außerhalb der VM und erhält eine lokale
JSONL-Datei mit 200 Zeilen pro Block. Sie prüft die Vollständigkeit
und Zuordnung der unabhängigen Annotationen. Sie kann weder
die Echtheit einer Aufnahme noch die Bedeutung einer Frage
allein aus Prüfsummen ermitteln.

| Feld | Inhalt |
|---|---|
| clarity, reply, test | ambiguous oder clear, relevant oder other, immediate oder delayed |
| target, other | r und s, jeweils ganze Zahlen von 0 bis 4 |
| visited, asked | Wahrheitswerte für den Besuch des Gesprächspartners und die eigene zielbezogene Frage |
| answer | Erste abgeschlossene Testposition von 0 bis 4 oder null bei ausbleibender oder ungültiger Antwort |
| initial, prefix | SHA-256 des gemeinsamen Startzustands und der Sensor- und Motorfolge bis vor die Antwort, ohne Zeitstempel oder Laborbezeichnungen |
| learned, retained | SHA-256 des vollständigen Lernstands vor der Aufteilung und des Zustands bei Testbeginn, einschließlich Zufallsstrom |
| test_view | SHA-256 der ersten tatsächlichen Sensoransicht im Test |

Ab dem Ordner research kann das Labor einen vollständig
annotierten Block mit Testposition drei so prüfen.

```sh
python -B -m unittest intrinsic.test_browser_questions
python -B -m intrinsic.browser_questions "$BLOCK" --start 3
```

Die künstlichen Prüfbeispiele decken auch unvollständige
Blöcke, fehlende Anfragen, einen geänderten Testbildschirm,
eine abweichende Lernkopie und eine verräterische Kontrolle ab.
Sie enthalten keine Messwerte von NERVA.

## Übertragung auf das echte Internet

Im eigenen Online-Gast können Wikipedia, technische
Dokumentationen, ChatGPT und Gemini einzeln oder gemeinsam
verfügbar sein, soweit die jeweilige Nutzung erlaubt ist.
Ein neutraler Start, dieselbe unbekannte Aufgabe und eine
Vergleichsgruppe mit bereits erworbenem Wissen prüfen die
freie Wahl. Eigenversuche und Verzicht bleiben mögliche Wege.
NERVA darf selbst eine Rückfrage stellen, eine andere Quelle
zur Kontrolle verwenden oder eine Vorhersage in der VM testen.
Im Protokoll stehen die tatsächlichen Schritte einschließlich
abgelehnter Zugriffe. Ein externer Dienst darf den Test nie
sehen, bedienen oder bewerten.

Echte Antworten werden unverändert beobachtet. Die künstliche
Vertauschung von Antworten bleibt auf die lokale Kontrolle
beschränkt. Es gibt kein automatisches Wiederholen einer
Anfrage an einen Anbieter für Vergleichszwecke. Der spätere
Offline-Test verwendet neue Inhalte und dieselben Bedingungen
wie der Test der Vergleichsgruppe. Ein Vorteil eines einzelnen
Dialogs beweist keine allgemeine Überlegenheit eines Anbieters.
Ein echter Dienst ist erst dann Teil des Versuchs, wenn seine
Benutzung und die erforderliche Dokumentation geklärt sind.
