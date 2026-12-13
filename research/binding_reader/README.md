# NERVA liest Zitate mit zeitlich gekoppelten Wortgrenzen

Dieser Versuch verbindet einen deutsch vortrainierten Sprachencoder
mit dem Zellmodell von NERVA. Der Leser findet einen zusammenhängenden
Ausschnitt aus dem vorgelegten Text. Für Bilder und PDF-Seiten liest
zuerst der [Seitenleser](../visual_reader/README.md) die Schrift aus
den Pixeln. Ein HTML-Beleg zeigt die ausgewählte Stelle im Text oder
die gelesenen Zeilen auf dem Originalbild.

[Ergebnisse](RESULTS.md) · [Quellenwahl und Hemmung](CHOICE.md) ·
[Wiederholung](REPRODUCE.md) · [Plan vor Trainingsbeginn](PLAN.md) ·
[Mathematische Grenzen](../../../NERVA_Math/research/investigations/BindingReader.md)

## Lokal ausprobieren

Im gemeinsamen Projektordner enthält `Messungen/Lernspeicher` einen
vorbereiteten CPU-Aufruf. Der erste Befehl erzeugt drei fiktive
Bildseiten im Arbeitsspeicher und einem temporären Verzeichnis.
Er findet **Amira Falk** auf der zweiten Seite. Die Datei für den Beleg
darf noch nicht existieren.

```bash
./Messungen/Lernspeicher/antworten.sh --beleg beispiel.html

./Messungen/Lernspeicher/antworten.sh \
  --text 'Der Lesesaal wurde 1977 von Silja Fehr eröffnet.' \
  --text 'Die Zeichnerin Lenja Wulf entwarf 2012 den Brunnen am Markt.' \
  --frage 'Wer entwarf den Brunnen am Markt?' \
  --frage 'Wann wurde der Lesesaal eröffnet?' --details

./Messungen/Lernspeicher/antworten.sh mein-dokument.pdf \
  --frage 'Wann wurde der Lesesaal eröffnet?' --beleg fundstelle.html
```

* Die Eingabe akzeptiert mehrere UTF-8-Dateien (`.txt`, `.md`),
  Bilder, PDFs und direkte Texte. `--seite 2` beschränkt ein PDF auf
  die zweite Seite. PDF-Dateien werden mit `pdftoppm` gerastert.
  Die Bilderkennung ist für saubere einspaltige Seiten gedacht.
* Das Programm vergleicht **alle übergebenen lesbaren Quellen**.
  Die Messung zur Suche unter 474 Seiten verwendet dagegen die
  Suchentscheidung des vorherigen Seitenversuchs.
* `--json` schreibt eine Zeile je Frage. Zeichenpositionen beginnen
  bei null, die Endposition ist ausgeschlossen. Bei Bildern beziehen
  sie sich auf die erkannte Abschrift. Der HTML-Beleg enthält die
  gesamte betroffene Seite oder Textquelle und sollte bei vertraulichen
  Quellen entsprechend behandelt werden.
* `--details` zeigt auch zwei direkte Eingriffe in die Auswahl auf der
  gewählten Quelle. Beide benutzen dieselben trainierten Gewichte.
  Die getrennten Trainings sind eigene Messbedingungen.
* Ohne `--vorsichtig` wählt das Programm auch bei einer unbeantwortbaren
  Frage ein Zitat. Mit `--vorsichtig` bleibt die Antwort unter einer
  festen [empirischen Schwelle](SELECTIVE.md) oder auf ihr leer. Die
  Schwelle ist streng und für die hier gezeigten Bildbeispiele zu hoch.
  Sie hält auch die richtige Antwort „Amira Falk“ zurück.
* Der Aufruf lernt nichts über den Benutzer. Die Gewichte bleiben fest.
  Die Versuche mit kurzfristiger Hemmung laufen separat.

## Was leistet das Neuron?

Die Frage und der gelesene Text werden gemeinsam verarbeitet. Der
[Encoder](network.py) liefert pro Unterwort zwei Grundwerte a und b
sowie je 16 begrenzte Anfangsströme u und Endgewichte v. Für einen
möglichen Anfang i halten 16 [NERVA-Zellen](../examples/binding_read.rs)
den Eingang als vorzeichenbehaftetes Membranpotenzial unterhalb der
Impulsschwelle. Das Ende j liest die verbliebenen Potenziale aus.
Der Abstand zählt Unterwörter, ein Schritt entspricht einer
simulierten Millisekunde. Je vier Zellen verwenden 4, 16, 64 oder
256 Schritte als Zeitkonstante. Im kontinuierlichen Rechenmodell gilt

```text
Wert(i,j) = a(i) + b(j) + ∑ₕ uₕ(i) vₕ(j) exp(−(j−i)/τₕ) / 4.
```

Der Zusatzterm kann die Reihenfolge zweier Anfänge umkehren,
wenn sich nur das Ende ändert. Eine reine Summe a(i) + b(j)
kann das bei festen Eingängen und vier zulässigen Paaren nicht.
Auf XQuAD gab es dafür **65 strikte Umkehrungen** mit einem
tatsächlich gewählten Anfang. Sie belegen eine genutzte
Ausdrucksmöglichkeit. Das zweite Ende kann für die Frage ungeeignet
sein. Die Genauigkeit muss getrennt gemessen werden.

Beim Trainieren wird die Gleichung differenzierbar ausgewertet.
Die Auswahl im Versuch läuft im Rust-Prozess mit den tatsächlichen
Zellen und gerundeten Strömen. Der
[Versuch zur Hemmung](../examples/binding_gate.rs) verwendet dagegen
wirkliche Impulse als Freigabesignal. Die Schwellenvergleiche und
das Training des Encoders sind technische Bestandteile des Verfahrens.
Die H-Reihe und die Agenten im Desktop-Gast bleiben unverändert.

## Forschungsbezug

Die gemeinsame Bewertung von Textgrenzen knüpft an frühere
[Modelle zur Auswahl ganzer Textspannen](https://arxiv.org/abs/1611.01436)
an. Die Kombination aus gemeinsamem Lernziel und zwei Randzielen
orientiert sich an [Fajcik, Jon und Smrz](https://aclanthology.org/2021.mrqa-1.2/).
Der Versuch untersucht die zeitliche Form des Zusatzterms und die
Folgen konkurrierender Quellen in NERVA. Der
[GELECTRA-Encoder](https://huggingface.co/deepset/gelectra-base)
bringt umfangreiches Sprachwissen mit. Alle seine Gewichte lernen
unter Aufsicht mit den markierten Antworten aus
[GermanQuAD](https://aclanthology.org/2021.mrqa-1.4/) weiter.
Das ist ein hybrider Leser mit einer eng definierten Ausgabeaufgabe.
Ein Nachweis für selbstständigen Spracherwerb, allgemeine Intelligenz
oder die Leistungsfähigkeit des 100-Millionen-Netzes steht aus.
