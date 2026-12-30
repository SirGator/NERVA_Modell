# Vorabfestlegung · Gewebe, Bildinhalt und Erhalt

In der [Vorserie](local_development.md) verbinden sich ähnlich
schnelle Zellen häufiger miteinander. Auch wenn die Antworten auf
verschiedene Übungsbilder gegeneinander verschoben werden, tritt
dieses Muster auf. Die bloße Aufteilung in schnelle und langsame
Zellen reicht deshalb als Hinweis auf gelernte Inhalte nicht aus.

Der folgende [Versuch](growth_confirmation.py) wird vor dem ersten
Durchlauf der Starts 29600 bis 29631 festgelegt. Zwei Hemisphären
und zwei Zusatzregionen verwenden die gemischten Laufzeiten sowie die
umgekehrte Belegung. Die [Schaltung][source] und alle Einstellungen
entsprechen der Vorserie. Die lokale Auswahl kann nur die inneren
Spikes der letzten 18 Unterrichtsbilder verwenden.

## Vergleich

Pro Zeitpunkt und Zusatzregion tauschen 20 Vierergruppen ihre
Quellen. Verglichen werden die Wahl nach ähnlichen Zeiten,
die zyklisch verschobene Gegenprobe und der Zufallstausch.
Jede Variante endet entweder nach den ersten 36 Übungen oder
tauscht auch nach 54 und 72 Übungen weitere Quellen aus. Die
Gewichte aller anderen Kontakte lernen in beiden Fällen nach
denselben Regeln. Eine zusätzliche Referenz behält ihre ursprüngliche
Verdrahtung. Die letzte Messung folgt nach 72 Übungen.

Die beiden Hauptvergleiche betreffen die **fortgesetzte** Auswahl
nach ähnlichen Zeiten gegenüber der **fortgesetzten** Auswahl mit
verschobenen Antworten.

1. Bevorzugen die neuen Verbindungen Zellen mit ähnlicher Antwort
   auf dasselbe Zeichen über verschiedene Darstellungen hinweg?
2. Bleiben dadurch mehr der ursprünglich richtigen Wechsel auch
   nach der zweiten Aufgabe erhalten?

## Bildspezifische Verbindungen

Die [neue Messung](specificity.py) benutzt die zwölf neuen Bilder
aus drei Darstellungen und vier Zeichen. Für jedes Netz werden die
aufgezeichneten Impulse **vor der ersten Übung** festgehalten. Für
jede dabei aktive Zielzelle in einer Zusatzregion und ihre sechs
lokalen Kontakte prüfen wir die Quellzelle auf Bildern der beiden
**anderen** Darstellungen. Aktivität gilt innerhalb eines Abstands
von 200 µs als zeitlich passend.

- Zuerst wird je Kontakt und anderer Darstellung die Antwort der
  Quelle auf dasselbe Zeichen ermittelt.
- Davon wird der Mittelwert für die drei anderen Zeichen derselben
  anderen Darstellung abgezogen.
- Der Mittelwert über alle Kontakte aktiver Ziele und beide anderen
  Darstellungen liefert den Wert des Graphen.

Dasselbe Verfahren wird mit exakt denselben Spikezeiten auf die
ursprüngliche und die umgebaute Verdrahtung angewendet. Die Differenz
ist das Maß für die Strukturänderung. Eine generelle Vorliebe für
schnelle oder häufig aktive Quellen reicht bei identischer Antwort
auf alle Zeichen nicht aus. Die Zeichennamen gelangen nur in die
nachträgliche Auswertung. Schon vor der Bestätigung wurde die
Messung an der Vorserie entwickelt. Dort lagen die Änderungen bei
+0,21 Punkten mit ähnlichen Zeiten und +0,06 Punkten nach Verschiebung.

## Verhalten und Unsicherheit

Der Erhalt zählt die nach der ersten und nach beiden Übungen
richtigen Wechsel des ersten Paares geteilt durch alle Fälle dieses
Paares auf neuen Darstellungen. Wir mitteln die beiden Zeitlagen,
die beiden Lernreihenfolgen sowie vier Zuordnungen je Start.

Für beide Hauptvergleiche gelten zweiseitige 97,5-%-Perzentilintervalle
aus 99.999 Ziehungen ganzer Starts mit Zurücklegen, in aufsteigender
Reihenfolge mit NumPy `default_rng(20261230)`. Eine Untergrenze
über null stützt die gerichtete Hypothese zur Struktur. Für einen
praktischen Zugewinn beim Erhalt wird eine Untergrenze über fünf
Prozentpunkten verlangt, bei beschreibenden 95-%-Untergrenzen über
−5 Punkten für Erwerb und Neulernen. Ein Intervall innerhalb ±5
Punkten gilt für den Erhalt als kleiner Effekt. Die Strukturmessung
allein erlaubt keine Aussage über einen Vorteil beim Handeln.

Weitere Vergleiche betreffen Pausen, Zufall, die ursprüngliche
Verdrahtung und gestaffelte Bildimpulse. Sie erhalten beschreibende
95-%-Intervalle. Die tatsächlich ausgewählten Kontaktplätze,
alle wählbaren Paarungen und die bisherige Aktivität bis zur
ersten abweichenden Entscheidung werden geprüft. Keine Starts
werden ersetzt oder ergänzt. 32 Starts, zwei Zeitbelegungen,
sieben Varianten, beide Reihenfolgen und vier Zuordnungen ergeben
3.584 Simulationen. Je acht Starts werden in einem Teilarchiv
gesichert. Ein Index verzeichnet ihre Prüfsummen.

~~~sh
export OPENBLAS_NUM_THREADS=1
python3 -B -m sensory_organization.growth_confirmation /tmp/growth-confirm.json.gz \
  --binary target/release/examples/sensory_organization \
  --folder /tmp/nerva-growth --jobs 5 --estimates /tmp/growth-confirm-estimates.json.gz
~~~

[source]: https://github.com/SirGator/NERVA_Modell/tree/e7f60667f3febd5a761ce8165e3047fe90247063/research/examples/sensory_organization
