# Welche vorhandenen Verbindungen beeinflussen die vier Ausgänge?

Die [Mustertrennung](separation.md) zeigt eine Lücke zwischen dem
Antrieb über neu gebildete Kontakte und der Rangfolge an den vier
Ausgabeneuronen. Zunächst untersuchen wir die Rolle der schon vor dem
Lernen vorhandenen Verbindungen zu diesen Ausgängen. Die Ergebnisse
sollen die Ursache eingrenzen. Sie ändern das Betriebsmodell nicht.

## Eingriff nach dem Lernen

Wir verwenden die unveränderte Lernfolge der Integrationsreferenz mit
verteilten Bildlücken, Verstärkung 2, Zeitkonstante 35 ms und jeweils
32 neuen Kontakten zu den acht Ports bei einem Gewicht von 1,5 / 32
je Kontakt. Wir kennzeichnen die ursprünglichen eingehenden Synapsen
an den vier Ausgabeneuronen vor dem Lernen und unterscheiden drei Gruppen.

- E umfasst erregende Quellen außer den acht Tokenports.
- I umfasst hemmende Quellen.
- P umfasst Quellen aus den acht Tokenports. Sie sind alle erregend.

Wir vergleichen alle acht Kombinationen aus offener und unterbrochener
Übertragung für diese Gruppen. Die Maske verwendet die Bits 1 für E,
2 für I und 4 für P. Das Framework deaktiviert nur die ausgewählten
alten Kontakte und entfernt noch ausstehende Ankünfte dieser Kontakte.
Es behält die Gewichte, bereits eingegangene Ströme, alle inneren
Zustände und neu gebildeten Synapsen unverändert. Zwischen den
Prüfbildern gibt es weiter 50 ms Dunkelheit. Das Netzwerk erzeugt
seine Ausgabe unverändert aus den vier Aktivitäten.

## Kontrollen und Auswahl

Bei jedem Eingriff bleiben die Paarung, der unveränderte Graph ohne
Neubildung, zufällige Quellen mit angepasstem Kontaktbudget und eine
unabhängige Benennung erhalten. Alle Kontaktlisten und Portidentitäten
müssen über die Masken hinweg identisch bleiben. Die Kontrollmaske 0
muss sämtliche bisherigen Daten der zehn Entwicklungsnetze 15071 bis
15080 exakt reproduzieren. Wir erfassen die Zahl alter Synapsen jeder
Gruppe und die Zahl abgebrochener Ankünfte.

Die Auswahl maximiert unter Masken 1 bis 7 die Zahl vollständig
korrekter Bilder abzüglich der Bilder mit null richtigen Zuordnungen,
dann die Zahl richtiger Einzelantworten. Danach bevorzugen wir weniger
blockierte Gruppen und die kleinere Maske. Zur Bestätigung prüfen wir
Maske 0 und die Auswahl auf zwanzig neuen Graphen 15221 bis 15240 bei
umgekehrter Klassenfolge. Ein Gewinn verlangt mindestens 96 zusätzliche
Punkte, mehr richtige Einzelantworten und einen Vorteil auf mindestens
15 Graphen. Davon unabhängig bleibt das bisherige Qualitätsziel bei
672 vollständig richtigen Bildern von 960 und mindestens 240 mehr als
bei jeder Kontrollpaarung. Bewertet wird ausschließlich der eindeutige
Sieger mit neuem Spike am Ziel. Wir erfassen Laufzeit und Prozessspeicher
für alle Versuche. Beobachtungen an gezielt blockierten Synapsen
belegen keine selbstständige strukturelle Anpassung.
