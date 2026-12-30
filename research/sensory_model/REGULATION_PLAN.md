# Vorabfestlegung zur Auswahl bei einer leeren Bildposition

Die [Prüfung des gespeicherten Modells](validation.md) ergab viele
unnötige Bewegungen bei leerer Zielposition. Wir prüfen, ob eine
zusätzliche lokale Vorhersage diese Fehlreaktionen verhindert und
zugleich die Auswahl zwischen zwei Bildern erhält.

## Bekannte Vorversuche

Die [Suche mit konstanten Einstellungen](omission.py) umfasst 33
Varianten auf sechs Starts mit [396 Simulationen](results/omission.json.gz).
Bei unveränderter Verschaltung gelingen 48 von 108 kombinierten
Fällen. Die beste Einstellung erreicht 97 von 108. Zwei Varianten
teilen diesen Bewegungswert. Die Einstellung mit Bildstärke 0,60
und Hemmstärke 0,30 liefert dabei mehr vollständig korrekte innere
Muster als jene mit Hemmstärke 0,45. Sie wird als Kontrolle übernommen.

Auf sechs weiteren Starts durchläuft die [Vorserie](regulation.py)
18 Varianten mit [216 Simulationen](results/regulated.json.gz). Der
Vorschlag erreicht 108/108, die unveränderte Schaltung 18/108 und
die neu eingestellte 93/108. Die Vorhersage hilft auch ohne die
gegenseitige Hemmung an den Bildausgängen. Eine einheitliche Schwelle
in der neuen Region genügt auf diesen Starts ebenfalls. Die
[Bilder](../sensory_organization/README.md) und die Vorserien sind
bei Festlegung dieses Plans bekannt.

## Was wird verglichen?

Für die Schaltung mit zusätzlicher Region verbleiben 640 Zellen und
15.904 Kontakte des Ausgangsnetzes. 35 Zellen und 4.256 Kontakte
kommen hinzu. Die [neue Region][reg] erhält Abzweige der erregenden
Auswahlzellen. Sie lernt die Vorhersage aus dem Bildimpuls. Ein
direkter Eingang von den Demonstrationszellen fehlt. Der übliche
motorische Vorimpuls hemmt die neuen Zellen während der Übung so
weit, dass die lokale Aktivierung durch die Abzweige nötig ist.

Die Schwellen der beiden Gruppen verlaufen von 0,26 bis 0,54.
Je eine hemmende Vergleichszelle pro Richtung empfängt die Differenz
der Aktivitäten. Bei der Schwelle 0,5 kann ein einzelner Spike
Unterschied ausreichen. Das entscheidende Signal erreicht die andere
Auswahlgruppe 50 µs später mit Hemmstärke 1,2. Der etwaige Vorteil
der größeren Schaltung muss gegenüber kleineren und gleich großen
Kontrollen getrennt bewertet werden.

## Messung

36 neue Starts von 30600 bis einschließlich 30635 durchlaufen
[15 Bedingungen](regulation_confirmation.py) mit je zwei Bedeutungen.
Die 96 Übungen und die neuen Ansichten folgen dem [Versuch zur
gegenseitigen Hemmung](../sensory_organization/competition.md).
Hier wird direkt an den ruhigen Elektroden angesetzt. Das isoliert
den Auswahlmechanismus vom vorbereitenden Bildvergleich.

Ein kombinierter Fall bezeichnet ein Zeichenpaar in einer neuen
Ansicht. Er verlangt 24 korrekte Entscheidungen.

- Acht verlangen die richtige Bewegung bei beiden Zeichen, beiden
  Reihenfolgen, beiden Fragebildern und beiden Bedeutungen.
- Sechzehn weitere zeigen jeweils nur eines der beiden Zeichen, an
  beiden Positionen mit beiden Fragen und Bedeutungen. Bei leerem
  Ziel ist vollständiges motorisches Schweigen nötig.

Pro Start entstehen 18 kombinierte Fälle. Die Einzelfälle teilen sich
Reize. Deshalb ist die Auswertungseinheit der Netzstart. Ergänzend
zählen wir exakte innere Muster, dieselbe Aufgabe mit h, r und y
ohne Bewegungsziele und die Leistung der getrennten Teilaufgaben.

## Drei Hauptvergleiche

Die primäre Größe ist der Anteil vollständiger kombinierter
Bewegungsentscheidungen. Die Prüfung vergleicht die Vorhersage mit
den folgenden Bedingungen.

1. In gleicher Schaltung beträgt nur die ausgehende Hemmstärke null.
2. Die kleinere Schaltung nutzt die vorab gewählte beste Einstellung
   der ersten Messreihe.
3. Die gleiche Hemmung erreicht ihr Ziel nach 100 statt 50 µs.

Für jede Differenz werden 99.999 Ziehungen ganzer Starts mit
Zurücklegen und ein Intervall mit 98,33 % Abdeckung berichtet.
Ein deutlicher Vorteil verlangt eine Untergrenze über fünf
Prozentpunkten und eine einseitige obere Binomialsumme unter
0,05 / 3 für die Zahl der Starts mit mehr als fünf Punkten Gewinn.
Ein Start mit genau fünf Punkten zählt dabei nicht als Gewinn.

Die Kontrollen mit 49 und 51 µs sind Zusatzmessungen. Die Prüfung
der Lerngewichte und der exakten Spikezeiten soll zeigen, ob
verändertes Lernen oder ein Unterschied beim Abruf vorliegt. Für
die gleich großen Kontrollen ohne Ausgang und mit verspätetem
Ausgang vergleichen wir die vollständigen Trainingsspuren und
Gewichte. Beim Abschalten der Lernkontakte oder der lokalen
Lehrabzweige prüfen wir, was in den unveränderten Teilen des
Netzes erhalten bleibt.

[reg]: ../examples/sensory_organization/timed_visual/regulator.rs
