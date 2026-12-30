# Vorabfestlegung · Schutz kürzlich abgeschwächter Verbindungen

Wird die frühere Aufgabe A erneut geübt, geht der größte Teil der
zuletzt erworbenen [Aufgabe B](interference.md) verloren.
Die [Vorserie](guards.py) legt nahe, dass gerade die **während B
abgeschwächten** motorischen Kontakte beim erneuten Üben von A
wichtig sind. Wir prüfen, wie sich das Festhalten dieser Gewichte
auf beide Aufgaben und auf das Lernen einer weiteren Aufgabe auswirkt.

## Lernfolge und Eingriff

A und B werden je 36-mal geübt. An jedem der 1.920 motorischen
Kontakte wird das Gewicht nach Übung 36 mit dem Gewicht nach
Übung 72 verglichen. Ist der Wert gesunken, hält die [native Regel][native]
ihn während des nächsten Blocks fest. Alle Kontakte übertragen
weiterhin Impulse. Der Zeitpunkt der Erhebung ist experimentell
vorgegeben. Die Regel erhält weder Bilder noch Zieladressen.

Drei Varianten haben dieselbe Vorgeschichte. Die erste schützt die
ermittelten Gewichte. Die zweite zieht pro Zielzelle und
Quellvorzeichen dieselbe Anzahl von Kontakten ohne Zurücklegen.
Die dritte erlaubt alle bisherigen motorischen Gewichtsänderungen.
Wir führen jede Variante mit zusätzlich lernfähigem innerem Netz
und mit festem innerem Netz ab Schritt 72 aus.

Im Hauptvergleich folgen 36 weitere A-Übungen. Auf neuen Ansichten
messen wir die mittlere Quote richtiger Wechsel bei A und B nach
Schritt 108. Ein Wechsel verlangt die jeweils richtige Handlung für
dasselbe Bild unter zwei gegensätzlichen Belegungen. Je Start und
Aufgabe zählen 24 Fälle über beide Aufgabenreihenfolgen.

## Zwei Hauptfragen

* Wie groß ist der Vorteil des Schutzes gegenüber der gleich
  großen Zufallsauswahl bei festem innerem Netz?
* Wie groß ist dieser Vorteil bei weiterlernendem innerem Netz?

Wir ziehen 99.999-mal vollständige Starts mit Zurücklegen in
aufsteigender Startreihenfolge mit NumPy `default_rng(20261230)`.
Je Frage gilt ein zweiseitiges 97,5-%-Perzentilintervall. Eine
Untergrenze über null stützt einen Vorteil. Eine Untergrenze über
drei Prozentpunkten gilt als praktisch bedeutsam. Veränderungen der
einzelnen Teile und der Vergleich zur uneingeschränkten Motorik
erhalten beschreibende 95-%-Intervalle.

## Was kostet der Schutz beim Lernen neuer Inhalte?

Ein separater Zweig übt im letzten Block ein neues Zeichenpaar D an
denselben motorischen Ausgängen wie A. Die frühere Belegung von A
bleibt für beide neuen D-Belegungen gleich. Dadurch kann D vor dem
letzten Block keinen Wechsel erreichen. Die D-Quote beschreibt
Neuerwerb, die B-Quote die Wirkung auf das zuvor Geübte.
Ein Gewinn bei der gemeinsamen Quote kann einen Nachteil für D
verdecken. Beide Werte werden getrennt berichtet.

[32 neue Starts](guard_confirmation.py) 30120 bis 30151 × 2
Aufgabenreihenfolgen × 2 Lernbedingungen × 3 Schutzvarianten ×
2 letzte Aufgaben × 4 Belegungen ergeben 3.072 Simulationen.
Beginn nach Veröffentlichung, keine Nachziehung.

~~~sh
export OPENBLAS_NUM_THREADS=1
python3 -B -m sensory_organization.guard_confirmation /tmp/guards.json.gz \
  --binary target/release/examples/sensory_organization --folder /tmp/nerva-guards \
  --jobs 6 --estimates /tmp/guards-estimates.json.gz
~~~

[native]: https://github.com/SirGator/NERVA_Modell/blob/5bb4bfb9c1d3d2ae7c7edec2f8f6c9b8b21cbaea/research/examples/sensory_organization/partition/guard.rs
