# Vom einzelnen Antwortwort zum deutschen Satz

## Vor dem ersten Lauf

Zwei selbst verfasste [Unterrichtsgeschichten](unterricht.txt)
enthalten zwölf vollständig beantwortete Fragen. Es gibt kein
Übersetzungswörterbuch und keine Weiterverwendung englischer
Wortbedeutungen. Der Vorrat an Speicheroperationen aus der
[bAbI-Prüfung](READING.md) bleibt gleich. Ein neues Ausgabeverfahren
soll aus je mehreren Beispielen desselben Frageformats ermitteln,
welche Wörter konstant bleiben, welche es aus der Frage übernehmen
kann und an welcher Stelle der abgerufene Wert stehen soll.

Die [neue Geschichte](geschichte.txt) enthält andere Namen, einen
neuen Gegenstand und andere Städte. Eine zweite Person lenkt ab.
Der Schlüssel soll in Köln bleiben, er war vorher in München.
Lea soll in Lübeck sein, Noah in Hagen. Gewertet werden die vier
vollständigen Sätze. Weitere Prüfungen variieren Aussagen, die
Position der Ablenkung und das Ablegen des Gegenstands. Unbekannte
Satzformen sollen explizit auffallen. Bei fehlender Information
ist keine Ortsangabe zulässig.

## Ergebnisse und Beispiel

Die Suche trifft alle zwölf Unterrichtsantworten. Beim Lernen werden
die englischen Satzmuster verworfen. Ein Verb, das den Ort einer Person
ändert, führt zur Verknüpfung von Person und Ziel. Mitnehmen verknüpft
den Gegenstand mit der Person. Beim Ablegen wird der jetzt erreichte
Ort kopiert. Aus den Beispielantworten werden drei Satzformen
abgeleitet. Die Ausgabeschicht ersetzt darin die veränderlichen Wörter.

In der neuen Geschichte fährt Lea mit einem Schlüssel von München
nach Köln. Sie legt ihn dort ab und fährt nach Lübeck. Noah reist
unabhängig davon nach Hagen. Die Ausgabe des Programms lautet

> Der Schlüssel ist in Köln.
> Vor Köln war der Schlüssel in München.
> Lea ist in Lübeck.
> Noah ist in Hagen.

Die [zusätzlichen Proben](tutor_audit.py) kombinieren zwei
Personengruppen, zwei Reiseverben an zwei Stellen, Mitnahme oder
Ablegen und drei Positionen für die Ablenkung. Alle 192 vollständigen
Antworten der 48 Varianten stimmen. Diese Varianten wurden als
Funktionsprüfung konstruiert. Sie sind kein unabhängiger Test für
allgemeines Deutschverständnis. Bei einer Frage ohne zugehörigen
Ort liefert das Programm `[unbekannt]`. „Tara wandert nach Ulm.“
fällt als unbekanntes Satzmuster auf.

## Lokal ausführen

Aus dem Projektordner mit den installierten Rust-Abhängigkeiten
und Python ab 3.11

```bash
NERVA_Modell/research/fast_memory/demo.sh
NERVA_Modell/research/fast_memory/demo.sh --lesen <<'STORY'
Ronja fährt nach Bremen.
Ronja nimmt den Stift mit.
Ronja reist nach Lyon.
Wo ist der Stift?
Wo war der Stift vor Lyon?
STORY
```

Der zweite Lauf antwortet „Der Stift ist in Lyon.“ und „Vor Lyon
war der Stift in Bremen.“ Die Beispiele werden vor jedem Lauf neu
gelernt. Der Zustand einer Geschichte endet mit dem Prozess.
Das Skript verwendet eine bereits gebaute Binärdatei, wenn ihr
absoluter Pfad in der Umgebungsvariable `MODEL` steht.

### Eigenen Unterricht verarbeiten

Nach dem [Bau](README.md) aus `NERVA_Modell/research` mit einem
neuen privaten Ausgabeordner

```bash
umask 077
D=$(mktemp -d)
python3 -B -m fast_memory.tutor "$MODEL" --teach fast_memory/unterricht.txt > "$D/train.json"
python3 -B -m fast_memory.tutor "$MODEL" --use "$D/train.json" < fast_memory/geschichte.txt
python3 -B -m fast_memory.tutor_audit "$MODEL" "$D/train.json" fast_memory/geschichte.txt
```

Im Unterricht steht pro Zeile eine Aussage oder eine Frage mit
Antwort. Eine Leerzeile beginnt eine neue Geschichte. Der Leser
unterscheidet Groß- und Kleinschreibung. Jedes variable Wort ist
ein einzelnes alphabetisches Wort. Die Mustererkennung gruppiert
Fragen nach Wortzahl. Innerhalb einer Gruppe müssen die Antwortsätze
gleich lang sein. Anhand der Variation erkennt das Programm
Konstanten, aus der Frage kopierte Wörter und genau einen
abzurufenden Wert. Zufällig gleichbleibende Wörter können dabei
falsch als Konstanten gelernt werden. Die [Quellen](tutor.py)
zeigen diese Annahmen ausdrücklich. Weder die Satzstellung noch
das Erkennen der Wortgrenzen wird hier durch Impulse gelernt.
