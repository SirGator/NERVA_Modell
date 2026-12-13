# Vergleichsbedingungen vor der Benotung

## Reihenfolge

GEM-SGD nutzt Beispiele mit mindestens einem Wert und ohne die
Feldbezeichnung intent oder die Werte True und False. Von 81 486
Trainingsaufträgen ließen sich 81 310 mit verschiedenen, nicht
überlappenden Textstellen für die Werte versehen. Bei Mehrdeutigkeit
erhält ein längerer Wert Vorrang. Bevorzugt wird eine Stelle mit
Wortgrenzen, danach die erste mögliche. Die Zuordnung kann bei
mehrdeutigen Angaben falsch sein. MTOP gibt die Grenzen vor.

Der Lernlauf vergleicht 82 303 Aufträge mit mindestens zwei Werten.
Fünf Durchgänge, Kopie jedes Wertes als Block. Der Schreiber sieht
die sortierten Rollen, ihre Häufigkeiten, Dienst und Handlungen.
Für gleiche Rollen erhält er laufende Nummern. Der Text der Werte
dient der Sortierung und Kopie. Die dynamische Variante erhält
zusätzlich die Position und die zuletzt gewählte Rolle. Die
Lernkorrektur vergleicht den gezeigten mit dem höchstbewerteten
anderen der noch offenen Kandidaten.

Für die Vorhersage alle Adressen bei jedem Schritt erneut zulassen.
Lineare Normierung auf [0,1] mit mindestens 10⁻⁶ als Nenner, danach
das Doppelte der Aktivitätsspur abziehen. Ein Schritt dauert 1 ms.
Kein Gedächtnis, Zeitkonstanten von 2, 4 und 16 ms, vertauschte
Hemmung mit 16 ms und starre Entfernung der gewählten Felder.
Die lange Spur ist die Hauptbedingung. Gleiche Werte löst jeweils
die kleinste Eingangsnummer auf.

## Wahl auf Entwicklung

Für jede der drei Aufgaben getrennt die statische oder dynamische
Variante mit den meisten vollständig richtigen Reihenfolgen bei
mindestens zwei Werten wählen. Bei Gleichstand statisch. Zusätzlich
die häufigste Reihenfolge bei bekannter Kombination prüfen,
sonst feste Sortierung. Zur Auswertung die Häufigkeit auf Gruppen
gleicher Kombination aus Handlungen, Rollen und Anzahlen beziehen.
Die Dienstnummer gehört nicht zur Kombination.

Zwei Arten der Formulierung prüfen. Gelernte Verbindungen zwischen
benachbarten Feldern einschließlich Satzanfang und Satzende sowie
eine vollständige gelernte Form mit passender Reihenfolge, die bei
einer Lücke auf die Verbindungen zurückgreift. Unter diesen beiden
Varianten den höheren Korpuswert chrF2 auf Entwicklung wählen. Bei
Gleichstand die Verbindungen. Unabhängige Kontrolle durch unveränderte
vollständige Satzmuster der häufigsten Reihenfolge, ohne Ergänzung
bei einer Lücke. Alle Formen verwenden identische neue Werte.
Ausgelassene Ausgaben als leere Zeichenfolge zählen. Zusätzlich
Wort-BLEU und die Übernahme der Werte berichten.

Die vorliegenden Referenzen sind einzelne mögliche Sätze. Eine
Übereinstimmung der Reihenfolge ist ein Maß für Imitation. Sie
prüft weder logische Wahrheit noch die einzig richtige Wortstellung.
