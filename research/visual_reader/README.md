# Auf einer Bildseite lesen und antworten

Eine Frage eintippen, in einspaltigen Bildern oder PDF-Seiten
suchen und das gefundene Zitat auf der Originalseite ansehen.
Der Leser arbeitet lokal. Er liest bei PDFs nur die Bildpunkte
der gerasterten Seiten. Die Frage muss als Text vorliegen.

[Ergebnisse und Grenzen](RESULTS.md) · [Aufbau und Wiederholung](REPRODUCE.md)

## Ausprobieren

Nach der [Einrichtung](REPRODUCE.md) in `NERVA_Modell/research` ausführen.

```bash
visual_reader/demo.sh --beleg beispiel.html
visual_reader/demo.sh --frage 'Wer entwarf die Wetterstation am Steinweg?' --beleg fundstelle.html station.pdf
visual_reader/demo.sh --seite 2 --nur-text station.pdf
visual_reader/demo.sh --json --frage 'Wann wurde die Station eröffnet?' bild1.png bild2.jpg
```

Der erste Aufruf erzeugt drei erfundene Seiten mit ähnlichen Namen und
stellt eine Beispielfrage. Die Antwort sollte **Amira Falk** lauten.
Die weiteren Aufrufe erwarten eigene Dateien. Mehrere `--frage` lesen
die Seiten nur einmal. Pro Aufruf mit `--beleg` ist eine Frage möglich.
Der Dateiname muss neu sein. Die HTML-Datei enthält das vollständige
Seitenbild und die Abschrift. Bei vertraulichen Dokumenten entsprechend
vertraulich behandeln.

`--json` schreibt einen Datensatz pro Frage. `seite` beginnt mit eins.
`zeilen` enthält Rechtecke in Bildpunkten von links oben, jeweils
links, oben, rechts und unten, die letzten beiden Grenzen exklusiv.
Bei PDF gelten die Maße für das Seitenraster bei 170 dpi. `zeichen`
bezieht sich auf die erkannte Abschrift. Die Markierung zeigt ganze
Zeilen. `gelesen` zählt die in der Fragerunde genauer geprüften
Kandidaten. Die Abschrift und der Suchindex entstehen zuvor für
alle Seiten. `--nur-text --json` zeigt auch die Zeilenpositionen.
`--kontrast` wählt versuchsweise die Potenz 1,25.

## Wo welcher Teil arbeitet

1. [scan.py](scan.py) normalisiert den Kontrast, trennt horizontale
   Zeilen durch Zwischenräume und bringt ihre Höhe auf 24 Bildpunkte.
   [visual_read.rs](../examples/visual_read.rs) führt jede Spalte
   über 384 NERVA-Rezeptoren. Je Zeilenposition werden je acht
   steigende und fallende Schwellenübergänge getrennt gezählt.
2. [temporal.py](temporal.py) verarbeitet den integrierten Stand und
   seine Änderung mit kurzen zeitlichen Faltungen. Die erste Faltung
   gibt einen Takt je drei Spalten aus. Trainiert wird mit ganzen
   Zeilen und ihrer Sollabschrift. Es gibt keine markierten
   Buchstabenpositionen. Die Methode knüpft an
   [CTC von Graves et al.](https://www.cs.utoronto.ca/~graves/icml_2006.pdf)
   und die [Erkennung ganzer Schriftfolgen bei Shi et al.](https://arxiv.org/abs/1507.05717)
   an. Hier wird ein Bild nacheinander abgetastet. Das unterscheidet
   sich von einer [Ereigniskamera](https://arxiv.org/abs/1904.08405),
   die Änderungen in der Szene über die reale Zeit erfasst.
3. [native.py](native.py) skaliert 96 Merkmale und die gelernten
   Gewichte zur Ganzzahlrechnung. Rust bestimmt den höchsten Wert,
   dessen Abstand zum Verfolger eine von 137 Zellen aktiviert.
   Bei Gleichstand ist die Auswahl leer. Eine zweite Gruppe von
   137 Zellen setzt Klassenwechsel in Zeichenimpulse um. Ein
   Leertakt trennt gleiche Zeichen. Es folgen weder Wörterbuch
   noch Rechtschreibkorrektur.
4. [locate.py](locate.py) sucht mit dem bestehenden
   [Quellenleser](../document_memory/README.md) nach der passenden Seite.
   [answer.py](answer.py) übernimmt die feste Entscheidung des
   [gemeinsamen Fragenlesers](../context_memory/README.md).
   [ask.py](ask.py) benutzt die Position des gewählten Zitats, um
   die zugehörigen Bildzeilen zu markieren.

Der Zeichenerkenner wurde von Grund auf mit überwachtem Lernen
und Gradientenabstieg trainiert. Für die Textfragen kommen ein
vortrainierter mehrsprachiger MiniLM-Encoder und zwei trainierte
Leser hinzu. Das ist ein eigener hybrider Forschungsaufbau mit
NERVA-Zellen, getrennt vom 100-Millionen-Ring und von den
autonomen Desktopversuchen. Das Auslesen der Zeichen ist im
Messbetrieb mit direkter Arithmetik gegengeprüft. Eine höhere
Leistung durch den Einsatz von Impulszellen allein ist damit
nicht erwiesen.

## Grenzen im Einsatz

Für waagerechten, gut kontrastierten Drucktext in einer Spalte.
Bei Fotos, Tabellen, mehreren Spalten, Seiten mit Illustrationen,
Handschrift oder unbekannten Zeichen können sowohl die Abschrift
als auch ihre Reihenfolge falsch sein. Die Suche setzt eine
beantwortbare Frage voraus und kann bei fehlender Information
trotzdem ein Zitat liefern. Für größere PDFs bietet sich eine
gezielte Seite an. Ohne Einschränkung rastert das Programm alle
Seiten lokal in einem temporären Verzeichnis.
