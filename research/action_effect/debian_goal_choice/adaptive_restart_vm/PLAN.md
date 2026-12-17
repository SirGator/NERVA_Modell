# Vorabplan · Kaltstart des Lernprozesses im laufenden Debian-Gast

Zwei voneinander unabhängige flüchtige Debian-Gäste verwenden das
veröffentlichte Musterfenster ohne Netzwerk und ohne schreibbare Platte.
Die neuen Netzstarts sind 94511 und 94512. Die Geometrie stammt aus der
vorherigen physischen Versuchsreihe. Pro Gast laufen zwei nativ lernende
Motorprozesse mit derselben Initialisierung, die unabhängig aufgebaut
werden. Ein Prozess bleibt durchgehend aktiv. Der autoritative Prozess
wird nach genau 16 vollständig quittierten Gelegenheiten neu gestartet.
[Physische Referenz](../saturation_live/README.md)

Die 48 Gelegenheiten nutzen jeweils drei Abschnitte mit 16 Gelegenheiten
und den Textkontexten A–B–A beziehungsweise B–A–B. Nur wenn beide nativen
Vorschläge samt Zeitpunkt, Quorum und Spikeverlauf exakt übereinstimmen,
führt die Brücke die gemeinsame Wahl einmal physisch aus. Sie prüft
Tastaturquittung und Wirkung auf dem Originalbild und sendet beiden
Prozessen dieselben sensorischen Impulse. Sichtbare Rückstellungen der
Versuchsumgebung bleiben außerhalb des neuronalen Erwerbs.

Nach Rückstellung des Bildes in Gelegenheit 16 schreibt jeder Prozess
einen Checkpoint am fertigen Rückmelderand. Erwartet werden gleiche Bytes,
eine extern geprüfte Dateilänge und Prüfsumme, gleiche noch offene lokale
Evidenz sowie ausstehende native Ereignisse. Eine Probe auf einer
verworfenen Kopie erfasst dieselbe sichtbare Lage vor der Unterbrechung.
Der autoritative Prozess beendet sich vollständig und wird frisch aus
dem bestätigten Checkpoint geöffnet. Dabei laufen Gast und
Referenzprozess weiter. Unverändertes Gastbild, identische alte
Kontextprobe und bytegleiches direktes erneutes Speichern sind Pflicht.
Erst danach folgt die nächste Kontextumstellung. Ein zweiter Vergleich
der Checkpoints erfolgt nach Gelegenheit 48.

Das Kriterium verlangt in beiden Gästen alle 48 gleichen physischen
und nativen Verläufe, davon 32 je Gast nach dem Neustart, unveränderte
alte Kontextprobe und gleiche gespeicherte Zustände an der Schnittstelle
und am Ende. Am Schnitt müssen in beiden Gästen lokale Kontextspuren,
offene Kopien sowie ausstehende Ereignisse vorliegen. Jede technische
Abweichung oder fehlende Gelegenheit bleibt im geplanten Nenner.
Wirkungsraten werden deskriptiv berichtet. Das gepaarte Experiment prüft Kontinuität in
einem laufenden, vorbereiteten Gast.

Die Studie baut keine aktive Binary um. Der Aufrufer reicht den
separat gebauten dauerhaften Motorhost ein. Nur Hashes und Impulse
gehören in das Repository. RGB, Checkpoints, Journale und Gastlogs
bleiben in einem privaten Laborverzeichnis.
