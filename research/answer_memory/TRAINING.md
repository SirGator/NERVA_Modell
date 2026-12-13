# Parameterfestlegung vor dem ersten Lernlauf

Der Schreiber verwendet die ersten acht Schichten des eingefrorenen
GELECTRA-Basismodells, 128 interne Merkmale je Wortadresse und
eine separate, nur auf der Eingabe arbeitende Aufmerksamkeitsschicht.
Je Auswahl entscheiden Zahlenwerte über die Adresse. Eine
NERVA-Zelle je Adresse erhält bei der Ausführung den auslösenden
Eingang. Ihre Aktivitätsspur behält pro simulierte Millisekunde
ein Viertel des Werts. Die Schwellenerhöhung sinkt mit einer
Zeitkonstante von 16 Millisekunden. Bei der kurzen Kontrollvariante
bleibt der zweite Kanal für alle Entscheidungen null.

Die Satzlehre verwendet 656 vollständig darstellbare der 1 890
natürlichen Aufgaben des Lernteils. 123 Ausgabewörter kommen zum
Zeiger auf die Wörter der Frage und auf ganze Belege hinzu.
Dazu kommen 2 400 konstruierte Einzelfragen und 1 600 Beispiele
mit zwei Belegen. Jede Epoche enthält die natürlichen Aufgaben
dreimal und die konstruierten einmal, gemeinsam gemischt.
Pro Variante 24 Epochen, Stapelgröße 96, AdamW, Lernrate maximal
0,0012 mit einer Epoche Anstieg und Kosinusabfall auf ein Zehntel.
Die Epoche mit dem höchsten mittleren chrF der 165 natürlichen
Entwicklungsfragen gewinnt, bei Gleichstand die früheste.
Die Vorhersage im Training erhält die korrekten früheren Wortaktionen.
Die Entwicklungsausgabe wird von Beginn an frei gewählt und erhält
dieselben Belegsperren wie die Hauptmessung. Nach 48 Entscheidungen
ohne Endsymbol wird die Ausgabe als leer gewertet. Auch die
gesperrten Fehlentscheidungen und Abbrüche werden gezählt.
