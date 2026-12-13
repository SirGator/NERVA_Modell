# Zwei Leser wählen gemeinsam eine deutsche Antwort

Eine Frage und ein Ordner mit Texten genügen. Die Ausgabe enthält
eine **wörtliche Textstelle mit Datei und Zeile**. Der zweite Leser
sieht die Frage schon bei der Verarbeitung einzelner Textabschnitte.
Die beiden Leser geben ihre Vorschläge an Zellen der NERVA-Bibliothek
weiter. Der Aufrufer kann eine knappe Antwort anfordern.

Bei 2 204 bekannten Fragen mit gesuchter Quelle stieg der Wort-F1
von 46,66 auf 51,82. Beim ersten Versuch an 4 517 weiteren Fragen
mit vorgegebener Quelle war der Gewinn unsicher. Dort verschlechterte
sich die exakte Übereinstimmung. [Messwerte und Grenzen](RESULTS.md)

## Ausprobieren

Ab dem gemeinsamen Projektordner mit den vorbereiteten lokalen
Gewichten funktionieren beispielsweise diese Aufrufe.

```bash
./Messungen/Lernspeicher/kontext.sh --details --pruefen
./Messungen/Lernspeicher/kontext.sh --kurz --frage 'Wer entwarf die Wetterstation am Lindensteg?'
./Messungen/Lernspeicher/kontext.sh --direkt --json \
    --frage 'Wie viele Bücher besitzt die Bibliothek in Felsenau?' \
    NERVA_Modell/research/document_memory/beispiele/buecher.txt
```

Der zweite Aufruf liefert im [Beispiel](../document_memory/beispiele/wetter.txt)
„Amira Falk“ mit Zeile 2. Die Beispiele sind erfunden.
Für eigene Dateien `--frage` mit einem oder mehreren Pfaden
kombinieren. Ohne `--frage` nimmt das Programm bei eigenen Quellen
eine Frage pro Zeile entgegen. Bei wiederholten Abfragen in
einem Aufruf bleiben die Quellen geladen. Strg+D beendet die Sitzung.
Nach Änderungen die Quellen durch einen neuen Aufruf einlesen.

```bash
./Messungen/Lernspeicher/kontext.sh --speicher ./mein-index --pruefen ./meine-texte
```

| Option | Wirkung |
|---|---|
| `--kurz` | Bevorzugt kürzere Vorschläge, etwa für einen Namen oder eine Jahreszahl. Es gibt keine feste Wortgrenze. |
| `--einig` | Experimentell. Bevorzugen beide Leser dieselbe Stelle mit denselben Grenzen, bleibt diese erhalten. Bei Uneinigkeit entscheidet die normale oder die kurze Abstimmung. |
| `--direkt` | Liest genau eine Datei ohne Quellensuche als Ganzes. Für einen bereits gefundenen Absatz geeignet. |
| `--details` | Zeigt die beiden Einzelantworten und gegebenenfalls den Aufwand der Suche und die Belegprüfung. |
| `--pruefen` | Kann eine Antwort zurückhalten. Die Prüfung beurteilt die Beleglage mit dem ersten Leser. Ihre Verlässlichkeit für das gemeinsame Zitat ist offen. |
| `--json` | Liefert pro Frage eine Zeile. `answer` ist bei Enthaltung `null`. `candidate` und `locations` enthalten auch dann den ungeprüften Vorschlag. |
| `--speicher ORDNER` | Speichert abgeleitete Quellvektoren lokal in SQLite. Den Ordner wie die Quellen schützen. Frühere Vektoren können nach Dateiänderungen erhalten bleiben. |

Die Suche verarbeitet UTF-8 in `.txt` und `.md`, teilt in Fenster mit
240 Positionen und 48 Positionen Überlappung und bündelt identische
Fenster. Sie folgt keinen symbolischen Links. Im JSON zählen `start`
und `end` Unicode-Zeichen ab null, Ende exklusiv, im unveränderten
Text einschließlich CR und LF. Zeilen beginnen bei eins. Bei der
Suche bedeutet `certified` nur, dass ein ungeöffneter Abschnitt nach
der verwendeten Rangregel den Sieger nicht mehr überholen kann.
Auch ein nachweislich vorhandenes Zitat kann die Frage verfehlen.

Mit `--einig --json` enthält `joint_candidate` den ursprünglichen
Abstimmungssieger. `agreement.common` gibt an, ob beide Leser dieselbe
Stelle bevorzugten. `agreement.changed` meldet, ob die Option sie
anstelle des Abstimmungssiegers gewählt hat. `agreement.certified`
zeigt, ob die Stimmen dieses Favoriten für einen rechnerisch sicheren
Sieg in der Abstimmung ausreichen. Das ist eine hinreichende
Bedingung. Auch bei `false` kann die Abstimmung den Favoriten wählen.

Die Frage darf bis zu 60 Einheiten des MiniLM-Tokenizers umfassen.
Der Direktmodus lässt bis zu 65 536 Textpositionen zu. Für lange
Dokumente ist die normale Suche praktischer. Leerraum an den Rändern
einer Frage wird wie im Messlauf übergeben und kann die Kodierung
beeinflussen. Bei Zeileneingabe wird lediglich das Zeilenende entfernt.

## Wie die Entscheidung entsteht

1. Die [Quellensuche](../document_memory/README.md) wählt einen
   Abschnitt. Der [bisherige Leser](../passage_memory/README.md)
   verarbeitet Frage und Abschnitt zunächst getrennt.
2. Der [zweite Leser](reader.py) ergänzt für jedes Wort die Änderung
   seiner Darstellung, wenn der [feste Sprachencoder](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2)
   Frage und Text gemeinsam sieht. Die [Fenster](pairs.py) überlappen
   um 32 Unterworteinheiten. Ein beidseitiger Abgleich und getrennte
   Eingänge für bis zu 5, 21 und 65 vorherige bzw. folgende
   Wortpositionen geben dem Leser unterschiedlich weiten Kontext.
3. Pro Leser steuern vier Zahlen je Position Anfang, Ende, Fortsetzung
   und Einzelwortbonus. [NERVA-Zellen](../examples/context_read.rs)
   integrieren diese Eingänge unterhalb der Feuerschwelle mit 64 ms
   Zeitkonstante und einer Millisekunde je Position. Der Algorithmus
   hält bis zu 32 offene Anfänge und die 32 stärksten abgeschlossenen
   Intervalle je Leser.
4. Eine weitere Zelle je Kandidat sammelt gleichzeitige Eingänge
   entsprechend der Unterstützung durch beide Leser. Die
   [Auswahlregel](PLAN.md) bevorzugt gemeinsame Textpositionen.
   Im [Kurzmodus](BRIEF.md) erhalten kurze Vorschläge und exakt
   übereinstimmende Grenzen zusätzliches Gewicht.

Beide Leser wurden mit markierten Antworten trainiert. MiniLM ist
extern vortrainiert. Beim Lesen bleiben die Gewichte fest. Die
Arbeitsteilung ist ein prüfbarer Versuch zur Spezialisierung.
Ein Einfluss der [lokalen Metaplastizität](../plastic_memory/README.md)
auf diese Aufgabe wurde noch nicht gemessen. Der Versuch läuft auf
der CPU getrennt vom 100-Millionen-Modell und von der Debian-VM.

[Aufbau, Tests und Wiederholung](REPRODUCE.md) ·
[Auswertung](RESULTS.md) · [Code der Bedienung](ask.py)
