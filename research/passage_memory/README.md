# Deutsche Sachfragen zu einem eigenen Text

Der Leser findet auf eine frei formulierte Frage einen zusammenhängenden
Ausschnitt in einer UTF-8-Datei. Er zeigt die Zeile dazu an. Die
optionale Belegprüfung kann einen unsicheren Vorschlag zurückhalten.
Die [Messungen](RESULTS.md) zeigen, wie häufig sie sich dabei irrt.
Das Verfahren kann weder mehrere Stellen frei zusammenfassen noch
die Behauptungen im Text auf Wahrheit prüfen.

## Ausprobieren

Im gemeinsamen Projektordner liegt eine geprüfte lokale Ausführung.
Alle Fragen bleiben auf dem Rechner. Der erste Aufruf führt die fünf
[Beispielfragen](fragen.txt) zum [fiktiven Forschungsschiff](beispiel.txt)
aus. Für den zweiten Aufruf eine eigene Datei angeben.

```bash
./Messungen/Lernspeicher/sachfragen.sh
./Messungen/Lernspeicher/sachfragen.sh mein-text.txt --frage "Wo begann die Reise?"
```

Ohne `--frage` liest das Werkzeug bei einer eigenen Datei eine Frage je
Zeile, bis die Eingabe mit Strg+D endet. Der Text wird einmal aufbereitet.

| Option | Bedeutung |
|---|---|
| `--eigen` | Nur selbst gelernte Wortmerkmale. Die Belegprüfung entfällt. |
| `--ohne-pruefung` | Zusätzliche MiniLM-Merkmale verwenden und immer die beste Stelle zeigen. |
| `--details` | Alternative, Abstand, verfügbare Belegaktivierung und auch zurückgehaltenen Text anzeigen. |
| `--json` | Je Frage ein Objekt mit Antwort, Kandidat, Zeilennummern und Zeichenpositionen. |

Die JSON-Felder `start` und `end` begrenzen den Ausschnitt in
Unicode-Zeichen ab null, Ende exklusiv. Die Zeilennummern beginnen bei
eins. Bei Enthaltung ist `answer` gleich `null`. `candidate` enthält
auch dann den abgelehnten Vorschlag. Für eine Anwendung, die solche
Vorschläge unterdrücken soll, ist allein `answer` maßgeblich.

Im Beispiel findet der Leser mit zusätzlichem Sprachencoder die Stelle
„sechs Wochen“ in Zeile 5. Zur Frage nach dem Kapitän nennt er keinen
Namen. Ohne die Prüfung gibt er „Albatros“ aus, den Namen des Schiffs.
Die Handbeispiele dienen der Bedienung. Die quantitative Auswertung
erfolgt auf externen Daten.

## Wie die Antwort entsteht

1. [Form und Wortumgebung](features.py) werden aus dem sichtbaren Text
   berechnet. Für die erweiterte Variante liefert ein eingefrorener
   [MiniLM-Encoder](encode.py) pro Wort zusätzlich 384 Zahlen. Die
   Frage und der Text durchlaufen ihn getrennt.
2. Der [trainierte Leser](model.py) ordnet Fragewörter den Textwörtern
   zu, berücksichtigt lokale Nachbarschaften und erzeugt vier Impulse
   pro Position. Seine Gewichte werden mit PyTorch und markierten
   Antwortstellen gelernt. Die Berechnung braucht den gesamten Text.
3. Die [NERVA-Zellen](../examples/fast_memory/passage.rs) halten die
   beiden besten offenen Anfänge und abgeschlossenen Antworten fest.
   Pro Wort werden alte Ladungen mit exp(−1/64) weitergeführt und
   durch einen Impuls ergänzt. Ein Abschluss oder Einzelwortzuschlag
   wirkt nur auf die abgeschlossene Antwort. Die Auswahl der stärksten
   Positionen hat linearen Zeitbedarf und konstant viele laufende
   Zustände. Diese Aussage gilt allein für die Auswahl. Die Übergabe
   der Signale im Versuchsprogramm, Merkmalsberechnung und das
   Training haben eigenen Speicherbedarf.
4. Die [Belegprüfung](../examples/fast_memory/evidence.rs) lernt aus
   markierten Beispielen mit lokalen Korrekturen gegensätzlicher
   synaptischer Beiträge. Sie prüft, ob der Text zur Frage einen
   Beleg enthalten könnte. Ob der gewählte Ausschnitt selbst richtig
   ist, muss separat gemessen werden.

Die Voreinstellung verwendet MiniLM und die an 666 deutschen Beispielen
gelernte Belegprüfung. Das ist ein hybrides Forschungssystem außerhalb
des Großmodells. Zur Laufzeit werden keine Antworten eines generativen
Sprachmodells aufgerufen. Bis zu 65 536 Worteinheiten je Text und 256 je
Frage sind zulässig. Solch lange Eingaben können viel Speicher belegen.
Die gemessene Leistung betrifft die Texte der genannten Datensätze.

[Vorabplan](PLAN.md) · [Vergleich](COMPARISON.md) ·
[Abstand](SELECTIVE.md) · [Belegprüfung](EVIDENCE.md) ·
[Satzpositionen](LOCATION.md) · [Reproduktion](REPRODUCE.md)
