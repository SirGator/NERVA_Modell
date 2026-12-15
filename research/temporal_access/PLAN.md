# LR-0075 · E09b · Auswertungsfestlegung vor der Messung

Die [Vorgaben aus LR-0074](../neural_scaling/prereg/next.md) gelten
unverändert. Da der Plan einige Nenner offen lässt, werden sie hier vor
dem ersten Datenlauf festgeschrieben. Die Versuche arbeiten auf dem
512-Zellen-Graphen von LR-0074 mit identischen Reizen, Paarfolgen und
Lernregeln je Seed. Ein Versuch hat 16 gepaarte 32-ms-Lernfenster
und zwei 32-ms-Ruhefenster dazwischen. Die Variante ohne Kopie erhält
in den Lernfenstern ausschließlich Bilder. Alle Diagnoseproben nutzen
je eine eigene Kopie des vollständigen Zustands ohne plastische Updates.

## Design

Zwei getrennte Kohorten, Netzstarts 701–716 und 801–816, Formenfamilien
81–84 bzw. 91–94, vollständig gekreuzt. Je Kombination alle drei
Vorlaufzeiten und die vier Arme korrekt gekoppelt, innerhalb der beiden
Paare vertauscht, komplett eingefroren und ohne Kopie beim Lernen.
Je Arm Vorlauf 1400, 3400 oder 6400 µs, Motorimpuls bei 1100 µs.
Jede Kopie stimuliert acht der 32 Motorstellen. Bildskalierung p=2 mit
mitwachsenden Blöcken und wiederholten Zweigen. Identische Dosis aus
dem separaten Kalibrierdatensatz von LR-0074. Keine adaptive Anpassung.

## Messung und Gates

* Zugang primär im gekoppelten Arm. Die gerade gezeigten zwei A-Fälle
  nach A und die gerade gezeigten zwei B-Fälle nach B bilden vier
  Kopieproben je Netz und Quelle. Eine Kopie ist aktiv, wenn mindestens
  eine der 64 Eingangsstellen zwischen Kopie einschließlich und Bild
  ausschließlich feuert. Zusätzlich wie bei LR-0074 die ersten 1000 µs
  einschließlich beider Grenzen. Über alle Phasen und vier Fälle werden
  auch späte, vor A vorhandene und noch ungesehene Antworten archiviert.
* Primär 3400 minus 1400 µs, mindestens 15 Prozentpunkte und positive
  untere Grenze des zweiseitigen 95%-Intervalls in beiden Kohorten.
  Absolute Differenz von Bildstille und Sättigung jeweils höchstens
  fünf Punkte. Wie in LR-0074 sind dies die 18 separaten Bildproben nach
  B, drei Prüfvarianten je sechs Formen, Messung an den 256 ungetriebenen
  Zellen während [Bild, Bild+12000 µs). Stille bedeutet null, Sättigung
  mindestens 90 % aktive Zellen. Zusätzlich getrennte gemeinsame
  Kopie-Bild-Proben im gleichen Zustand und Vergleich der Belegung an
  den 64 Eingangsstellen zum Bildzeitpunkt, um Sperrzeiten zu prüfen.
* Zuordnungen wie bei LR-0074 im jeweiligen aktuellen Zustand. Die
  Zellmenge der reinen Kopie im Vorlauf wird gegen die vier getrennten
  Bildantworten im ersten Impulszeitpunkt verglichen. Identitätsprüfung
  durch striktes Kosinusmaximum. Stille und Gleichstände sind falsch.
  Ein zusätzlicher Vergleich benutzt die Schablonen von vor A.
  Neu-A bedeutet falsch vor A und korrekt unmittelbar nach A, Neu-B
  falsch vor B nach der Pause und korrekt nach B. Nenner jeweils zwei
  Fälle je Netz und Quelle. Erhalt ist der Anteil der Neu-A-Identitäten,
  die nach B weiter korrekt sind. Ohne Neu-A bleibt Erhalt undefiniert.
  Die gleichzeitige Erfüllung pro Netz und Quelle wird zusätzlich
  ausgegeben. Kein Fall wird mit einem neuen Netz aufgefüllt.
* Lernkriterium bei 3400 µs in beiden Kohorten. Mindestens 50 % neue
  A- und B-Erfolge, mindestens 75 % Erhalt. Neu-A muss die eingefrorene
  und vertauschte Kontrolle jeweils um mindestens zehn Prozentpunkte
  schlagen, jeweils mit positiver unterer Intervallgrenze. Andere
  Vorläufe dienen zum Vergleich. Ohne Zugang kein positiver Gesamtnachweis.
* Gekreuzter Bootstrap wie bei LR-0074 mit 4000 gemeinsamen Ziehungen
  der Netz- und Quellenachsen (Seed 7406), 2,5- und 97,5-Perzentil.
  Retention als Quotient der Summen je Ziehung. Unbestimmte Quotienten
  ausweisen. Keine Gewichtung einzelner Fenster als unabhängige Stichprobe.

## Eingriffe und Kausalität

Auf Diagnosekopien jeder regulären Kopieprobe werden alle direkten
Kanten der acht stimulierten Stellen zu den 64 Eingängen entfernt.
Eine weitere Intervention entfernt nur die exakt paarbaren direkten
Kanten. Die lokale Kontrolle entfernt die gleich große Menge anderer
Kanten mit gleichem Ziel, Vorzeichen und Laufzeit, dann möglichst
ähnlicher Quellaktivität und Gewichtsmasse. Findet sich zu einer Kante
kein solcher Partner, bleibt sie in beiden paarigen Armen erhalten.
Auch bei unvollständiger Paarung werden die vollständige Unterbrechung
und die verbleibende Abweichung berichtet. Bereits geplante Ankünfte
werden mit unterbrochen. Zusätzlich laufen leere Proben ohne Motor
und Bild. Kein Messergebnis erreicht die neuronalen Lernregeln.
