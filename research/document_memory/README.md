# NERVA beantwortet Fragen zu einer Textsammlung

Aus einer deutschen Frage wählt NERVA zuerst einen Text und dann
einen zusammenhängenden Ausschnitt. Die Ausgabe enthält die Fundstelle.
Das funktioniert offline mit eigenen UTF-8-Dateien. Die Aussage kann
trotz korrekter Fundstelle sachlich falsch oder unvollständig sein.

[Ergebnisse](RESULTS.md) · [Versuchsplan](PLAN.md) ·
[Zusatzversuch](FOLLOWUP.md) · [Aufbau und Wiederholung](REPRODUCE.md)

## Ausprobieren

Im eingerichteten Projektverzeichnis startet der erste Aufruf die
Beispiele. Die anderen beiden zeigen die Verwendung mit eigenen Dateien.
Die Dateien und Orte der Beispiele sind erfunden.

```bash
./Messungen/Lernspeicher/wissen.sh --details
./Messungen/Lernspeicher/wissen.sh "Meine Notizen" --frage "Wann wurde die Sternwarte eröffnet?"
./Messungen/Lernspeicher/wissen.sh protokoll.md archiv.txt --pruefen --json
```

Ohne eingerichteten lokalen Starter führt die
[Anleitung](REPRODUCE.md) vom Quelltext zum Aufruf von
[demo.sh](demo.sh). Bei angegebenen Dateien liest das Programm eine
Frage pro Zeile von der Standardeingabe, sofern kein `--frage`
angegeben wurde. Der Index bleibt während eines Aufrufs unverändert.
Nach einer Änderung der Dateien den Aufruf wiederholen.

| Option | Wirkung |
|---|---|
| `--frage TEXT` | Eine oder mehrere Fragen als Argumente übergeben. Die Option ist wiederholbar. |
| `--details` | Rang, Zahl vollständig gelesener Abschnitte und gegebenenfalls zurückgehaltenen Kandidaten zeigen. |
| `--json` | Pro Frage ein Objekt mit der Antwort, allen Fundorten des gewählten Textes und den Verfahrensdaten ausgeben. |
| `--pruefen` | Nach der Quellenwahl die [frühere Belegprüfung](../passage_memory/EVIDENCE.md) einschalten. Sie kann eine Antwort zurückhalten und irrt ebenfalls. |
| `--vollstaendig` | Nach Bedarf über die Grenze von acht Texten hinaus weiterlesen, bis die Modellentscheidung feststeht. Kann auf großen Sammlungen deutlich länger dauern. |
| `--speicher ORDNER` | Wiederverwendbare Wortvektoren der Quelldateien in einer lokalen SQLite-Datei ablegen. |

Das Standardverfahren gibt auch zu unbeantwortbaren Fragen einen
Vorschlag ab. Mit Belegprüfung kann `answer` den Wert `null` haben.
In `candidate` steht auch dann der verworfene Vorschlag. Für
Anwendungen mit Enthaltung ist deshalb allein `answer` maßgeblich.
`certified` gilt ausschließlich für die interne Rangentscheidung.
`residual` ist die obere Grenze des möglichen zusätzlichen Modellwerts.
Beide Felder sagen nichts über die Wahrheit der Antwort.

### Wie Quellen behandelt werden

* Dateien mit Endung .txt oder .md. Verzeichnisse werden rekursiv
  gelesen. Bei der Verzeichnissuche bleiben versteckte Einträge und
  symbolische Links außen vor. Keine Datenübertragung an einen Dienst.
* Die lokalen Fenster enthalten höchstens 240 Worteinheiten und
  überlappen um 48 Einheiten. Interpunktion zählt mit. Gleiche
  Abschnitte werden nur einmal bewertet. Das JSON enthält alle
  zugehörigen Dateipositionen. Zeilen beginnen bei eins. Die Felder
  `start` und `end` beziehen sich auf den ursprünglichen Unicode-Text
  ab null, einschließlich unveränderter Zeilenumbrüche, Ende exklusiv.
  Die Terminalansicht ersetzt Steuerzeichen durch Leerzeichen.
* Ohne `--speicher` bleiben die Vektoren im Arbeitsspeicher. Mit
  dieser Option bestimmt der aktuelle Textinhalt den Zugriff auf
  den Vektor. Änderungen führen zu neuen Einträgen. Gelöschte Texte
  sind aus der Suche entfernt. Frühere Vektoren können weiter in
  der Datei liegen. Der Speicher gehört deshalb in einen privaten
  Ordner und kann nach dem Beenden entfernt werden. Die Fragen
  werden dort nicht als zusätzliche Einträge gespeichert.

## Aufgabenteilung

Der [Index](search.py) vergleicht Wörter, Schreibweisen und
Vektoren des eingefrorenen mehrsprachigen
[MiniLM](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2).
Ein [trainierter Leser](../passage_memory/README.md) erzeugt
Ströme. NERVA-Potenziale entscheiden über Anfang und Ende des
Zitats. Zwei weitere gegensätzliche NERVA-Ausgänge
[lernen](../examples/fast_memory/evidence.rs) an Beispielen, welche
Quellen zur Frage passen. Der [Suchablauf](policy.py) bestimmt
anhand der verbleibenden Obergrenzen, welcher Abschnitt als Nächstes
gelesen wird. Der [Zusatzversuch](extend.py) verwendet dafür auch
einzelne Wortmerkmale.

Damit lässt sich die Frage nach selektiver Wahrnehmung aus dem
[Versuch zur Metaplastizität und Blickauswahl](../plastic_memory/RESULTS.md)
an realen Texten untersuchen. Die Suche ist eine funktionale Analogie
zur aktiven Auswahl. Der vorgelagerte Index erfasst alle Texte.
Die Lernbeispiele enthalten Quellzuordnungen. Der Leser wurde
überwacht trainiert. Die automatische Dämpfung synaptischer
Änderungen aus dem früheren Versuch ist hier ausgeschaltet.
Die neue Suche ist ein separates Forschungsprogramm auf der CPU.
Das 100-Millionen-Netz bleibt unverändert.
