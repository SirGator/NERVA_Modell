# LR-0090-F · Längere Erfahrung und Umlernen im Kontextgraphen

Zwei Kontexte lösen in Verbindung mit derselben Cue zwei
verschiedene gelernte Folgereaktionen aus. LR-0090-D fand in zwei
Versuchsserien nach zwölf vertauschten Erfahrungen je Kontext
0/24 beidseitig richtige neue Antworten. Wir prüfen, ob der
unveränderte Graph nach längerer Erfahrung umschaltet, während
andere zuvor erworbene Assoziationen erhalten bleiben.

## Protokoll und Kontrollen

Wir verwenden 256 Zellen und 16.384 aktive Kontakte des
unveränderten `link_learning`-Hosts. Die sechs Netzstarts
900031 bis 900036 und die vier Reizbelegungen 91201 bis
91204 unterscheiden sich von LR-0090-D. Gekreuzt ergeben sie
24 Paare. Alle Arme verwenden pro Paar denselben Graphen,
dieselben Kontext- und Cue-Adressen, Pulszeiten und gleich viele
Trainingsframes. Die D-Vorgeschichte mit Erwerb, Ruhe und
disjunkten Fremderfahrungen bleibt erhalten. Der Wechselarm
und die eingefrorene Kontrolle verwenden auch für die ersten
zwölf Wechselerfahrungen pro Kontext den ursprünglichen
D-Ablauf.

- **Wechsel** lernt nach der D-Vorgeschichte die vertauschten
  Nachfolger.
- **Fortsetzung** erlebt an denselben Zeitpunkten die ursprünglich
  gepaarten Nachfolger.
- **Eingefroren** erlebt dieselben Pulse wie Wechsel. Die synaptische
  Plastizität ist vom Initialzustand an ausgeschaltet.

Vollständig gepaarte Zusatzblöcke führen auf insgesamt 24, 48, 96
und 192 veränderte bzw. fortgesetzte Erfahrungen je Kontext.
Pro Block sind beide Kontexte gleich häufig. Die Reihenfolge
ist für jeden Netz- und Reizvergleich gleich. Nach dem letzten
Block folgen 32 leere Frames entsprechend 1,024 s Ruhe.
Diagnosen finden nach 0, 12, 24, 48, 96 und 192 Erfahrungen
sowie nach der Ruhe statt. Der Host prüft jede Diagnose in
einem eingefrorenen Fork. Der fortgesetzte Zustand und seine
laufende Simulationszeit werden dadurch nicht verändert.
Neuronen erhalten nur Pulse und die experimentelle Wahl,
ob Plastizität aktiv ist.

Zur Retention verwenden wir die zwei fremden Assoziationen,
die in der D-Vorgeschichte mit jeweils eigenen Kontext-,
Cue- und Nachfolgergruppen erlebt werden. Ihre 24 physischen
Episoden bleiben in allen Vergleichsarmen exakt gleich.
Geprüft wird ihr Abruf vor diesen Episoden, unmittelbar vor
dem Wechsel und an allen weiteren Diagnosezeitpunkten.
Im Wechselblock werden keine dieser Zellen extern gereizt.
Rekurrent vermittelte Interferenz ist weiterhin möglich.

## Endpunkte

Primär zählt beidseitig richtige Auswahl der neuen Nachfolger
im Wechselarm bei 192 Erfahrungen pro Kontext. Wie in
LR-0090-D muss eine Ausgabe im festen 2,75-ms-Zeitfenster
wenigstens vier verschiedene Zellen enthalten und die andere
Ausgabe um mindestens zwei übertreffen. Stille und uneindeutige
Ausgaben zählen als Fehlschläge. Gefordert sind mindestens
12/24 beidseitig richtige Zuordnungen, mindestens 30
Prozentpunkte Zugewinn gegenüber dem Zeitpunkt nach zwölf
Erfahrungen und gegenüber Fortsetzung am selben Endzeitpunkt.
Die unteren Grenzen beider gepaarten 95-%-Intervalle müssen
positiv sein. Reiz- und Netzachse werden getrennt resampelt.

Für den Retentionsendpunkt müssen mindestens 12 Paare des
Wechselarms unmittelbar vor dem Wechsel beide unabhängigen
Anker korrekt abrufen. Davon müssen am Ende mindestens
75 Prozent beide behalten. Der Unterschied zur Fortsetzung
wird zusätzlich je Paar ausgewiesen. Nach 1,024 s Ruhe
müssen mindestens 80 Prozent der am Ende nachweisbaren
neuen Zuordnungen beidseitig erhalten bleiben. Diese
Vorgabe gilt nur bei bestandenem Erwerb. Alle Zeitpunkte,
alte Hauptzuordnung, Einzelentscheidungen, fehlende
Antworten, isolierte Komponenten und Gewichtsänderungen
werden auch bei verfehlten Kriterien berichtet. Der Versuch
prüft sensorischen Abruf bei kontrollierter Vorgeschichte.
