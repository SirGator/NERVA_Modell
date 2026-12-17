# Blindes Zielreplay und gelernte Aktionsauswahl

## Frage und Zielkriterium

Eine Zielprobe enthält ausschließlich die Rezeptorimpulse eines beobachteten
Bildzustands. Der Host liest aus, ob nur eine der beiden registrierten
Motorgruppen ein Quorum von sechs der acht verschiedenen Zellen erreicht.
Beide Quoren oder kein Quorum ergeben Enthaltung. Die Aktionszuordnung der
Motoranschlüsse wird vor der Initialisierung gezogen und ausschließlich vom
Aufrufer und Ausleser verwendet. Lernregeln werten lokale Ankünfte und
Zellentladungen aus.

Die Primärprüfung verwendet die sechs archivierten Debian-Tripel und vier
Initialisierungen. Jede Initialisierung prüft jedes Tripel. Ein Tripel zählt,
wenn A und B bei ihren Zielimpulsen genau ihre erwarteten exklusiven Quoren
erreichen und Warten stumm bleibt. Primär gelten mindestens 18/24 Tripel im
chronologischen Arm und mindestens 18/24 bei gekreuzter Zuordnung unter
Auswertung der umgekehrten Zuordnung. Vor Erwerb, eingefroren und nach
Unterbrechung der verzögerten Spur sind je höchstens 1/24 korrekte Tripel
zulässig. Der gekreuzte Arm darf unter der ursprünglichen Zuordnung höchstens
1/24 erreichen. Warten muss im chronologischen Arm in allen 24 Fällen
Enthaltung liefern. Alle Gruppen erhalten dieselbe Zahl von Zellen und
Kontakten, die gleichen Seeds und dieselbe Reihenfolge nach Aktionsports.
Die sechs Tripel sind frühere physische Aufnahmen mit derselben Impulsform.
Die 24 Netz- und Reizkombinationen gelten als gepaarte Arbeitsstichprobe.

## Graph und Interventionen

Die festen lokalen Erst- und Wiederholungswege sind für alle 384
Rezeptoradressen gleich. Die Wiederholungszelle erhält zwei unterschwellige
Wege des Rezeptors mit 1.200 µs Laufzeitdifferenz. Der langsame Erstweg läuft
über eine eigene Onset-Zelle mit 3.300 µs Refraktärzeit. Ihr Impuls erreicht
die Erstzelle insgesamt 2.600 µs nach dem Rezeptorereignis.
Die Wiederholungszelle kann über eine lokale inhibitorische Zelle den
verzögerten Erstweg kurzzeitig unterdrücken. Der vorab bestimmte
`first_repeat`-Kontrollarm setzt das Gewicht dieses Hemmkontakts auf null.
Er behält dieselben Kontaktplätze. Ein synthetischer Zweipulstest zeigte vor
der ersten Archivmessung, dass beim direkten Erstweg der zweite Puls nach
einem erfolgreich gehemmten ersten Puls erneut eintreffen konnte. Die eigene
Onset-Zelle hält dieses Zeitfenster unabhängig von der Zielhemmung. Mit der festen Hemmung erhält ein nicht wiederholter
Rezeptor einen späten Erstcode, ein zur Koinzidenz passender Doppelpuls einen
Wiederholungscode. Die festen Wege bilden eine modellierte Voraussetzung
für die Probe. Ob NERVA seine sensorischen Merkmale selbst ausbildet, bleibt
eine eigene Untersuchung.

Jede Merkmalszelle hat anfänglich schwache, plastische Kontakte zu allen
16 Planmotorzellen. Der wirklich aktivierte Motorport erzeugt in seiner
Planmotorzelle über einen festen Kontakt nach 9.500 µs eine Aktionsspur.
Die sensorische Rückmeldung beginnt typischerweise bei 25.000 µs, nach
der Motorerregung bei 22.000 µs. Die Folge Ankunft des Merkmals vor
Aktionsspur macht lokale Paarplastizität in Wirkungsrichtung möglich.
Der Spurunterbrechungsarm nullt bei unveränderter Topologie den einzigen
Motor-zu-Plan-Kontakt jedes Ports. Die Probe behält dieselbe Auswertung,
lässt keine externen Motorimpulse zu und friert jedes Zustandsfork ein.

## Protokoll

Je Netzstarts 93521–93524 werden 24 permutierte Blöcke mit je A, B und
Warten verwendet. Die Primärarme sind `chronological`, `frozen`, `swapped`
und `trace_off`. `swapped` ordnet die aufgezeichneten Folgen beim Erwerb den
jeweils anderen Motoranschlüssen zu. Er testet die gelernte Beziehung bei
derselben sensorischen Dosis und Position im Zeitfenster. `first_repeat`
misst den Beitrag der vorgelagerten Hemmung. `first_only` entfernt im
Erwerb und in der Probe den späteren Impuls je Adresse und prüft, ob der
feste Reizfront die verbleibenden Unterschiede nutzen kann. Diese beiden
Kontrollen sind sekundär. Das Experiment exportiert die gewählte Aktion
und die tatsächlichen Zellspikes je Trial. Das Reproduktionsskript prüft
Aktion, Gewichtsänderungen, exakte sensorische Zustellung und
deterministische Ausgabe. Ein Erfolg betrifft genau diese wiederholten
Impulsformen und diese zwei Aktionsmöglichkeiten. Die Wirkung einer in der
VM autonom ausgeführten Wahl wird in einem getrennten Lauf geprüft.
