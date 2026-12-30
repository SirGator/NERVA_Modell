# Vorabfestlegung · Eine gelernte Frage auf zwei neue Bilder anwenden

Kann NERVA nach Übungen mit nur einem Zeichen ein beliebiges von zwei
Bildern auswählen? Der frühere [Versuch zur visuellen Frage](conditioned.md)
zeigte keine zuverlässige Übertragung auf neue Paare. Wir testen jetzt
eine starke strukturelle Annahme. Zwei Leitungswege stimmen Signale
zeitlich auf die beiden möglichen Bildanfänge ab. Die Projektionen
bewahren die räumliche Zuordnung aller 128 Elektroden. Welche Frage
welchen Weg öffnet und welche Bewegung zum Zeichen gehört, muss
gelernt werden.

## Vorserie und Grenzen des Vergleichs

Die [Vorserie](results/routed-estimates.json.gz) umfasst sechs Starts
30360–30365 und 14 Bedingungen. Bei gleichbleibenden Fragebildern
gelangen mit abgestimmten Wegen 108/108 vollständige Entscheidungen
für Paare in neuen Ansichten. Bei variierenden Fragebildern waren es
0/108 und mit abgesenkter Schwelle 45/108. Diese Starts bleiben
außerhalb der Hauptprüfung. Der neue [Aufbau][engine] hat 640 Zellen
und 15.904 Kontakte. Die alte Schaltung hatte 11.520 Kontakte.
Alle folgenden Vergleiche bleiben innerhalb des neuen Aufbaus.

## Eingänge und Unterricht

Alle Bilder reizen jeweils 24 Stellen desselben Felds. Die sichtbare
Frage ist das Bild eines w oder g. In Welt 0 fordert w das frühere,
g das spätere Bild an, in Welt 1 ist es umgekehrt. Der Eingang ist
in beiden Welten identisch. Nur im Unterricht kommen bei besetztem
gefragtem Platz acht motorische Demonstrationsimpulse hinzu. Die
32 Motorzellen erhalten vor jeder Übung einen gemeinsamen Impuls.
Die Testkopien erhalten ausschließlich die sichtbaren Reize.

Die [Hauptprüfung](temporal_confirmation.py) nutzt 36 neue Starts
30380–30415. Je Start gibt es acht Bedingungen mit zwei entgegengesetzten
Bedeutungen, also insgesamt 576 Simulationen. Je Simulation üben wir
zweimal 48 einzeln präsentierte Zeichen i, m, c und x aus drei Ansichten
mit beiden Fragen an beiden Positionen. Das erste Bild liegt 2.400 µs,
das zweite 3.600 µs nach der Frage. In der Übung ist jeweils nur eine
dieser Stellen besetzt. Die motorische Zuordnung wird je Start permutiert.
In der Prüfung bleiben die Gewichte eingefroren.

* **paired** stimmt beide Wege auf die Bildzeiten ab.
* **mixed** verteilt dieselben Laufzeiten gleichmäßig auf beide
  Zellgruppen des Fragemechanismus. Alle Endpunkte, Kontaktstärken
  und Anzahlen je Laufzeit und Quelle bleiben gleich. Die Änderung
  gilt bereits im Unterricht.
* **no_gate** friert ausschließlich die Eingänge der Frage ein.
* **no_motor** friert ausschließlich die lernenden motorischen Eingänge ein.
* **NS** und **SN** kehren in je einem Übungsblock die Bedeutung der
  Frage um. Bilder, Übungsanzahl und Anzahl der Demonstrationen bleiben
  gleich. Die Auswertung mittelt beide Reihenfolgen innerhalb eines Starts.
* **variable** zeigt das Fragebild in der jeweiligen Ansicht des Zeichens.
  In **variable_low** sinkt dabei die Schwelle der beiden Gruppen von
  1,28 auf 1,09. Beide Bedingungen sind beschreibend.

## Drei Hauptvergleiche

Ein Paar gilt nur als gelöst, wenn beide Reihenfolgen, beide Fragen
und beide Bedeutungen gemeinsam gelingen (8/8). Bei i, m, c und x
muss die richtige von vier Motorgruppen die eindeutig höchste Zahl
aktiver Zellen haben. Gleichstände und Stille zählen als Fehler.
Alle sechs Paare sind vollständig neu. Für den Hauptwert zählen die
drei zurückgehaltenen Ansichten, also 18 Entscheidungen je Start.

Für h, r und y fehlen motorische Demonstrationen vollständig. Hier
prüfen wir, ob im gemeinsamen Feld vor der Motorik **exakt** die
24 Elektroden des angefragten Bildes aktiv sind, ohne Zusatzaktivität.
Wieder müssen alle acht Varianten gelingen, für drei Paare und drei
neue Ansichten, also neun Entscheidungen je Start.

1. Vollständige Bewegungen bei **paired** gegenüber **mixed**.
2. Vollständige Bewegungen bei **paired** gegenüber dem Mittel
   aus **NS** und **SN**.
3. Exakte Weitergabe völlig neuer Zeichen bei **paired** gegenüber
   **no_gate**.

Pro Vergleich zählen wir Starts mit einer Verbesserung um **mehr
als fünf Prozentpunkte**. Unter der Nullhypothese einer Wahrscheinlichkeit
von höchstens 1/2 ergibt sich die einseitige obere Binomialsumme ab
dieser Anzahl bei n = 36 und p = 1/2. Eine Summe unter 0,05/3 stützt
den jeweiligen Vorteil. Gleichstände bleiben im Nenner. Ergänzend
berichten wir die mittlere Differenz und zweiseitige Perzentilintervalle
(1 − 0,05/3) über 99.999 Ziehungen ganzer Starts mit Zurücklegen per
NumPy `default_rng(20261230)`. Bei identischen Differenzen kollabiert
dieses Intervall. Es beschreibt dann nur die beobachtete Streuung.

Einzelbilder, zufällige Elektrodenmuster, die Wirkung der getrennten
Lernsperren und veränderte Fragebilder bleiben beschreibend. Die
Stichprobe betrifft Initialisierungen desselben kleinen Bildbestands.
Sie prüft weder freie Zeitabstände noch Sprachverständnis oder die
selbstständige Entwicklung der beiden Leitungswege.

~~~sh
export OPENBLAS_NUM_THREADS=1
python3 -B -m sensory_organization.temporal_confirmation /tmp/cued.json.gz \
  --binary target/release/examples/sensory_organization --folder /tmp/nerva-cued \
  --jobs 8 --estimates /tmp/cued-estimates.json.gz
~~~

[engine]: https://github.com/SirGator/NERVA_Modell/blob/94a1b087c8c9916e07da63a843562a54ce572731/research/examples/sensory_organization/timed_visual/graph.rs
