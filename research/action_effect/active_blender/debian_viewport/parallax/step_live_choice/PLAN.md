# Gelernte native Wahl führt eine echte Kamerahandlung aus

Zwei frische, nacheinander gestartete Debian-Gäste ohne Netzwerk
verwenden dieselbe feste Szene `confirmation/near_left`. Beide
lesen dieselben zwei schreibgeschützten Medien. Pro Gast wird
ein vollständiger Ablauf durchgeführt. Keine Wiederholung,
andere Szene oder Auswahl nach einer Modellantwort.

Der Anlauf übernimmt die ersten 47 Gelegenheiten der bestehenden
[Schrittweiten-Chronologie](../step_transfer/PLAN.md). Unmittelbar
nach Schritt 47 hat sich die Kamera von +0,30 (Bild A) zu +0,60
(Bild B) bewegt. Beide Gäste behalten am Rand dieselbe reale
Tastenbindung. Port 0 bedeutet oben und versucht weiter nach
außen zu fahren. Port 1 bedeutet unten und führt nach innen
zurück. Warten löst keinen Tastendruck aus.

Das native Programm startet mit `--prospective-motor` und dem
gleichbudgetigen Modus `motor_readout: "balanced"`. Beide
Lernarme erhalten je 24 Erwerbserfahrungen aus den ursprünglichen
Endpunktfällen der Quellfamilie, erzeugt von
[`prospective_choice.prepare`](../prospective_choice.py).
Im ersten Arm stimmt die Verbindung der Reize mit den
Motorports mit der realen Tastenausführung überein. Im zweiten
Arm sind ausschließlich die Trainingsports vertauscht. Keine
Aufnahme der Live-Gäste oder der Bestätigungsfamilie geht in
den Erwerb ein. Die erwarteten Entscheidungen am rechten Rand
sind Port 1 mit Bewegung im ersten Arm und Port 0 mit quittiertem
Randanschlag im zweiten. Warten bleibt ein echtes mögliches Ergebnis.

Die aktuell gesehenen Vollbilder A und B werden unverändert mit
dem bisherigen 32×20-Sensor kodiert. Der native Graph erhält
weder C noch eine Kennzeichnung des Rands. Vor dem autoritativen
Vorschlag messen zwei eingefrorene Forks intakte und
unterbrochene Vorhersage-Motor-Verbindungen. Die Unterbrechung
soll die Vorbereitung und die Vorhersagespikes erhalten und
die motorische Wahl abstellen. Der intakte Fork darf den
autoritativen Zustand nicht verändern. Der vollständige
autoritative Vorschlag wird vor der ausgeführten Handlung
protokolliert und synchronisiert. Ausschließlich
`proposal.action` wählt die ausgeführte Taste oder Warten.
Keine Steuerung aus externen Spikezahlen, erwartetem Ausgang
oder gemessener Kameraposition.

Erst danach wird Bild C real aufgenommen und unabhängig
optisch und über den Rezeptorcode geprüft. Der Host erhält die
tatsächlich ausgeführte Portkennung und das gemessene C.
Auch ein quittierter, visuell wirkungsloser Randanschlag
behält seine Portkennung. Warten wird als Warten bestätigt.
Dieser einzelne Empfang muss den autoritativen Zustandszähler
genau einmal erhöhen. Der Vergleich umfasst die rohen A/B-Hashes,
die gesamten Zeitfolgen beider Gäste, gewählte Taste, reale
Wirkung, Aufbewahrung des Eingangs-, Vorhersage- und
Bestätigungsprotokolls und exakte Wiederholung der nativen
Antworten aus den privaten Bilddaten.

Eine strikt gepaarte Wirkung setzt identische A/B-Zeitfolgen,
native Entscheidungen wie oben erwartet und entsprechend
unterschiedliche optische Wirkungen voraus. Die Fork-Ergebnisse
und die Vergleichbarkeit der beiden Eingänge werden getrennt
berichtet. Das vorab gewählte Präfix gehört zu einer bereits
ausgewerteten Erscheinungsfamilie. Die Live-Probe prüft
den tatsächlichen Kausalweg bis zur ausgeführten Handlung.
