# Vom Seitenbild zur deutschen Antwort

Festlegung am 12. Dezember 2026 vor dem ersten visuellen
Training. Der bisherige Leser verarbeitet isolierte Zeichen,
der [Fragenleser](../context_memory/README.md) erwartet Text.
Hier soll eine einzelne Seite aus Bildpunkten als Quelle
genügen. Die Frage bleibt in diesem Versuch getippt. Der Text
der Seite, die Anzahl ihrer Buchstaben und die Position der
Antwort sind für die Bilderkennung gesperrt.

## Hypothesen

Kann eine Folge lokaler Helligkeitsänderungen genügend Information
für die Wiedergewinnung proportional gesetzter deutscher Zeilen
tragen? Wie empfindlich ist die Antwort auf Lesefehler? Die
[ereignisbasierte Wahrnehmung](https://arxiv.org/abs/1904.08405),
[Zeichenerkennung ohne manuelle Einzelgrenzen](https://arxiv.org/abs/1507.05717)
und [CTC](https://www.cs.utoronto.ca/~graves/icml_2006.pdf) motivieren
den Versuch. Das einspaltige Lesen mit getippter Frage ist eine
Teilleistung der [visuellen Fragebeantwortung über Dokumente](https://arxiv.org/abs/2007.00398).
Verwendet werden selbst gesetzte Seiten aus
[GermanQuAD](https://aclanthology.org/2021.mrqa-1.4/).
Das ist keine offizielle Auswertung von DocVQA.

## Trennung

Der bestehende Fragenleser wurde schon an GermanQuAD unterrichtet
und ausgewertet. Für die neue visuelle Projektion werden zuerst
alle Titel der Testartikel ausgeschlossen. Das ist nötig, da
223 von 233 normalisierten Testtiteln im Trainingsbestand der
Sammlung wiederkehren. Die Ausschlussliste beruht ausschließlich
auf Titeln. Aus den zulässigen Trainingstexten stammen Wortstücke
neben künstlichen Zeichenfolgen. Die Entwicklung verwendet den
vorhandenen Artikelsplit mit demselben Ausschluss und einen
eigenen Zufallsstart. Der visuelle Leser erhält ganze Zeilen
und ihre Transkription, keine Buchstabenpositionen. Keine
Antwortetiketten im visuellen Training.

* Für die erste Auswertung werden alle 474 unterschiedlichen
  Absätze zu 2 204 Fragen des Tests als Seiten gesetzt. Die
  erste Schrift DejaVu Sans ist aus fremden Texten bekannt,
  die zweite Schrift Open Sans wird im Unterricht ausgelassen.
  Eine Seite hat nur eine Spalte mit waagerechten Zeilen.
  Mehrfache Leerzeichen und Zeilenumbrüche werden für die
  Darstellung und Textkontrolle zu einem Leerzeichen vereinheitlicht.
* Der Fragenleser erhält einmal den ursprünglichen Absatz in
  dieser Normalform, einmal die visuelle Abschrift pro Schrift und
  einmal eine deutsche Tesseract-Abschrift derselben Rasterbilder.
  Der richtige Absatz ist vorgegeben. Die Wahl der ursprünglichen
  Textleser, deren Gewichte und ihre gemeinsame Standardregel
  bleiben unverändert. Die Texteingabe ist eine Vergleichsbedingung
  und keine zwingende Obergrenze auf jeder Frage.
* Hauptmaß ist der mittlere Wort-F1 des Projekts auf allen Fragen.
  Weitere Maße sind exakte Übereinstimmung, Zeichenfehler mittels
  Editierabstand einschließlich Leerzeichen, Ausfälle, Übereinstimmung
  mit der Antwort aus sauberem Text und Zahl der tatsächlich gelesenen
  Zeichen. Eine leere Antwort zählt als falsch. Für Differenzen der
  Fragewerte werden alle Fragen eines Artikels gemeinsam gezogen,
  2 000 Wiederholungen mit Startwert 10141. Auswahl und Korrekturen
  am Leser erfolgen vor Testzugriff anhand von Entwicklungsbildern.
* Das Ziel ist eine aus dem Eingabebild abgeleitete Antwort mit
  wiederauffindbarer Bildstelle. Die direkte Zeichenfolge einer
  Webseite, PDF-Textschichten und externe OCR-Dienste sind keine
  Eingänge zum neuen Pfad. Tesseract ist eine separate Kontrolle.
  Die synthetische Darstellung erlaubt keine unmittelbaren
  Rückschlüsse auf Fotos, Handschrift oder allgemeine Intelligenz.
