# LR-0084 · Spontane Bewegung, Gewöhnung und erlernte Effekterwartung

**Eine Motorentladung kann hier eine neu erlernte neuronale Antwort auf
ihre spätere sensorische Folge auslösen. Wie zuverlässig diese Zuordnung
weitere Erfahrungen übersteht, bleibt offen.** Den gemeinsamen Erwerb mit
Erhalt erreichten 12/18 Sitzungen im ersten und 6/18 im zweiten Durchgang.
Der [Vorabplan](PLAN.md) verlangte in beiden mindestens 9/18 und positive
untere Intervallgrenzen gegen alle Hauptkontrollen. Die zweite Serie
verfehlte beide Kriterien. Ein unverändert abgespielter Fremdverlauf
erzeugte während des gesamten Versuchs exakt die gleichen neuronalen
Ergebnisse wie Eigenbewegung. Die Zuordnung alleine belegt daher keine
Erkennung der eigenen Urheberschaft.

## Was während einer Sitzung geschieht

Der [Rust-Host](../examples/action_loop.rs) baut mit `GraphBuilder` ein
stationäres Gewebe aus 192 Zellen und vier erregenden, intrinsisch aktiven
Motorzellen. Der Graph wird ohne Kenntnis der mechanischen Belegung und
der sensorischen Anschlüsse gezogen. Nur die räumliche Position des
simulierten Körpers ändert sich. Die isolierte zweiachsige Welt liefert
vorzeichengetrennte Bewegungsimpulse. Sie verwendet weder Bildschirmdaten
noch die Debian-VM oder einen Browser.

1. Jede Motorzelle erhält eine konstante Startanregung in [17, 27).
   Ihre Entladungszeit folgt der Simulation mit Membranzeit 100 ms,
   Refraktärzeit 9 ms und schwachem Rückweg aus dem Gewebe. Es gibt
   während der Entwicklung keine handgesetzten Motorimpulse. Jede Zelle
   empfängt 48 verschiedene zufällige Quellen aus den 192 Zellen.
   Bei Eingängen der Motoren ist die Stärke 0,013 fest, sonst anfangs
   0,065. Die Weiterleitung dauert 1 ms. Die Typenverteilung der 192
   Zellen wird mit Hemmungswahrscheinlichkeit 0,2 gezogen.
2. Jeder Motorimpuls läuft auch über 16 zufällige feste Zweige mit
   Stärke 1,7 und 0,5 ms Laufzeit ins Gewebe. Das gilt auch bei
   mechanisch ausbleibender Bewegung. Diese neuronale Kopie kann dort
   weitere Zellen über die 1-ms-Kontakte erreichen. Die Zielmengen
   verschiedener Kopien dürfen einander und den sensorischen Eingängen
   überlappen. Die Kopiezweige sind fest vorgegeben. Welche sensorischen
   Folgen ihnen entsprechen, hängt von der jeweiligen Umwelt ab.
3. Das mechanische Modell liest alle 500 µs die inzwischen aufgetretenen
   Motorentladungen. Keine Entladung bedeutet Abwarten. Bei mehreren
   Impulsen blockiert der Konflikt beide oder alle Kandidaten. Ein
   einzelner Motor kann um einen Gitterpunkt bewegen, sofern seine
   Achse freigegeben ist und die Sperre von 4 ms seit der letzten
   Bewegung abgelaufen ist. Diese Konkurrenz ist im Körpermodell
   vorgegeben. Es gibt keine gelernte Entscheidung zum Warten.
4. Eine tatsächliche Verschiebung erregt 2 ms nach der auslösenden
   Entladung den entsprechenden Vorzeichenkanal mit 16 Impulsen der
   Stärke 1,6 an 16 Zellen. Die vier Mengen werden disjunkt
   und unabhängig von der Motorverdrahtung gezogen. Der Zustand wird
   zwischen den Phasen nicht zurückgesetzt. Die Achsenfreigabe X, Y, X, Y
   wechselt während 5,12 s alle 1,28 s. Vorzeichen, Zahl und Reihenfolge
   der Bewegungen auf der jeweiligen Achse bleiben offen.
5. Die 192 Zellen haben Schwelle 1, Membranzeit 4 ms, Refraktärzeit
   6 ms und lokale Schwellenanhebung 0,22 nach Entladung mit 80 ms
   Abklingen. Die erregenden plastischen Synapsen nutzen `PairStdp`
   mit nächstem Zeitpartner, 1,1-ms-Fenster, 3 ms Zeitkonstanten,
   0,032 bzw. 0,024 Schrittamplitude und Obergrenze 0,82. Der simulierte
   Körper erzeugt die sensorische Konsequenz. Nur die nachgelagerte
   Auswertung vergleicht Zielgruppen, Lernerfolg und Kosten.

Die [technische Vorprobe](PILOT.md) 84000 × 8400 ergab 136 Bewegungen und
8.608 Entladungen. Danach wurden keine neuronalen Parameter geändert. Die
4-von-16-Auslese aus den Kettenversuchen und die zeitlichen Kriterien
wurden vor den Hauptdaten festgeschrieben. Beide Serien haben je sechs
neue Netzstarts gekreuzt mit drei neuen Umgebungen. Die statistischen
Einheiten sind diese beiden Startachsen. Wertungen einzelner Zellen,
Versätze oder Bewegungen sind deskriptive Zähler. Die angegebenen
95-%-Intervalle beruhen auf 4.000 gekreuzten, innerhalb der Arme gepaarten
Bootstrap-Ziehungen. Bei drei Umgebungen ist ihre Auflösung begrenzt.

## Neuerwerb und Erhalt auf Kopien

Auf diagnostischen Kopien bleiben bereits verschickte Impulse und die
intrinsische Dynamik erhalten. Frische Bewegungsrückmeldungen und
Gewichtsänderungen sind für die Abfrage gesperrt. Der Host gibt nach
12, 28 oder 44 ms einmalig einen Motorimpuls. 1,5 ms später werden
die in einer gleichzeitigen Probe ohne Impuls ebenfalls feuernden Zellen
abgezogen. Die erwartete Gruppe muss mindestens vier Entladungen und
einen strikten Vorsprung vor jeder anderen aufweisen. Der Motor muss
tatsächlich gefeuert haben. Mindestens zwei der drei Versätze müssen
gelingen.

Bei A zählt der Fall erst ab dem ersten X-Abschnitt und muss bis zum
Ende an jedem Prüfpunkt erhalten bleiben. Bei B beginnt diese Forderung
am Ende des ersten Y-Abschnitts. Zuvor darf der jeweilige Fall bei keinem
Prüfpunkt gelungen sein. Die gemeinsame Sitzung erfordert wenigstens eine
solche Zuordnung je Achse. Späterer Wiedererwerb repariert keinen früheren
Fehlschlag. Weitere X- und Y-Erfahrungen bleiben möglich. Der Test betrifft
folglich Erhalt bei aktiver Fortsetzung und wiederholter Exposition.

| Bedingung | Gemeinsam, je 18 Sitzungen I / II | Am Ende korrekt, je 72 Aktionen I / II |
| --- | --- | --- |
| Geschlossene Schleife | 12 / 6 | 48 / 41 |
| Gewichte eingefroren | 0 / 0 | 0 / 0 |
| Motor blockiert | 0 / 0 | 0 / 0 |
| Antrieb aus | 0 / 0 | 0 / 0 |
| Wirkung nach 9 ms | 0 / 0 | 0 / 0 |
| Nur X freigegeben | 0 / 0 | 26 / 31 |
| Fremdbewegung, Vorzeichen je Abschnitt durchmischt | 0 / 0 | 3 / 9 |
| Fremdbewegung, Verlauf exakt gleich | 12 / 6 | 48 / 41 |
| Exakter Verlauf ohne Antrieb | 0 / 0 | 0 / 0 |
| Vorzeichen physisch vertauscht | 9 / 8 | 41 / 42 |
| Ohne Schwellenanhebung | 12 / 7 | 40 / 38 |
| 16 kurze Abschnitte | anderes Prüfraster | 46 / 46 |

* Die gemeinsame Differenz zur jeweiligen Hauptkontrolle lag bei
  +66,7 Punkten [27,8 bis 100] und +33,3 Punkten [0 bis 77,8]. Alle vier
  durchgehend korrekten Zuordnungen zugleich erreichten 3/18 und 2/18.
  Nach Wechsel der physischen Kopplung traf die Endprobe 41 bzw. 42 der
  neuen Zuordnungen und jeweils nur 3 der vorherigen. Dies vergleicht
  neu gestartete Schaltungen unter geänderter Verdrahtung.
* Bei Trennung der 16 eigenen Kopiezweige eine Mikrosekunde vor dem
  Prüfimpuls gingen beide Endwerte auf 0/72 zurück. Das Abtrennen von
  16 Zweigen am jeweils nächsten Motor ließ 48/72 und 41/72 bestehen.
  Die eigentliche Motorentladung war in den Vergleichskopien identisch.
  Diese exakte Intervention zeigt die Abhängigkeit der Auslese vom
  aktivierten Weg. Der Kontrollmotor wurde dabei nicht selbst angeregt.
* Die durchmischte Fremdbewegung bewahrt Zeiten, Dosierung und
  Vorzeichenhäufigkeit. Beide Aktivitätszähler, Spikes insgesamt und
  Motorentladungen, lagen nur bei 1/18 und 3/18 Paaren innerhalb der
  geplanten ±10 %. Die Gesamtspikezahlen der Fremdsteuerung lagen bei
  146.321 und 145.631 gegenüber 188.010 und 195.651. Der Vergleich
  trennt Kontingenz und Aktivität daher nur unvollständig. Beim exakten
  Fremdverlauf stimmen Spikes, Proben und Gewichte in 36/36 Paaren
  überein. Aus identischen Erfahrungen lässt sich in diesem Aufbau die
  Kausalrichtung der äußeren Mechanik nicht erschließen.
* Nach je zwei kurzen Abschnitten (640 ms) gelang noch keine der
  72 Zuordnungen pro Serie. Bei gleicher Dauer von 2,56 s erreichten
  die kurzen Phasen 59 / 59, die langen 53 / 57. Bei 5,12 s kehrte
  sich der Unterschied in der ersten Serie um. Die Intervalle der
  Enddifferenzen schließen null ein.

### Warum verlorene Antworten genauer untersucht werden sollten

Die [nachträgliche Auswertung](audit.py) findet 51 und 56 von je 72
Zuordnungen unmittelbar nach der ersten zugänglichen Phase, davon
41 und 33 ohne späteren Ausfall. Von den zehn und 23 ersten Verlusten
fielen fünf und 15 erst am letzten Prüfpunkt auf. Bei jedem ersten
Verlust feuerte der geprüfte Motor in mindestens zwei Versätzen.
Über die 99 Einzelversätze gab es 21 ausbleibende Motorentladungen,
44 ausgelöste Versuche mit weniger als vier Zielantworten, 13 mit
stärkerem Konkurrenten sowie sieben Gleichstände bei genügender
Zielzahl und 14 Einzeltreffer. Das lässt die Ursache des späteren
Verlusts offen.

Ein nächster Versuch sollte direkt vor und nach dem ersten Ausfall
dieselben Motorimpulse bei gleicher Vorgeschichte auf Kopien prüfen.
Getrennt zu variieren wären die lokalen Gewichte und die abklingende
Schwellenanhebung. Ein Wiederauftreten nach reiner Erholung bei
erhaltenen Gewichten würde für vorübergehend blockierten Abruf sprechen.
Eine gezielte Rücksetzung ausschließlich der inzwischen veränderten
Kontakte auf den vorherigen Zustand wäre eine eigene Kausalprobe.

## Tatsächliche Bewegung und spontane Voraktivierung

Bei aktiver Schleife bewegte sich der Körper 2.508 bzw. 2.374 Mal.
Unter 184.320 Takten pro Serie gab es 177.821 / 178.202 ohne Motorimpuls,
442 / 512 Konflikte, 3.073 / 2.854 gesperrte Achsen und 476 / 378
noch laufende mechanische Sperren. Die Motorzeitfolgen unterschieden
sich in sämtlichen 36 Paaren von der blockierten Variante. Ohne
Antrieb und ohne Fremdbewegung blieb das Gewebe still.

Im laufenden Versuch lässt sich die Endprobe nur eingeschränkt
nachbilden. Die folgende Tabelle zählt tatsächliche Bewegungen,
bei denen 1,5 ms nach Motorentladung, also 0,5 ms vor Rückmeldung,
die spätere Zielgruppe schon das 4er-Kriterium erfüllt. Es gibt hier
keine Subtraktion eines Gegenverlaufs.

| Abschnitt | Voraktivierung I | Voraktivierung II | Vorzeichenwechsel je benachbartes Bewegungspaar I / II |
| --- | --- | --- | --- |
| X zuerst | 235/698 | 240/625 | 569/680 und 474/607 |
| Y zuerst | 169/581 | 226/652 | 390/563 und 461/634 |
| X erneut | 572/705 | 502/589 | 553/687 und 349/571 |
| Y erneut | 374/524 | 371/508 | 287/507 und 313/493 |

Insgesamt waren das 1.350/2.508 und 1.339/2.374. Eingefroren waren
es 0/2.654 und 0/2.667. Die längsten gleichgerichteten Abschnitte
umfassten 27 und 28 Bewegungen. Die Folgen entstehen bei vorgegebenem
Achsenwechsel und intrinsischem Antrieb. Ob der Organismus diese
Voraktivierung für zielgerichtete Handlungswahl nutzen kann, bleibt
ungeprüft.

## Kurzfristige Gewöhnung und Kanalwechsel

Auf untrainierten Kopien werden acht gleiche Impulse 16 ms auseinander
gegeben. Vom gleichen Endzustand aus folgt die neunte Prüfung auf
einem von drei Wegen. Jede Angabe zählt unmittelbar feuernde adressierte
Zellen über 18 Sitzungen, vier Richtungen und 16 Zellen, insgesamt 1.152.

| Bedingung | Erneut nach 16 ms | Anderer Kanal nach 16 ms | Erneut nach 400 ms |
| --- | --- | --- | --- |
| Schwellenanhebung I | 737 | 1.069 | 1.108 |
| Ohne Anhebung I | 1.096 | 1.087 | 1.110 |
| Schwellenanhebung II | 645 | 1.100 | 1.078 |
| Ohne Anhebung II | 1.107 | 1.114 | 1.116 |

Die letzten vier Wiederholungen lagen im Mittel 30,6 und 31,9
Prozentpunkte unter den ersten vier. Die Einzelfolge schwankt stark.
Beispielsweise erreichten die fünfte und sechste Wiederholung in Serie II
1.143 und 439 Zellen. Alle drei geplanten Kontraste zu fehlender
Schwellenanhebung zeigten in beiden Serien die erwartete Richtung.
Dieser Befund gilt für kurzfristige Reizgewöhnung, Erholung und die
Antwort eines zuvor unbespielten Kanals. Er belegt weder einen
allgemeinen Neuheitsdetektor noch eine Lernverbesserung durch Gewöhnung.

## Explorative Obergrenzen

Nach Sichtung der Hauptdaten wurde ein [eigener Zusatzplan](BUDGET.md)
festgelegt. Alle 16 ms werden die ausgehenden oder eingehenden
Gewichtssummen je Zelle auf höchstens drei Startbeträge begrenzt.

| Variante | Gemeinsam, je 18 I / II | Endtreffer, je 72 I / II | Begrenzte Zellfenster I / II |
| --- | --- | --- | --- |
| Ohne Grenze | 12 / 6 | 48 / 41 | entfällt |
| Ausgehend | 11 / 10 | 47 / 44 | 9.338 / 14.149 |
| Eingehend | 12 / 9 | 48 / 46 | 9.444 / 12.683 |

Pro Serie und Variante wurden 1.128.960 Zellfenster geprüft. Bei
ausgehender Begrenzung betrug die gemeinsame Differenz zum ungekürzten
Verlauf −5,6 Punkte [−22,2 bis 0] und +22,2 Punkte [−16,7 bis 61,1].
Die zusätzliche Stabilisierungsschwelle wurde in keiner Serie erreicht.
Die Eingangsgrenze skaliert alle plastisch markierten Kontakte im
überlasteten Bündel. Darunter waren am Ende auch 3.157 / 4.269 veränderte
hemmende Kontakte, obwohl die Paarregel allein nur erregende verändert.
Dies erschwert die Interpretation als reinen Richtungsvergleich.

Die [kleine Zweigprüfung](BRANCHES.md) untersucht davon getrennt die
Schwellenlage und Konkurrenz zwischen zwei Zwischenzellen.

## Prüfen und wiederholen

Ab `NERVA_Modell/research` mit Rust, den lokal verfügbaren gesperrten
Cargo-Abhängigkeiten, Python und NumPy. Gemessen mit rustc 1.100.1,
Python 3.14.10 und NumPy 2.5.5 auf CPU.

```sh
python3 -m action_loop.audit
bash action_loop/verify.sh
cargo test --locked --offline --example local_branches
```

Der erste Befehl überprüft aus den gespeicherten Tabellen die
Einzelentscheidungen, Zeitverläufe und Schnittmengen. Der zweite baut
den Host, testet ihn und erzeugt in einem frischen temporären Ordner
sämtliche Rohdaten. Optional nimmt er einen eigenen leeren Zielordner.
Mit `WORKERS=2` kann die Standardzahl von fünf Prozessen reduziert werden.
Rohdaten verbleiben außerhalb des Repositories. Die Originaldaten liegen
im lokalen Labor unter `DebianEntwicklung/ActionLoop-01`.

Die 432 Hauptläufe und 72 separaten Zusatzläufe wurden vollständig mit
dem gemeinsamen Host wiederholt. Alle Ergebnis-Hashes und deterministischen
Tabellen stimmten überein. Die Hauptläufe benötigten zusammen 464,89 CPU-s
bei höchstens 37.468 KiB pro Kindprozess, die Zusatzläufe 75,50 CPU-s
bei höchstens 33.748 KiB. Insgesamt lagen 27 Bewegungen über alle
Hauptarme so spät, dass ihre Rückwirkung erst nach dem Sitzungsende
fällig war. Sie bleiben im Protokoll und die angekündigten Signale auf
den Diagnosekopien. Die Basisschleife hatte keine solchen Fälle.

Unter [results](results/) enthalten die Manifeste alle Jobs und
Quellprüfsummen. Die Commit-IDs bezeichnen die Ausgangsstände vor
Veröffentlichung. Der Schalter für die Zusatzmessung kam nach den
ursprünglichen Hauptläufen hinzu. `replay.json.gz` bezeichnet den
gemeinsamen Host des vollständigen Nachlaufs. In `sessions.csv.gz`
stehen Sitzungsdaten und SHA-256 des vollständigen nativen Ergebnisses,
in `probes.csv.gz` die Einzelversätze und Gruppenzahlen, in `actions.csv`
die binären Prüfverläufe und in `phases.csv.gz` Bewegungsfolgen,
Treffer und Nenner. `habituation.csv` enthält die Reizfolgen,
`effects.csv` gepaarte Unterschiede und Intervalle in Anteilen.
Die jeweiligen `budget-`-Dateien betreffen ausschließlich die Zusatzfrage.
Laufzeiten, RAM und Build-Metadaten dürfen beim Nachlauf variieren.
