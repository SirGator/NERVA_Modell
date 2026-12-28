# Welche vorhandenen Eingänge kann eine Zelle lokal erhalten?

[Neue Pfade allein](local.md) reichten im vierteiligen Bildversuch
nicht aus. Die [frühere Blockade](competition.md) unterschied alte
Verbindungen nach Herkunft. Jetzt erhält jeder bereits vorhandene
Kontakt eine Chance, sich aufgrund der Aktivität an seinen beiden
Enden zu stabilisieren. Keine manuelle Ausnahme für Verbindungen
zwischen Tokenports.

## Eingriff nach 64 Paarungen

Wir bilden dieselben neuen Kontakte wie mit der zentrierten Variante
und lassen deren Stärke unverändert. Für alte Eingänge zum Port wird
in den gleichen Fenstern aus lokalen Spike-Zuwächsen ein Erhaltungsfaktor
bestimmt. Dabei bezeichnet x die Aktivität im Bildfenster, z die im
anschließenden Symbolfenster und p die Polarität der Quelle i.
Für den Empfänger j gilt

    r = max(0, p corr(xᵢ, zⱼ − xⱼ), p corr(zᵢ, zⱼ))
    w_neu = w_alt · r^α.

Konstante Reihen ohne messbare Korrelation tragen null bei. Beide
Korrelationen werden während der Exposition ohne Replay geschätzt.
Alle Änderungen erfolgen am selben Zwischenstand vor dem ersten
Testbild. Diese einmalige Konsolidierung kann stark schwächen.
Ob sie ältere Aufgaben erhält, ist ein eigenes offenes Problem.

## Auswahl

Für die Entwicklungsgraphen 15071 bis 15080 prüfen wir α = 0,5, 1
oder 2 jeweils nur an den vier Ausgangszellen oder an allen acht Ports.
Die übrigen alten Verbindungen bleiben unverändert. Wir berichten
zusätzlich die lokale Bildung ohne Änderung alter Gewichte und eine
vollständige Abschwächung der alten Eingänge zu allen acht Ports.
Auswahl unter den sechs Varianten wie in der [Kontaktstudie](local-protocol.md)
nach Punkten, vollständigen Treffern, Einzeltreffern, dann nur
Ausgänge vor allen und zuletzt kleinerer Exponent.

## Bestätigung

Die 20 Startwerte 15261 bis 15280 mit umgekehrter Klassenfolge bleiben
für die ausgewählte Regel reserviert. Wir prüfen alte Gewichte unverändert,
die gewählte lokale Regel, vollständige Abschwächung an den gewählten
Empfängern und eine einheitliche Abschwächung je Empfänger und Vorzeichen,
die dieselbe verbleibende Gewichtssumme wie die lokale Regel erzeugt.
Letztere trennt Quellenauswahl von der bloßen Menge alter Aktivitätspfade.
Zusätzlich wie zuvor keine Neubildung, zufällige Quellen mit gleichen
Vorzeichen, unabhängige Benennung sowie getrennt ausgeschaltete neue
erregende oder hemmende Kontakte, jeweils mit lokaler Konsolidierung.

Erforderlich sind gegenüber unveränderten Gewichten 96 zusätzliche
Punkte, mehr Punkte in mindestens 14 von 20 Graphen und mindestens
gleich viele Einzeltreffer. Einen eigenständigen Nutzen der
quellenspezifischen Auswahl verlangen wir mit mindestens 48 Punkten
Vorsprung und mindestens 14 gewonnenen Graphen gegenüber dem
gewichtsgleichen Eingriff. Das Qualitätsziel bleibt 672 von 960
mit mindestens 240 Vorsprung zu den drei Kontrollbedingungen.
Der Test belegt keine allgemeine Fähigkeit zum lebenslangen Lernen.
