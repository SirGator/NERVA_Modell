# Bild und Symbol im bestehenden Sensory-Graphen

Vorabplan für H110 und H111 des gemeinsamen Plans. Das Experiment prüft lokale Assoziation nach Bild und Symbol. Der Aufbau bleibt vollständig offline. Es gibt keine Tastatureingriffe, keine gewünschte Motorantwort, keine Belohnung und keinen Puls an einer Ausgangszelle.

## Geometrie und Daten

* Zehn Graphen mit Seeds 15001–15010. Jedes Netz besitzt 512 Verarbeitungskerne, 8×8 Helligkeitsrezeptoren mit deterministischen Spikes bei maximal 120 Hz, die vorhandene balancierte visuelle Projektion mit Verstärkung 2, eine Membranzeit von 35 ms und die regulären rekurrenten Verbindungen. Rückkopplung der Tastatur, STDP, Homöostase und das frühere Entwicklungsverfahren ruhen. Nur die geplanten Kontakte variieren.
* Vor dem ersten Bild wählen wir zwei Paare verschiedener erregender Kernzellen ohne direkten Netzhauteingang. Jeweils eine bestehende Kante verbindet den Eingang mit einem getrennten Ausgang desselben Symbols. Es zählen stabile aufsteigende Kanten-IDs. Keine Wahl anhand von Antworten oder Pixelpositionen. Die Portbindung ist eine anatomische Vorannahme. Die Zuordnung der Bilder zu Symbolen enthält sie nicht.
* Zwei Bildklassen mit heller linker bzw. rechter Hälfte. Jeweils eine Zeile bleibt schwarz. Training mit ausgesparter Zeile 0 oder 1, Helligkeiten 210 und 255, zwei Durchgänge, also 16 Präsentationen. Test mit ausgesparten Zeilen 2 bis 7 bei 190 und 235, also 24 Bilder. Jeder Versuch beginnt auf einem unabhängigen Zweig desselben Ruhezustands. Das isoliert die bleibenden Struktureffekte.
* Zuerst 24 ms Bild, dann 35 ms schwarz mit sechs Impulsen des gehörten Symbols im Abstand von 5,1 ms und Stärke 1,5. Die beiden zeitlichen Messungen verbinden die Aktivität erregender Kernzellen während des Bildes mit den späteren Aktivitäten der vier Portzellen. Ein zweiter Durchgang mit umgekehrtem Wörterbuch hält Bilder und alle Startzustände gleich. Im Test läuft das Bild allein für 50 ms.

## Auswertung

Primär zählt das gleiche Testbild unter beiden gelernten Wörterbüchern nur dann als erfolgreich, wenn beide richtigen **Ausgänge** streng gewinnen. Ein Gleichstand ist ein Fehler. Die getrennte Diagnose an den **Eingängen** prüft visuell ausgelöste Reaktivierung. Die Messgröße ist die abgeklungene Spike-Spur am Fensterende. Pro Wörterbuch werden zusätzlich Einzeltreffer, Stille und Zellidentitäten erfasst.

Die Kovarianzregel des [Frameworks](https://github.com/SirGator/NERVA/blob/0303d90/src/development/activity_formation.rs) erhält alle zulässigen erregenden Zellpaare von außerhalb der Ports zu den vier Portzellen. Radius 0,25, Gewicht 0,25, Laufzeit 1 ms, Mindestkovarianz 0,01 nach 16 Paaren. Vier Vorschlagsrunden aus derselben Evidenz mit höchstens einem neuen Kontakt je Empfänger und Runde. Der Modellhost installiert jede Runde mit den bestehenden Prüfungen. Die Kontrollen sind der Ausgangsgraph, zufällige Quellen mit exakt denselben Empfängerzahlen pro Runde, ein Wechsel des gehörten Symbols beim zweiten Auftreten jedes Bildes und Bilder ohne Symbol. Kontrollmessungen haben keine Wirkung auf die Wahl der Kontakte.

Für ein positives Ergebnis verlangen wir vorab mindestens 70 % richtige Umkehrungen, mindestens 20 Prozentpunkte Vorsprung gegenüber jeder Kontrolle und einen strikten Vorteil gegenüber der Zufallskontrolle auf mindestens acht der zehn Graphen. Diese Kriterien gelten getrennt für Eingang und Ausgang. Der Versuch prüft zwei Symbole in einer kleinen Bildfamilie. Er prüft weder freie Sprache noch abstrakte Begriffe.
