# LR-0090-H · Vorabplan zur Wirkungserwartung in wegwerfbaren Baby-1-Kopien

Die primäre Debian-Kampagne koppelt tatsächlich gesendete
Aktuatoren über Quittungen an native Aktionskopien. Die
folgende rein lesende Zusatzprüfung untersucht deren
Nutzung durch Effektzellen. Sie verändert weder VM noch
laufenden Modellzustand und wird auf der vollständigen
Aufzeichnung nach dem Versuch ausgeführt.

## Auswahl vor der neuronalen Messung

Je Sitzung wählen wir für jede tatsächlich ausgeführte,
quittierte Aktion das früheste bildwirksame Vorkommen bis
einschließlich zum Modellneustart und das letzte
bildwirksame Vorkommen danach, jeweils vor dem letzten
Schritt. Bildwirksamkeit bedeutet getrennte tatsächliche
RGB-Prüfsummen direkt vor und nach derselben Aktion.
Fehlt eine der beiden Phasen, bildet die Aktion kein
Paar. Für die strengere Identitätsprüfung werden die
beiden in der Umgebung quittierten Tasten `a` und `b`
benötigt. Verschiedene Klickorte und Cursorlagen
bilden keine automatisch eindeutigen Effekte. Sind
beide Tasten auswertbar, werden genau diese zwei und
deren zuvor festgelegte Schritte geprüft. Fehlt
mindestens eine Taste, betrachten wir das erste
verfügbare Aktuatorpaar in fester Reihenfolge als
diagnostische Aktivitätsprobe. Dies kann keinen
Nachweis der Effektselektivität liefern.

Die Reihenfolge lautet links, rechts, hoch, herunter,
Klick, a, b. Die Wahl verwendet keine neuronalen
Ausgaben des Probe-Forks. Bedingung für einen
bestätigenden Vergleich sind mindestens vier gepaarte
Netz- und Umgebungsstarts mit beiden Tasten in beiden
Phasen im Immediate-, Delayed- und Frozen-Arm.

## Vier unabhängige Probeantworten

Der unveränderte native Baby-1-Host wird exakt mit
aufgezeichneten RGB-Frames, tatsächlich ausgegebenen
Kommandos und bestätigten Quittungen wiederholt.
Unmittelbar nach Ausgabe des gewählten Kommandos und
vor der zugehörigen Quittung wird der Zustand gesichert.
Vier unabhängige Fortsetzungen desselben Zustands
erhalten je ein Eingangsfenster.

1. Tatsächlich gesendetes Kommando quittieren,
   schwarzes, überall gleiches RGB8-Feld vorlegen.
2. Quittung zurückhalten, dasselbe schwarze Feld vorlegen.
3. Quittung zurückhalten, Folgebild der echten Handlung vorlegen.
4. Quittung zurückhalten, unverändertes Ausgangsbild wiederholen.

Das einfarbige Feld muss null Rezeptorimpulse auslösen.
Es trägt keine Aktion, Klasse oder künstliche
Umweltantwort. Eine Quittung ist ausschließlich für das
originale tatsächlich realisierte Kommando zulässig.
Es gibt keine Intervention in den laufenden Gästen.

## Auslese und Grenzen

Ein separater Nur-Lese-Inspektor entnimmt dem Checkpoint
native Spikezähler und letzte Spikezeiten der Effektzellen.
Prüfungen mit ausstehenden, explizit auf Sensorik, Kopie
oder Effektzellen bezogenen Ereignissen im
Pre-Ack-Zustand werden als nicht zeitlich isoliert
markiert. Bei mehr als einem neuen Spike pro Effektzelle
wird die Zelle von der Frühprüfung ausgeschlossen,
weil die letzte Zeit allein die erste Ankunft offenlässt.
Bereits bestehende Zustände bleiben in allen Forks gleich.

Primär zählt die Menge zusätzlicher Effektzell-IDs
durch Ack gegenüber dem Blank-Fork ohne Ack. Ein Kandidat
muss vor dem frühesten möglichen Beitrag frischen RGBs
feuern. Die Summe aus 250 µs Eingangsminimum, 630 µs
Sensor-Relay-Laufzeit, 790 µs Relay-Empfänger-Laufzeit
und 550 µs Empfänger-Effekt-Laufzeit ergibt 2.220 µs.
Der Inspektor prüft die passenden afferenten
Wege am tatsächlich gespeicherten Graphen. Ein zusätzlicher
diagnostischer Vergleich verwendet für unmittelbare
und verspätete Kopie das gleiche relative Zeitfenster
von 600 bis unter 2.000 µs nach dem jeweiligen
Kopie-Spike. Diese Auslese trennt ein grundsätzlich
mögliches Abrufsignal von der absoluten Frühzeitigkeit.

Die Zielmenge enthält Effektzell-IDs mit neuen Spikes
beim tatsächlichen Folgebild, die bei unverändertem
Ausgangsbild fehlen. Die Rivalenmenge stammt aus
derselben Sitzungs- und Lernphase von der jeweils
anderen ausgewählten Taste, eigenständig gegen ihren
unveränderten Frame abgeglichen. Der strenge Treffer
verlangt unterschiedliche nichtleere Zielmengen,
mindestens zwei früh zusätzlich durch Ack aktivierte
Zellen in der Zielmenge und größere Jaccard-Ähnlichkeit
zum echten Effekt als zum Rivalen. Beide Tasten
müssen pro Phase bestehen. Die Zusatzprüfung sucht
eine höhere späte Quote im lernenden Immediate-Arm
als im eigenen frühen Abschnitt und als in Frozen
und Delayed. Übereinstimmung der Spikemenge
und erhöhte Aktivität allein bleiben deskriptiv.

Unzureichend besetzte Aktionslabels, ausstehende
Signalpfade und fehlende Zielunterscheidbarkeit
werden separat gezählt. Der Bericht hält in diesen
Fällen die Interpretation der Effektidentität offen.
Er exportiert nur abgeleitete Zell-IDs und
Prüfsummen. Echte Bildschirmdateien, vollständige
Modell-Checkpoints und private Pfade bleiben lokal.
