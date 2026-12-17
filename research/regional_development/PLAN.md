# LR-0090-G · Pilot für lokale Umbelegung zwischen Cortex und Relais

Der [G-Kontextversuch](../timed_conjunction/README.md)
verwendet feste zufällige Relaiskontakte. Der Pilot
prüft separat, ob sich Kontakte aufgrund gemeinsam
aktiver Quellen und Ziele lokal umbelegen lassen
und sich auf neue visuelle Darstellungen übertragen.

96 Cortexports und 120 Relaiszellen haben dauerhafte
3D-Positionen in einem kleinen Volumen. Je zwei
räumlich benachbarte Relais bilden ein festes
Nachbarpaar. Jede Relaiszelle besitzt 16 räumlich
zulässige, vor der Exposition zufällig gewählte
Kontakte. Alle Kontakte haben 0,60 Anfangsstärke
und 900 µs Laufzeit. Relais-Zeitkonstante ist 120 µs,
Schwelle 1,0 und Refraktärzeit 6 ms. Gewichte,
Tauschtakt, Positionen und Ressourcen bleiben
in allen Varianten gleich.

Nach jeweils 16 regulären visuellen Episoden prüft
jedes Nachbarpaar mögliche reziproke Tausche.
Ein Kontakt zählt Evidenz, wenn ein tatsächlich
gemessener Quellspike zu einer tatsächlichen
Entladung des betreffenden Relais passen würde.
Die mit 900 µs verzögerte Quellzeit darf bis
300 µs vor der Entladung liegen. Pro Episode
zählt je Quelle und Ziel höchstens eine Beobachtung.
Die gleichen Bedingungen gelten für bereits vorhandene
Kontakte. Beide Relais müssen jeweils mindestens
drei Beobachtungen für die neue Quelle und mindestens
einen zusätzlichen Treffer gegenüber ihrem aktuellen
Kandidaten haben. Jede neue Verbindung bleibt innerhalb
der räumlichen Grenze. Das Nachbarpaar wählt das beste
gemeinsame Evidenzplus und höchstens einen Tausch.
Der native Runtime-Graph übernimmt beide Verbindungen
nach dem Abschluss des Episodenblocks. Jeder einzelne
Eingangsgrad, jeder einzelne Ausgangsgrad, alle
Kontaktstärken und alle Leitungszeiten bleiben exakt
erhalten. Phasenlabels, Bildidentitäten und Ausgabewerte
werden der Umbelegung nie übergeben.

Verglichen werden der adaptive, der dauerhaft feste
und ein zufällig umbelegter Graph. Der Zufallsarm
vollzieht dieselbe Zahl von Tauschen in denselben
Blöcken und zwischen denselben räumlichen Zielpaaren.
Er wählt unter seinen räumlich zulässigen Tauschpaaren
gleichverteilt und ignoriert die Evidenzwerte.
Alle drei Arme beginnen mit derselben Konnektivität.
Unabhängige Probe-Forks verändern ihre Verdrahtung
und Gewichte während der Messung nicht.

Verwendet werden die beiden ersten Cortexnetzstarts
90331–90332 und alle vier Belegungen 90341–90344.
Als Quelle dienen initiale Cortexgewichte und
physische Subortlaufzeiten aus
[LR-0090-F](../cortex_timing/results/confirm/observations.json.gz).
Alle vier Zustände erscheinen je 24-mal in gemischter
Reihenfolge. Die ersten 4 ms ihrer Referenzspuren
treiben die Exposition. Getrennt erzeugte Bildvarianten
testen die Übertragung.

Anatomische Umbelegung, lokale Evidenz, Aktivität,
stille Proben und erreichbare Antwort-Codes werden
getrennt berichtet. Für den visuellen Transfer zählt
eine eindeutige externe Zuordnung zur Referenz nach
Jaccard-Ähnlichkeit in 250-µs-Zeitbins. Zusätzlich wird
die bloße Trägermenge ausgewertet. Fehlende Referenzen
und Stille zählen als Misserfolg. Als mechanistischen
Hinweis werten wir mindestens zehn Prozentpunkte
Vorsprung gegenüber beiden Kontrollen bei positiver
unterer gepaarter 95-%-Intervallgrenze.
Eine schädliche Wirkung auf zuvor korrekt zugeordnete
Proben wird separat erfasst. Der kleine Pilot misst
begrenzte Selbstorganisation erlaubter interregionaler
Kanten und beobachteten einseitigen Transfer.
Die Entstehung der groben Regionen, native
Kontextwahl und Debian-Motorik sind separate Prüfungen.
