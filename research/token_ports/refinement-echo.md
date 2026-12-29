# Lokale Paarung kann die fehlenden Zeichenverbindungen aufbauen

Mit einer Rückmeldung der eigenen Ausgabe entstehen **160 von 160
richtigen direkten Kontakten** auf 40 neuen Graphen. Von 372 bis
409 räumlich verfügbaren erregenden Quellen wählt jeder Empfänger
seinen passenden Zeicheneingang. Nach dem visuellen Lernen sind
6.474 von 7.680 Positionen vollständig gelöst. Die vorgegebene
Verdrahtung liefert in allen 30.720 Einzelprüfungen genau dieselben
Aktivitätswerte und Entscheidungen.

Die [Hauptkriterien](refinement-echo-protocol.md) werden erfüllt.
Die zusätzliche Hürde für den Nutzen der hemmenden Kontakte wird
verfehlt. Wir haben die Erkundung gezielt ausgelöst und den
Ausgängen korrekte Zeicheneingaben zurückgemeldet. Das Verfahren
braucht in diesem Versuch also sowohl eine Anregung als auch
informative Rückmeldung.

## Entstehung der neuen Kontakte

Bei den Startgraphen 22621 bis 22660 von je 512 Verarbeitungszellen
fehlen alle 16 möglichen Verbindungen von den vier Eingängen zu den
vier Ausgängen. Vor dem ersten Bild laufen 32 Erkundungen auf
schwarzem Hintergrund. In allen vier Rückmeldebedingungen folgt
die jeweils führende Ausgabe der angeregten Zelle. Daher lässt
sich hier nicht unterscheiden, ob eine Rückmeldung des tatsächlich
erzeugten Zeichens besser ist als eine des Impulsindex.

Jeder Empfänger vergleicht seine frühere Aktivität mit der
späteren Aktivität einer möglichen Quelle über die
[gemeinsame Paarungsregel](https://github.com/SirGator/NERVA/blob/8d7df97/src/development/local_pairing.rs).
Alle korrekten Verbindungen erreichen die Gewichtsgrenze 0,35.
Danach läuft das Modell ohne Zeitsprung weiter und sucht in den
64 Bild-Zeichen-Paaren den Vergleichspartner für die visuelle
Regel wie [zuvor](refinement-partner-current.md). Alle 640
Zuordnungen über die vier getrennten Verläufe je Graph stimmen.

Die Rückmeldung um ein Zeichen verschoben erzeugt alle 160
entsprechend gedrehten Kontakte. Sie verschiebt auch alle 640
späteren Vergleichsentscheidungen. Die entkoppelte Folge löst
ebenfalls 160 Verbindungsbildungen aus. Keine davon trifft den
richtigen Eingang. Ohne Rückmeldung entstehen keine Kontakte
durch die Erkundung.

## Bildantworten nach der Übung

Die Prüfung verlangt für dasselbe Bild bei vier geänderten
Bild-Zeichen-Paarungen jedes Mal einen Spike am richtigen Ausgang
und seinen eindeutigen Vorsprung. Vier Helligkeiten mit je 48
Positionen ergeben 192 vollständige Aufgaben je Graph.

| Rückmeldung und Eingriff | Vollständig / 7.680 | Einzeln / 30.720 |
|---|---:|---:|
| Eigene Ausgabe | 6.474 | 29.191 |
| Um ein Zeichen versetzt | 0 | 88 |
| Von der Ausgabe entkoppelt | 0 | 404 |
| Keine Rückmeldung | 0 | 115 |
| Nur gewachsene Kontakte in den Ruhezustand übertragen | 6.475 | 29.191 |
| Gleiche Erkundung, Wachstum am Zeichenport aus | 0 | 117 |
| Gleiche Erkundung, Verbindungen vorgegeben | 6.474 | 29.191 |
| Gewachsene Zeichenkontakte, visuelle Quellen ausgelost | 73 | 8.757 |
| Neue visuelle Erregung gesperrt | 0 | 0 |
| Neue visuelle Hemmung gesperrt | 6.168 | 28.713 |

**Der gerichtete Eingriff dreht die Antworten.** Für die versetzte
Rückmeldung sind bei Wertung in der vorhergesagten Gegenrichtung
6.626 Positionen vollständig richtig. Auf allen 40 Graphen gibt es
mehr vollständige Lösungen als bei Auswertung nach der ursprünglichen
Zuordnung. Ohne die neuen Zeichenkontakte gelingt nach derselben
Erkundung keine vollständige Lösung. Das Übertragen allein der
Kontakte in den Ruhezustand ergibt in Summe eine Lösung mehr und
35 Gleichstände auf 40 Graphen.

Die Sperre der neuen visuellen Hemmung kostet 306 Lösungen auf
31 Graphen gegenüber der verlangten Differenz von 384. Die Zahl
zusätzlich spikender Konkurrenzzellen steigt von 472 auf 1.184,
während der richtige Ausgang in 972 statt 1.103 Fällen still
bleibt. Das passt zu einer Rolle der Hemmung bei der Abgrenzung
konkurrierender Antworten. Der Effekt ist kleiner als gefordert.
Die [frühere Unterbrechung](refinement-bridge.md) verwendete bereits
verbundene Portzellen auf anderen Graphen. Der Unterschied der
absoluten Erfolgszahlen zwischen diesen Studien ist kein isolierter
Effekt des neuen Verfahrens.

## Prüfung und Kosten

~~~sh
python3 -B research/token_ports/refinement_echo.py
python3 -B research/token_ports/refinement_echo.py --run /tmp/new-echo --jobs 6
~~~

Die [Messdateien](refinement_echo) enthalten das Erkundungsprotokoll,
die anfangs freien Quellen, Entscheidungen, Gewichte und Antworten.
Die [unabhängige Auswertung](refinement_echo.py) berechnet die
Kovarianzen der Erkundung, projizierte Gewichtskorrekturen und die
Antworten erneut. Der [Versuchscode](../../Modell/examples/token_binding/echo.rs)
verwendet den bestehenden Simulator mit eingefrorener regulärer
Plastizität und expliziter Einfügung der lokal vorgeschlagenen
Kontakte an Versuchsgrenzen. Die Laufzeit aller Prozesse beträgt
summiert 2.281,557 s bei sechs parallelen Jobs und maximal 22.328 KiB
RSS je Prozess.
