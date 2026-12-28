# Kann eine Zelle ihren lokalen Vergleichspartner selbst bestimmen?

Die [kombinierte Schaltung](refinement-assembly.md) nutzt beim
Lernen für jeden Ausgang den vorgegebenen Zeicheneingang als
Vergleich. Die spätere Spike-Spur dieses Eingangs wird durch sieben
geteilt. Wir untersuchen die Wahl der Quelle und die Anpassung des
Faktors mit der bereits vorhandenen zentrierten Paarungsregel.

## Vorhandene Anatomie und lokale Beobachtungen

40 neue Graphen 22451 bis 22490. Die acht festen Ports und die
Verbindungen vom jeweiligen Eingangs- zum Ausgabeneuron bleiben
wie in der Referenz bereits bei der Initialisierung vorhanden.
Die simultane Eingaberegel mit visueller Belichtung und 6 ms
synaptischer Erholung, alle Bild-Zeichen-Paare und Prüfungen
bleiben gegenüber dem [vorigen Versuch](refinement-assembly-protocol.md)
unverändert.

Jeder Ausgang beobachtet bei den ersten 64 Bild-Zeichen-Paaren
die eigene spätere Aktivität y und die spätere Aktivität x aller
direkt verbundenen erregenden Vorgänger im Verarbeitungsnetz.
Die Auswahl sieht weder die Liste der Eingabeports noch die
Bedeutung des Zeichens. Alle Beobachtungen betreffen den
Spurenzuwachs im 50-ms-Fenster nach dem Bild.

Die Auswahl maximiert Cov(x,y) geteilt durch die Wurzel aus
Var(x) + 0,01 bei positiver Evidenz über 0,000001. Bei Gleichstand
gewinnt die kleinere Neuronenkennung. Der lokale Verstärkungsfaktor
ist Cov(x,y) / (Var(x) + 0,01), begrenzt auf null bis eins. Beides
liefert die unveränderte Paarungsregel. Wenn kein Kandidat positiv
ist, bleibt der eigene Messwert erhalten. Der ermittelte Partner
und seine Stärke gelten für Kontaktbildung und Gewichtsübung.
Nur die neu gewählten physischen Verbindungen wirken in der Prüfung.

## Vergleiche

1. Eigene spätere Aktivität des Ausgangs.
2. Vorgeschriebener Partner mit Faktor 1/7 wie zuvor.
3. Vorgeschriebener Partner mit lokalem Faktor.
4. Lokal gewählter Partner mit Faktor 1/7.
5. Lokal gewählter Partner mit lokalem Faktor als Hauptbedingung.
6. Dieselbe Auswahl mit einer zyklisch um ein Beispiel verschobenen
   späteren Aktivität im jeweiligen Übungsfenster.
7. Zufällige Partner der neuen E- und I-Kontakte unter Erhalt
   der Polarität je Empfänger, bei gleicher lokaler Vergleichsregel.

In Bedingung 5 sperren wir ferner die neu gebildeten erregenden
und hemmenden Kontakte getrennt während der Prüfung.

## Kriterien

Die lokale Regel muss mindestens 90 % der 640 vorgegebenen
Partner finden. Wir berichten die Zahl der echten Wahlmöglichkeiten
und die Treffer unter mindestens zwei verfügbaren Kandidaten
separat. Das ist eine Kontrolle an anatomisch bereits zugeordneten
Ports. Wir verlangen mindestens 6.144 vollständige Lösungen von
7.680 und höchstens 154 weniger als mit dem vorgegebenen Partner
und Faktor. Gegenüber Verschiebung, zufälligen neuen Quellen sowie
jeder einzelnen Sperre verlangen wir jeweils mindestens 384
zusätzliche Lösungen mit Gewinn auf mindestens 26 der 40 Graphen.
Der Vergleich mit der eigenen Aktivität sowie die beiden gekreuzten
Bedingungen dienen der Diagnose. Maßgeblich sind Entscheidungen
über alle vier Zuordnungen an denselben Bildern. Wir berichten
auch die einzelnen Treffer, Kosten und alle negativen Befunde.
