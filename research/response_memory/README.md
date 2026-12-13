# NERVA formuliert einen Auftrag oder eine Antwort

[Messungen](RESULTS.md) · [Nachbau](REPRODUCE.md) · [Plan](PLAN.md) ·
[Vergleichsbedingungen](PROTOCOL.md) · [Zweisprachiger Leser](../continual_reader/README.md)

Der Schreiber braucht eine Absicht und die zugehörigen Angaben. Der
[Leser](../continual_reader/README.md) kann sie aus deutschen und englischen
Aufträgen gewinnen. Alternativ kann man sie direkt vorgeben. Für englische
Dialogantworten gibt man zusätzlich den Dienst und die gewünschte
Dialoghandlung vor. Der Schreiber ruft keine Daten ab und führt keine
Handlung aus. Auch eine Vollzugsmeldung ist ein Textvorschlag.

## Drei Beispiele

Nach dem [Aufbau](REPRODUCE.md) in `NERVA_Modell/research` ausführen.
Die freie Eingabe braucht zusätzlich den zweisprachigen Leser.

```bash
"$PYTHON" -B -m response_memory.ask --englisch 'Wie ist das Wetter in Dresden?'
"$PYTHON" -B -m response_memory.ask --absicht GET_WEATHER \
    --feld LOCATION=Bremen --feld DATE_TIME=morgen --erklaeren
"$PYTHON" -B -m response_memory.ask --dienst Hotels_4 \
    --feld 'inform.price_per_night=$420'
```

Die getesteten Textausgaben waren „What is the weather in Dresden?“,
„Wie wird das Wetter morgen in Bremen?“ und „The room is $420 per night.“
Die Ausgabe nennt den erkannten Auftrag bei freier Eingabe. Die
Zielsprache ist vorgegeben. Feldwerte werden wörtlich übernommen.
Datumsangaben wie „morgen“ bleiben auch im englischen Satz deutsch.

* `--erklaeren` zeigt Rollenfolge und Herkunft der Form.
* `--json` liefert die Struktur und für jedes eingesetzte Feld den Index
  und den halboffenen Zeichenbereich des Wertes in der Ausgabe.
* `--ruecklesen` versucht für MTOP bis zu drei Varianten und bevorzugt die
  erste, die derselbe Leser wiedererkennt. Das kann eine falsche erste
  Lesung bestätigen. [Die Gegenprobe](RETURN.md) zählt solche Fälle.
* `--feld notify_success` ergänzt eine Handlung ohne eigenen Wert. Im
  Dialogmodus ist mindestens ein befülltes Feld erforderlich.

## Eine fehlende Form an einem Beispiel zeigen

```bash
sample="$(mktemp -d)/station.json"
"$PYTHON" -B -m response_memory.ask --dienst Labor_1 \
    --feld inform.station=Kiel --feld inform.state=ready \
    --beispiel 'Kiel is ready.' --speichern "$sample"
"$PYTHON" -B -m response_memory.ask --dienst Labor_1 \
    --feld inform.station=Bonn --feld inform.state=offline --gelernt "$sample"
```

Im zweiten Prozess entsteht „Bonn is offline.“ Die Datei enthält
die Rollenfolge als Indizes, die festen Textteile und einen Hash der
Eingabestruktur. Alle Werte genau einmal und eindeutig einsetzen.
Die festen Teile dürfen keine weiteren Ziffern enthalten. Bei
ineinander vorkommenden Werten ist eine eindeutige Angabe unter
Umständen unmöglich. Die Demonstration legt eine neue lokale Datei an.
Bei der Abfrage hat eine schon verfügbare Antwort Vorrang. Ein Beispiel
hilft nur bei derselben Struktur einschließlich Dienst. Es verändert
keine Netzgewichte. Die Datei enthält die verbleibenden Worte des
Lehrsatzes im Klartext.

## Was wird gelernt?

1. [Aufbereitung](corpus.py) trennt Aufgaben von Lehrsätzen. Sie sortiert
   Adressen nach Rolle und Wert. Zwei gleiche Werte können zwei verschiedene
   Adressen haben. Die Reihenfolge der Referenz ist bei der Vorhersage
   unbekannt.
2. [Reihenfolge](order.py) lernt aus gezeigten Entscheidungen. Ein
   [Rust-Modul](../examples/fast_memory/phrases.rs) vergleicht die
   NERVA-Potenziale der richtigen Adresse und der stärksten anderen
   offenen Adresse. Es korrigiert nur unterschiedliche Kontakte, wenn
   der Abstand kleiner als eins ist. Die dynamische Variante kennt
   außerdem Position und letzte Rolle.
3. Bei der Ausgabe bleiben alle Adressen im Wettbewerb. Ein gehemmter
   Kandidat hat eine kleinere Chance auf eine Wiederwahl. Eine einzelne
   NERVA-Zelle je Adresse speichert dafür die kürzliche Auswahl. Die
   Zahl der Wahlen ist auf die Zahl der vorgegebenen Werte festgelegt,
   höchstens neun. Identische Eingabestrukturen teilen sich eine
   Rechnung. Das Wortmaterial beeinflusst die Sortierung gleicher Rollen.
4. [Formen](phrases.py) speichert häufige ganze Formen und Textstücke
   an Anfang, Ende und zwischen zwei benachbarten Rollen. Eine passende
   ganze Form hat Vorrang. Fehlt sie, sucht der Schreiber passende
   Stücke. Bei einem inneren Zwischenstück darf eine der Rollen unbekannt
   sein. Dort können falsche sprachliche Verbindungen entstehen. Der
   Schreiber schweigt, wenn eine benötigte Verbindung fehlt.

## Forschungsbezug

[Wen et al.](https://aclanthology.org/D15-1199/) untersuchen, wie ein
sprachliches Modell die noch auszugebenden Inhalte berücksichtigen kann.
Hier trennen wir die Auswahl einer Adresse, die Ausformulierung und das
Wiederlesen. [Dušek und Kasner](https://aclanthology.org/2020.inlg-1.19/)
untersuchen semantische Fehler beim Formulieren aus strukturierten Daten.
Unser [Rollentausch](audit.py) prüft konkret, welche Fehler bei gutem
Wortabgleich unbemerkt bleiben.

Die mathematische Untersuchung LR-0062 steht unter
`NERVA_Math/research/investigations/ResponseMemory.md`. Sie charakterisiert
die Stärke der Hemmung für beliebige begrenzte Antriebe. Die Studie
verwendet feste Kodierungen, markierte Rollen, Lernbeispiele, einen
externen Vergleich und einen separaten Wortbausteinspeicher. Sie zeigt
eine begrenzte Fähigkeit zur Formulierung. Die Entstehung der
Bedeutungsrollen und des Gesprächsziels im Gesamtnetz ist weiter offen.
