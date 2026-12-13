# Ein Leser für deutsche Geschichten

Wer reist wohin? Wo bleibt der Koffer, wenn seine Besitzerin ihn ablegt?
Der kleine Leser lernt an solchen Fragen, welche Wörter er verknüpfen
muss. Er kann den Namen aus einem früheren Satz übernehmen und bei der
Antwort bekannte Wörter erzeugen oder gelesene Namen und Orte kopieren.

**Das ist ein enger Forschungsversuch.** Bei 20 neuen Fragen mit
vertrauten Satzformen waren alle Antworten vollständig richtig. Bei
20 alltagssprachlichen Fassungen derselben Fragen war keine vollständig
richtig. Der Leser gibt auch unsinnige Sätze aus. „Unbekannt.“ ist
eine gelernte Antwortform und keine zuverlässige Prüfung auf Irrtümer.

[Messungen und Grenzen](RESULTS.md) · [Versuchspläne](PLAN.md) ·
[Training und Reproduktion](REPRODUCE.md) ·
[Implementierung in Rust](../examples/fast_memory/sequence.rs)

Für frei formulierte Sachfragen untersucht der
[Leser für Textstellen](../passage_memory/README.md) eine andere
Ausgabeform. Er zitiert den vorliegenden Text mit Zeilennummer.

## Lokal ausprobieren

Im gemeinsamen Projektordner liegt eine geprüfte, eingefrorene
Ausführung. Zum Lesen genügen das mitgelieferte Programm und Python.
Der folgende Aufruf zeigt mehrere Geschichten mit Fragen.

```bash
./Messungen/Lernspeicher/sprache.sh
```

Eigene Texte lassen sich direkt eingeben oder über eine Datei einlesen.

```bash
./Messungen/Lernspeicher/sprache.sh lesen <<'EOF_TEXT'
Rita startet in Köln. Sie nimmt den Koffer mit.
Sie fährt nach Bremen. Sie hinterlegt den Koffer.
Sie reist nach Berlin. Wo ist Rita? Wo ist der Koffer?
EOF_TEXT
```

Bei der geprüften Gewichtsdatei lautet die Ausgabe

```text
Rita ist in Berlin.
Der Koffer ist in Bremen.
```

Eine Zeile mit `---` beginnt eine neue Geschichte. Ein Fragezeichen
löst die Antwort aus. Für jede Frage werden die bisherigen Aussagen
der Geschichte neu eingelesen. Antworten werden dabei weder als
Tatsachen hinzugefügt noch als Unterricht verwendet. Der Modus
`spur` schreibt zusätzlich die Entscheidungen im JSON-Format auf den
Fehlerausgabekanal.

Die Eingabe verwendet einzelne Wörter und Satzzeichen mit exakter
Großschreibung. Satzgrenzen folgen Punkt, Ausrufezeichen oder
Fragezeichen. Abkürzungen und mehrteilige Namen können den Leser
verwirren. Pro Frage gelten maximal 128 Aussagen, 128 Wörter und
Satzzeichen pro Satz sowie insgesamt 256 Ausgänge einschließlich
des festen Vokabulars von 99 Einträgen. Die Ausgabe endet am
gelernten Endsymbol oder spätestens nach 24 Schritten.

## Zwei neue Wörter lehren

Die [vier Unterrichtsbeispiele](lessons.jsonl) legen für die erfundenen
Wörter „norkt“ und „femmt“ unterschiedliche Folgen fest. Danach folgt
[eine neue Geschichte](learned.txt) mit anderen Namen und Orten.
Zum Lernen wird die lokale CPU-Installation von PyTorch benutzt.
Die Ausgabe erhält einen neuen Dateinamen. Das Ausgangsmodell bleibt
unverändert.

```bash
s=./Messungen/Lernspeicher/sprache.sh
texte=NERVA_Modell/research/sequence_memory
versuch=$(mktemp -d)
"$s" lesen < "$texte/learned.txt"
"$s" lernen "$texte/lessons.jsonl" "$versuch/leser.json" norkt femmt
"$s" lesen "$versuch/leser.json" < "$texte/learned.txt"
```

Vor dem Unterricht nennt die geprüfte Fassung zweimal Bonn. Danach
nennt sie für „norkt“ Mainz und für „femmt“ Bonn. Pro Wort ändern
sich 16 Eingabewerte. Ein neues Wort muss in mindestens zwei
Unterrichtszeilen vorkommen. Eine Zeile enthält eine Liste von
Aussagen unter `sentences`, eine Frage unter `question` und die
vorgeführte vollständige Antwort unter `answer`. Deren Wörter
müssen als Ausgabe bekannt oder aus den Eingaben kopierbar sein.
Das Verfahren ergänzt keine neuen grammatischen Konstruktionen
oder frei verfügbaren Ausgabewörter.

## Was wird von NERVA ausgeführt?

Der aktuelle Leser hat 30 155 trainierte Zahlen. Ein bidirektionales
rekurrentes Netz verarbeitet jede Aussage. Es wählt Wörter für
Adresse, Quelle und einen möglichen Bezug im nächsten Satz.
Weitere trainierte Werte steuern, ob eine Bindung geschrieben und
ob ein bereits gespeicherter Wert übernommen wird. Ein getragener
Gegenstand kann dadurch auf die Person verweisen. Beim Ablegen kann
das Modell stattdessen ihren gegenwärtigen Ort speichern.

Für eine Frage prüft der Leser zuerst, ob eine Bindung vorliegt.
Ein rekurrenter Ausgabeteil wählt anschließend für jedes Wort
zwischen einer gelernten Wortverteilung, einer Kopie aus der Frage
und bis zu zwei Speicherzugriffen. Das letzte ausgegebene Wort
beeinflusst den nächsten Schritt. Die Antwortlänge, der Fragetyp,
die gesuchte Person und die Sollantwort gelangen beim Test nicht
in den Leser. Die Form der Eingaben und die verfügbaren Operationen
sind in der Architektur festgelegt.

In der ausgelieferten Variante laufen die rekurrenten Berechnungen
und die Auswahl der stärksten Aktivierung in Rust auf der CPU.
Die schnellen Adressbindungen und der einzelne Satzbezug werden über
Synapsen der NERVA-Simulation geschrieben und ausgelesen. Vier aktive
Eingänge speisen die Neuronen für die möglichen Ausgabewörter.
Ihre gemessenen Potenziale entscheiden mit über die nächste Auswahl.
Der Rust-Code setzt die Gewichte explizit mit der Korrekturregel
und nutzt `Simulation<NoPlasticity>`. Die längerfristigen Gewichte
kommen aus überwachtem Training mit PyTorch und vollständigen
Antworten. Das Experiment greift weder in den Debian-Gast noch in
das laufende Observatorium ein.
