# Vor der Rückmeldung · 13. Dezember 2026

## Frage und Daten

Kann eine aus erkannten Wortrollen gewonnene zweite Sicht zwischen
zwei möglichen Absichten entscheiden und damit mehr vollständige
Aufträge berichtigen, als sie beschädigt? Als unabhängige Aufgabe
dient der deutsche Teil von [MTOP](https://aclanthology.org/2021.eacl-main.257/).
Die Lernmenge wurde auf Format und Umfang geprüft. 13 424 Äußerungen,
106 963 Token, 113 Absichten, 74 oberste Rollen. Entwicklung und
Test sind zu diesem Zeitpunkt nicht ausgewertet. Das frühere
[MASSIVE-Experiment](../role_memory/RESULTS.md) ist bekannt und
dient als zweiter, explorativer Vergleich.

Betrachtet werden die oberste Absicht und die flachen markierten
Argumente der dritten MTOP-Spalte. Alle Anfragen bleiben erhalten.
Verschachtelung in der siebten Spalte erst bei der Auswertung als
eigene Teilmenge behandeln. Weder untergeordnete Bedeutung noch
Ausführung sind Bestandteil der Hauptmetrik. Exakte Positionen in der
vorgegebenen Tokenfolge. Unbekannte Zielwerte als Fehler zählen.
Zu keiner Zeit für die jeweilige Vorhersage den Domänennamen, die
Identität des Beispiels, den Zielbaum oder die Zielrollen verwenden.

### Präzisierung vor dem ersten Lernlauf

Im MTOP-Lernmaterial sind die Spannen dreier Zeilen umsortiert.
In einer Zeile ist eine Spanne zweimal identisch eingetragen.
Deshalb gilt für alle Teile dieselbe Regel. Nach Position sortieren
und identische Tripel aus Anfang, Ende und Rolle einmal zählen.
Keine Anfrage entfernen.

## Unveränderter Hinweg

Erste NERVA-Stufe D, lokaler Wettbewerb mit Lehrer, acht Durchgänge
und zeitliches Mittel. Für die Rollen im Unterricht kommen die
geschätzten Absichten wie bisher aus acht getrennten Trainingsläufen
ohne die jeweilige normalisierte Wortgruppe. Bei MASSIVE die
bestehenden Gewichte und Entscheidungen wiederverwenden. Bei MTOP
alles von vorn lernen. Pro Anfrage die beiden größten Potenziale
in fester Reihenfolge der Ausgangskanäle bei Gleichheit nehmen.
Ein ursprünglicher Gleichstand bleibt in der Statistik erkennbar.
Bei einer Schwellenenthaltung der ersten Stufe bleiben die Antwort
und ihre Rollen unverändert.

Der Rollenleser mischt wie im früheren Werkzeug 75 % gemeinsame
und 25 % sequenzielle Kanäle. Verschiebung des Ausgangs ohne Rolle
um −0,125. Dynamische Suche nach der besten zulässigen Folge.
Bei beiden angebotenen Absichten die Rollen neu lesen. Dazu ein
dritter, ohne Absicht trainierter Rollenleser mit Nachbarwörtern
und derselben Grammatik, ohne Übergangsgewichte und Verschiebung.

## Ein einzelner Rückweg

Die **Hauptvariante** nimmt die Rollen unter der ersten Absicht.
Jede erkannte Angabe wird durch einen Kanal ihrer Art ersetzt.
Ein weiterer D-Leser lernt die Absicht aus dieser Darstellung,
wobei im Unterricht die tatsächlichen Markierungen verfügbar sind.
Im Einsatz erhält er ausschließlich die geschätzten Markierungen.
Bei einem Wechsel werden die Argumente der zweiten Absicht benutzt.
Die Entscheidung wird danach festgehalten. Kein Wiederholen bis
zu einer passenden Antwort.

Eine NERVA-Zelle verrechnet die positive ursprüngliche Differenz
mit der gerichteten Differenz der zweiten Sicht zugunsten des
Zweitplatzierten. Beide Differenzen werden in 1/1024 Einheiten
gerundet und bei Betrag 65 535 begrenzt. Ein Wechsel erfolgt genau
bei g · Rückdifferenz > 8 · Erstdifferenz + h. Die Auswahl auf
Entwicklungsdaten prüft g in 0, 1, 2, 4, 8, 16, 32 und h in
0, 256, 1 024, 4 096. Ziel sind maximale vollständige Treffer,
bei Gleichheit weniger Wechsel, kleineres g, kleineres h.
Der stumme Zustand ist zulässig. Zusätzlich stets g = 8 und h = 0
ausweisen. Für die praktisch empfohlene Variante den Vergleich
der Vorhersagen ohne Zugriff auf Prüfziele vornehmen.

## Kontrollen

* Dieselben Leser und Vorschläge bei stummer Rückleitung.
* Dieselbe zweite Sicht mit dem absichtsunabhängigen Rollenleser
  und mit dem Leser unter der zweiten Absicht. Die Hauptschwelle
  bleibt erhalten. Der absichtsunabhängige Weg erhält zusätzlich
  eine eigene Wahl auf Entwicklung.
* Mit der Hauptschwelle die gesamten rücklaufenden Werte zwischen
  Anfragen zyklisch verschieben, Reihenfolge nach SHA-256 mit
  Präfix 15004. Zusätzlich die Rollennamen zyklisch um einen
  Platz verschieben, ohne die Textstellen zu verändern.
* Eine getrennt gelernte Sicht ersetzt alle markierten Angaben
  durch dasselbe Symbol. Eine weitere erhält ausschließlich die
  geordnete Rollenfolge. Eigene Wahl auf Entwicklung. Belegte
  Kontaktpaare und Kanalzahl separat messen.
* Bei denselben Wechseln die neuen Rollen unterdrücken und die
  ursprünglichen behalten. Zusätzlich prüfen, ob eine erneute
  Entscheidung mit den Rollen der Alternative zurückspringen würde.
* Exakte Obergrenze des Wechsels zwischen den beiden angebotenen
  vollständigen Antworten erst nach Sicherung der Vorhersagen
  berechnen. Dies ist eine Diagnose mit Zugang zu den Lösungen.

## Vergleich und Auswertung

Auf MTOP den deutschen GELECTRA-Encoder mit einer neuen gemeinsamen
Aufgabe anpassen. Zwölf Durchgänge, Ausgangslernrate zehnfach,
wie beim stärkeren früheren Vergleich. Wahl der Epoche nach
vollständigen Entwicklungstreffern mit lokaler Wortentscheidung.
Für diesen Zustand dieselbe zusätzliche Grammatik und fünf
normierte Verschiebungen wie in der [Decoderkontrolle](../role_memory/DECODER.md).
Lokale Wahl im Gleichstand bevorzugen. Keine Signale an NERVA.
Für MASSIVE die frühere auf Entwicklung gewählte Referenz nehmen.

Hauptvergleich auf dem vollständigen deutschen MTOP-Test ist
Hauptvariante minus stummer Rückweg. Absolute Gewinne und Verluste,
Absichten und exakte vollständige Anfragen, Argumente und Mikro-F1,
Spitzen der möglichen Korrektur. Sekundär eine Teilmenge je erster
im Lernen und in der Entwicklung nicht vorhandener normalisierter
Wortfolge sowie die verschachtelten Beispiele. Paarweise 95-%-Intervalle
über 4 000 Wiederziehungen ganzer Gruppen gleicher normalisierter
Wortfolge mit Startwert 15001. Kein Weglassen fehlgeschlagener
Bedingungen. Erst Einstellungen speichern, dann Prüfantworten ohne
Zielzugriff sichern, dann auswerten. Nachträgliche Änderungen
getrennt als explorativ kennzeichnen.
