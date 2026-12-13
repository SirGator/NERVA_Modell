# Nach dem Zeichen folgt die Anweisung

Festlegung vom 12. Dezember 2026 vor der ersten Bildmessung.
Der [H100-Kern](../intrinsic/H100-results.md) verarbeitet alle
Zellen eines Rings mit acht Speicherbereichen. Beim
[verzögerten Schreiben](../intrinsic/H141-results.md) gingen
interne Zuordnungen bis zur freien Ausgabe verloren. Können wir
eine **neue** Arbeitsgedächtnisschaltung mit dem Ring verbinden,
die auf das sichtbare Zeichen erst nach einem späteren Hinweis
reagiert?

Die Untersuchung trennt vier Fragen. Erreicht ein Zeichen lesbar
die Kernimpulse? Bleibt die Reihenfolge bis zum Hinweis erhalten?
Kann die Richtung aus Beispielen gelernt werden? Kann der Leser
bis dahin schweigen und die richtigen Motorimpulse erzeugen?
Die [Hypothese synaptischer Speicherung](https://pubmed.ncbi.nlm.nih.gov/18339943/),
die [Regulation der Aktualisierung](https://pubmed.ncbi.nlm.nih.gov/16378516/),
[serielle Erinnerung](https://pubmed.ncbi.nlm.nih.gov/16637760/) und
der [Abruf in impulsgebenden Netzen](https://papers.neurips.cc/paper/2018/hash/c203d8a151612acf12457e4d67635a95-Abstract.html)
liefern die Motivation. Die implementierte Architektur ist ein
eigener Entwurf.

## Aufgabe und Schnittstelle

Eine Kamera sieht alle 40 ms ein 1 280 × 800 großes Graustufenbild.
Der ursprüngliche H100-Kern verarbeitet vier Takte je Bild.
Die 16 × 16 Rezeptoren, der Poisson-Prozess, die lokalen
Lernregeln, die rekurrenten Verbindungen, die beiden ursprünglichen
Motoren und der Takt bleiben unverändert. Keine Gasttasten, keine
Eingabe über Tastenkopien. Eine zusätzliche Projektion zählt für
jede der 256 visuellen Adressen und jeden Takt alle feuernden
Kernzellen mit diesem primären Anschluss. Diese Projektion sieht
keine Bilddatei, keinen Rezeptorzähler und keine Zielwerte.
Der bisherige Kern bleibt während jeder Messreihe durchgehend
aktiv, auch zwischen Aufgaben.

Die Zusatzschaltung erhält pro Bild nur die vier Impulsfelder
des Kerns. Sie hat acht Plätze für vorübergehende Aktivierungen
sowie 26 zusätzliche Buchstabenausgänge. Weitere leere Eingaben
dienen der Zeitentwicklung. Der Leser erhält weder die Länge
einer Aufgabe noch die Phase, die gerade abläuft. Die Einteilung
in Kamerafenster und die möglichen Operationen sind vorgegeben.
Für die Zeichenklassifikation gibt es beschriftete Bilder. Die
Bedeutung der drei abstrakten Anweisungszeichen wird separat aus
Demonstrationen mit je zwei verschiedenen Buchstaben und
vorgegebener Antwort gelernt. Die Entscheidung über die Richtung
soll allein vom späteren Hinweis stammen. Die räumliche Trennung
von erstem und letztem Platz ist eine Annahme der Architektur.

## Messreihen

* Unterricht mit 100 000 Kernzellen, Kernstart 71. 36 zufällige
  Durchläufe von A bis Z, den drei Hinweisen und je fünf leeren
  Eingaben. DejaVu Sans Mono Bold, leichter Versatz. Zusätzlich
  36 kurze Demonstrationen zum Gebrauch der Hinweise.
* Auswahl auf unabhängig erzeugten Einzelzeichen und kurzen
  Zufallsfolgen. Kandidatenauswahl und Parameter werden vor
  Auswertung der anderen Messreihen eingefroren. Für den
  Sprachumfang gibt es weder Wortliste noch Sprachmodell im Leser.
* Prüfung mit 1 Million Kernzellen an 60 neuen zufälligen Folgen
  der Länge 3 bis 8 mit Wiederholungen, jeweils unter allen drei
  Hinweisen. Zweiter Test mit anderer Schrift bei gleichen
  Zeichen. Eine Folge pro Hinweis, die drei Aufgaben jeweils
  getrennt in fortlaufender Reihenfolge mit eigenem Sensorrauschen.
* Übertragung auf **100 Millionen** Kernzellen mit denselben
  Gewichten. Alle zwölf im Voraus bestimmten kurzen Wörter
  ZUG, ECHO, PFAU, BLITZ, JACKE, WELLE, SCHIFF, QUARZ, MIXER,
  VOGEL, HAND und YOGA unter allen drei Hinweisen. Zufällige
  Reihenfolge mit Startwert 9711, Kernstart 977. Leerzeit
  zwischen dem letzten Buchstaben und dem Hinweis 8, 12 oder
  16 volle Kamerafenster nach Wortindex modulo drei, entsprechend
  320, 480 oder 640 ms. Jeweils zehn leere Ausgabefenster nach
  dem Hinweis. Keine Anpassung an die Großmessung.

## Wertung

Eine vollständig richtige Aufgabe erfordert Stille bis
einschließlich Hinweis und danach genau den geforderten Text
oder durchgängige Stille. Ein zusätzlicher Buchstabe zählt als
Fehler. Hauptwert ist der Anteil vollständig richtiger Aufgaben,
getrennt nach den drei Aufträgen. Hinzu kommen alle drei
Aufträge richtig je Folge, richtige Buchstaben an den vorgesehenen
Ausgabetakten, unerwünschte Ausgaben und die Trefferquote der
unmittelbaren Zeichenerkennung. Es gibt keine nachträgliche
Rechtschreibkorrektur. Die zwölf kurzen Wörter sind eine kleine
Funktionsprüfung.

Kontrollen mit denselben Kameraereignissen. Ein Leser nutzt
direkt die vorhandenen Rezeptorimpulse, ein weiterer verwirft
seine kurzzeitigen Zuordnungen in einem leeren Fenster.
Außerdem werden die gelernten Hinweisverbindungen vertauscht.
Die unveränderte H100-Fassung und die zusätzliche Messstelle
werden bei identischen Bildfolgen auf alle bisherigen Werte
außer Laufzeit und auf bytegleiche Endstände geprüft.
Ein Erfolg der Erweiterung wäre kein Beleg dafür, dass der
ursprüngliche Ring diese Aufgabe schon selbst löst.
