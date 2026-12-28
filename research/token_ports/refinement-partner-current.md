# Die einfache Kovarianz genügt auf diesen 40 Graphen

**Alle 640 vorgesehenen Vergleichspartner** werden anhand der
Kovarianz der beiden späteren Aktivitäten identifiziert. Die
Gewichtung mit der Anfangsstärke des Kontakts oder seiner Stärke
nach der Konsolidierung liefert dieselben Entscheidungen. Die
[unabhängige Prüfung](refinement_partner_current.py) bestätigt, dass
die neu gebildeten Kontakte, ihre Gewichte und sämtliche gemessenen
Antworten dieser drei Regeln mit der Vorgabe bei gleicher
[Effektivwertnormierung](refinement-scale-choice.md) übereinstimmen.

Das [vorab festgelegte Gesamtziel](refinement-partner-current-protocol.md)
wird verfehlt. Gegenüber der früheren normierten Wahl ist der
Gewinn kleiner als gefordert. Die starke anfängliche Verbindung
zwischen den je einem Zeichen fest zugeordneten Neuronen ist bei
allen Varianten vorhanden.

## Ergebnisse auf 22541 bis 22580

40 neue Startgraphen, vier geänderte Zuordnungen je Graph und vier
Helligkeiten. Eine vollständige Lösung erfordert für dasselbe Bild
in allen vier getrennt ausgebildeten Zuordnungen den jeweils
richtigen, feuernden und eindeutig führenden Ausgang.

| Vergleich beim Lernen | Partner richtig / 640 | Vollständig / 7.680 | Einzeln / 30.720 |
|---|---:|---:|---:|
| Vorgegeben mit 1/7 | vorgegeben | 6.363 | 29.042 |
| Vorgegeben mit Effektivwert | vorgegeben | 6.196 | 28.771 |
| Durch Streuung normierte Kovarianz | 635 | 6.160 | 28.719 |
| Einfache Kovarianz | 640 | 6.196 | 28.771 |
| Kovarianz mal Anfangsstärke | 640 | 6.196 | 28.771 |
| Kovarianz mal konsolidierte Stärke | 640 | 6.196 | 28.771 |
| Nur Anfangsstärke unter positiv belegten Kandidaten | 592 | 4.926 | 27.111 |
| Anfangsstärke mal Kovarianz, zeitlich versetzt | 640 | 1 | 1.359 |
| Zufällige neue Quellen | 640 | 89 | 8.861 |
| Neue Erregung gesperrt | 640 | 0 | 0 |
| Neue Hemmung gesperrt | 640 | 5.748 | 28.090 |

Es gab 624 Entscheidungen mit mindestens zwei verfügbaren
Nachbarn. Bei 299 Entscheidungen hatten mindestens zwei positive
Evidenz. Im letzten Tabellenabschnitt betreffen die Eingriffe die
Lernzeitpunkte oder die neuen Synapsen. Die ursprüngliche Auswahl
von Vergleichspartnern ist gleich.

Die Gewichtung mit der anfänglichen Stärke erreicht die Kriterien
für Partnerwahl, absolute Leistung und Vergleich mit der Vorgabe
bei gleicher Normierung. Der Abstand zur früheren normierten
Auswahl beträgt nur 36 Lösungen bei einem Sieg und 39 Gleichständen.
Gefordert waren 154. Gegenüber der Vorgabe mit 1/7 fehlen insgesamt
167 Lösungen. Die zusätzlich geprüfte Grenze lag bei 154.

Die zeitliche Verschiebung, Quellenauslosung und Sperre der neuen
Erregung schaden auf allen 40 Graphen. Ohne neue Hemmung gehen
448 vollständige Lösungen verloren, mit Verlusten auf 34 Graphen.
Dabei nehmen die ausbleibenden Spikes am richtigen Ausgang von
1.370 auf 1.147 ab. Die Zahl der ebenfalls aktiven Konkurrenzzellen
steigt von 660 auf 1.700. Dieser Befund ist mit selektiver Konkurrenz
vereinbar. Er zeigt keinen zusätzlichen Nutzen der Gewichtung
gegenüber der einfacheren lokalen Regel.

## Reichweite und Reproduktion

Der [Versuch](../../Modell/examples/token_binding/partner_current.rs)
nutzt die [lokale Kovarianz](https://github.com/SirGator/NERVA/blob/8d7df97/src/development/local_pairing.rs)
aus dem gemeinsamen Framework. Die Zellen tragen vor der ersten
Bild-Zeichen-Paarung bereits eine feste Anatomie. Die 640 Treffer
belegen die Auswahl vorhandener Partner in dieser Bedingung.
Eine spontane Entstehung der ursprünglichen Verbindungen wurde
hier nicht geprüft. Der nächste kausale Vergleich ist ihre
getrennte Unterbrechung während Ausbildung und Prüfung.

~~~sh
python3 -B research/token_ports/refinement_partner_current.py
python3 -B research/token_ports/refinement_partner_current.py --run /tmp/new-weighted --jobs 6
~~~

Die [Messdateien](refinement_partner_current) enthalten alle
beobachteten Kandidaten, die Kontaktstärken vor und nach der
Konsolidierung, die gewählten Faktoren, die entstandene Struktur
und sämtliche Prüfantworten. Die summierte Laufzeit der Prozesse
beträgt 2.359,29 s bei bis zu sechs parallelen Jobs und maximal
22.072 KiB RSS je Prozess.
