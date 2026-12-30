# Welche Lampe folgt der eigenen Bewegung?

**In der Vorserie kann NERVA eine selbst ausgelöste Handlung mit
einer späteren sensorischen Folge verbinden.** Ein Test verlangt
die korrekte Bewegung und eine rechtzeitige Vorhersage bei zwei
entgegengesetzten Wirkungen derselben Bewegung. In der
Grundbedingung gelingt das auf 31 von 72 neuen Bildkombinationen.
In drei Kontrollen ohne Lernen, ohne sichtbaren Zustand bei der
Übung oder bei verspäteter Bewegungskopie sind es jeweils null.

[Schaltung][engine] · [Aufgabe](forecast.py) · [Vorserie](forecast_search.py) ·
[Rohdaten](results/forecast.json.gz) · [Messwerte](results/forecast-estimates.json.gz) ·
[Unabhängige Kontrolle](audit_forecast.py) · [Plan für weitere Starts](FORECAST_PLAN.md)

## Vom Bild zur Handlung

Das [frühere Lampenexperiment](../action_effect/README.md) erzeugte
die motorischen Impulse durch äußere Stimulation. Hier lernt das
bisherige 640-Zellen-Netz zunächst, auf die Aufnahmen von `i` und
`m` mit verschiedenen motorischen Gruppen zu reagieren. Nach den
36 Übungen übernehmen wir alle 11.520 Gewichte in einen größeren
Graphen. Die elektrischen Zustände starten neu. Während der
folgenden Aufgabe bleiben die bisherigen Gewichte fest.

| Weitere Zellen | Funktion im Versuch |
|---:|---|
| 4 | Je ein Auslöser erhält die Aktivität aller acht Zellen einer Motorgruppe. |
| 128 | Ein zweites visuelles Feld empfängt die Aufnahme von `c` oder `x`. |
| 16 | Je acht Zellen kopieren die Aktivität eines mit der Umgebung verbundenen Auslösers. |
| 128 | Jede Zelle integriert 16 Eingänge vom zweiten Feld und sechs Kopien einer Bewegung. |
| 32 | Zwei Gruppen empfangen die spätere Rückmeldung. Jede Zelle kann schon vorher über 128 lernfähige Eingänge feuern. |

Alle 948 Zellen und 18.480 Kontakte laufen gemeinsam in einer
Ereigniswarteschlange. Die zusätzliche Region erhält keine äußere
Vorgabe der auszuführenden Handlung. Die Verbindung von motorischem
Auslöser zu einer Lampe gehört zur simulierten Umgebung. Bei
mehreren Auslösern, Schweigen oder einer einzelnen unverbundenen
Bewegung bleibt die Rückmeldung aus.

Die Umgebung wählt eine von zwei Lampen. Bei Zustand `c` führt
die erste Handlung zu Lampe 1 und die zweite zu Lampe 2. Bei
`x` ist es umgekehrt. In einer zweiten Welt sind alle Wirkungen
vertauscht. Jede der zwölf Kombinationen aus drei Ansichten,
zwei Handlungsbildern und zwei Zuständen erscheint viermal
in gemischter Reihenfolge. Die Eingangsbilder stimmen über beide
Welten überein.

## Wie früh ist die Antwort?

Im Grundversuch bekommen die 32 Zellen bei der Übung nach 801 µs
denselben Vorimpuls. Ihre Erholungszeit verhindert dann eine frühe
Antwort während des Lernens. Die Bewegung entsteht aus den
motorischen Spikes. Die Umgebung wartet bis nach dem Auslesen der
Ereignisse bei 3.300 µs und liefert bei 3.800 µs den Reiz an die
betroffenen 16 Zellen. Die vorhandene Paarplastizität und das
bestehende Verfahren zur Begrenzung der Summe eingehender Gewichte
verändern die Verbindungen von der Zusatzregion zu den 32 Zellen.

Bei der Prüfung auf Kopien mit ausgeschaltetem Lernen fehlen
Vorimpuls und Rückmeldung. Eine Vorhersage verlangt bis 3.300 µs
mindestens vier aktive Zellen einer Gruppe und einen Vorsprung von
mindestens zwei. Die motorische Entscheidung stammt allein von den
Auslösern. Ein Fall zählt nur dann, wenn die erlernte Bewegung und
beide Vorhersagen für dasselbe Bildpaar stimmen. Eine vollständige
Ansicht verlangt alle vier Kombinationen beider Handlungen und
Zustände. Auch fehlende Bewegungen zählen im Nenner.

## Offene Suche auf sechs Starts

| Bedingung | Handlung auf neuen Bildern | Handlung und beide Folgen auf neuen Bildern | Vollständige neue Ansichten |
|---|---:|---:|---:|
| Zwei Hauptteile, gebündelte Kopien | 52/72 | 31/72 | 3/18 |
| Ein Hauptteil | 42/72 | 26/72 | 2/18 |
| Vier Hauptteile | 52/72 | 31/72 | 2/18 |
| Acht Hauptteile | 54/72 | 30/72 | 2/18 |
| 16 Hauptteile | 52/72 | 31/72 | 2/18 |
| Gewicht zum Auslöser auf 1,1 erhöht | 60/72 | 39/72 | 3/18 |
| Längere Integration der Zusatzregion | 52/72 | 36/72 | 3/18 |
| Zufällig gemischte Bewegungskopien | 52/72 | 0/72 | 0/18 |
| Gemischte Kopien, Eingänge verstärkt | 52/72 | 16/72 | 0/18 |
| Vorimpuls entfällt | 52/72 | 10/72 | 0/18 |
| Hälfte der Folgen vertauscht | 52/72 | 3/72 | 0/18 |
| Lernen der Folgen blockiert | 52/72 | 0/72 | 0/18 |
| Bewegungskopie nur beim Üben verspätet | 52/72 | 0/72 | 0/18 |
| Zustand nur beim Üben ausgeblendet | 52/72 | 0/72 | 0/18 |

Bei der Grundbedingung gelingen auf Übungsansichten 66/72 Fälle.
Bei einer Verzögerung der Kopie von 400 auf 10.400 µs allein
während des Abrufs sinkt die Quote auf null, auch bei den
Übungsansichten. Die motorischen Auslöser bleiben unverändert.

Der Unterschied zwischen gemischten und gebündelten Eingängen kann
bereits durch die gleichzeitig eintreffende Erregung entstehen.
Gemischte Eingänge aktivieren im Mittel nur 4,2 der 128 Zellen
vor der Frist, gebündelte 15,0. Die stärkere gemischte Variante
aktiviert 14,2. Der [Bestätigungsversuch](FORECAST_PLAN.md)
kontrolliert deshalb die Zahl sämtlicher Ein- und Ausgänge und
misst zusätzlich eine teilweise Mischung mit angepasster Stärke.
Die Auswahl aus 22 Einstellungen ist explorativ.

## Prüfung und Grenzen

Eine nachträgliche [Prüfung der Motorwege](audit_projections.py)
berücksichtigt den Abstand jeder Motorzelle zu ihrem Auslöser.
Bei Gewicht 1,1 statt 0,55 verbleiben nach der Abschwächung
0,902 bis 0,993 je Impuls. Ein einzelner Spike kann die Schwelle 1
daher auch bei dieser Einstellung nicht erreichen. Der Versuch
hat von Anfang an die tatsächlichen Auslöserspikes gezählt.
Die frühere Beschreibung der Einstellung als ausreichend für
einen Spike war falsch. Die im Archiv beibehaltene Bezeichnung
`one_spike` bezeichnet das Gewicht 1,1.

Der Prüfer summiert alle gleichzeitig ankommenden Impulse,
berücksichtigt das Abklingen mit 4.000 µs Zeitkonstante sowie die
jeweilige Sperrzeit und vergleicht jeden Ausschlag mit dem Protokoll.
In 5.684 Simulationen der acht unten genannten Archive stimmen
alle 1.080.117 Zeitpunkte und Adressen in 824.492 Durchgängen
einschließlich der stillen Verläufe überein.

~~~sh
p=sensory_organization/results
python3 -B -m sensory_organization.audit_projections "$p/forecast.json.gz" "$p/effects.json.gz" \
  "$p/formation.json.gz" "$p/formed.json.gz" "$p/return.json.gz" "$p/correct.json.gz" \
  "$p/refractory.json.gz" "$p/inhibition.json.gz"
~~~

Die unabhängige Auszählung rekonstruiert 6.336 Wechsel und 5.808
Kennwerte. Auf separaten Testkopien werden beim ersten Bildpaar
zusätzlich eine normale, vertauschte und verspätete Rückmeldung
erzeugt. In 1.584 Vergleichen sind die früheren Spikefolgen der
aufgezeichneten Zellen identisch. Für die 264 Simulationen der
Vorserie wurden 122 s Laufzeit bei fünf Arbeitern und 568
CPU-Sekunden gemessen.

Die Aufgabe erfasst die Vorhersage der Art einer Konsequenz vor
einer Frist. Die Schaltung sagt noch keine genaue Rückmeldezeit
voraus. Der motorische Ausgang empfängt in diesem Versuch keine
Korrektursignale aus der Zusatzregion.

~~~sh
p=sensory_organization/results
python3 -B -m sensory_organization.forecast_search "$p/forecast.json.gz" \
  --estimates "$p/forecast-estimates.json.gz"
python3 -B -m sensory_organization.audit_forecast "$p/forecast.json.gz" \
  "$p/forecast-estimates.json.gz"
~~~

[engine]: https://github.com/SirGator/NERVA_Modell/tree/37273947aa18292c3818a82dbce6837f2b790494/research/examples/sensory_organization
