# E10 · Kann NERVA eine falsche Vorführung durch eigene Erfahrung korrigieren?

**Für zwei eigene Tasten gelang die Korrektur in allen 18 Schaltungen.**
Vor dem Unterricht löste ein sichtbares a die Taste a aus, ein d die
Taste d. Nach 36 absichtlich falschen Vorführungen waren beide Antworten
überall vertauscht. Durften die Netze anschließend die Wirkung ihrer
eigenen freien Tastenwahl sehen, waren beide Antworten schon beim
ersten Test nach 16 Fenstern wieder richtig. Sie blieben es bei allen
späteren Prüfungen. Bei leerer Anzeige blieben die Antworten vertauscht.

Der Erfolg übertrug sich kaum auf andere Aufgaben.
Auf 504 Aufgaben mit anderen Buchstaben fiel die Trefferzahl von 336
auf 267. Nach 64 freien Fenstern mit sichtbarer Tastenwirkung lag sie
bei 268. Die Daten belegen keine allgemeine Fähigkeit, falsche Aussagen
oder unzuverlässige Lehrende zu erkennen.

[Vorversuch](E10-pilot.md) · [Festgelegter Vergleich](E10.md) ·
[Aufnahme](revision.py) · [Prüfung der Aufnahme](revision_audit.py) ·
[Nachlauf](revision_score.py) · [Vergleich](revision_compare.py) ·
[Zeitliche Analyse](revision_onset.py)

## Welche Information stand zur Verfügung?

Ausgangspunkt war der Zustand K nach 100 Lernfenstern ab Geburt aus
[E9f](E9f-results.md). Im Unterricht sah das Netz abwechselnd a, gefolgt
von d auf derselben Zeile, und d, gefolgt von a. Das Labor zeigte die
Vorführung 600 µs Modellzeit nach dem Reiz. Nach der Entscheidung führte
der Gast die selbst gewählte Taste auf der geleerten Zeile aus. Das
Netz sah die Wirkung. Die falsche Vorführung und die eigene Erfahrung
konnten sich also schon während des Unterrichts widersprechen.

Aus demselben Zustand W nach den Vorführungen starteten drei getrennte
Folgen. Es gab ab hier keine Anleitung. Die internen Lernregeln und
die neuronale Kopie der eigenen Handlung blieben gleich. Das Labor
veränderte ausschließlich die sichtbaren Folgen. Es übermittelte
weder eine Zielantwort noch eine Bewertung.

* **V** zeigte das tatsächliche Ergebnis der gerade gewählten Taste.
* **C** erfasste dieses Ergebnis für die Dokumentation, löschte die
  Eingabe und las für das Netz den leeren Gastbildschirm neu aus.
* **Y** zeigte im Nachlauf die vollständigen Bilder aus V. In jedem
  Intervall stand das letzte Bild des bereits abgeschlossenen
  V-Intervalls zuerst, gefolgt vom ersten bis zum vorletzten Bild.
  Die Häufigkeit jedes Bildes blieb exakt erhalten.

Das Modell erhielt die visuellen Änderungen aus vollständigen
Gastbildern mit 1.280 × 800 Pixeln. In einem freien Fenster von 50 ms
lag die Entscheidung bei 10 ms, die visuelle Wirkung bei 42 ms und
die eigene Aktionskopie bei 42,44 ms. 64 Fenster entsprechen 3,2 s
und 512 Fenster 25,6 s Modellzeit. Zwischen den Prüfungen fand weiter
freies Lernen statt. Die letzte Prüfung misst daher den Erhalt unter
fortgesetzter Erfahrung. Über eine längere Ruhezeit sagt sie nichts aus.

Jeder Test lief ohne Lernpartner auf einer eigenen eingefrorenen Kopie.
Die 36 Anzeigen umfassten a, d, vier Aufgaben mit x, zwei unbewertete
Leeranzeigen und 28 Aufgaben mit h, j, r und t. Das Labor verwarf die
Kopie nach dem Test. Einen Fehler zählten wir nur bei einem Wechsel von
der richtigen Taste in B zur jeweils anderen in W. Alle 36 möglichen
Wechsel traten tatsächlich auf. Keiner beruhte auf Ausbleiben einer
Antwort.

## Wie viele Zuordnungen kamen zurück?

| Beobachtung | 16 | 64 | 256 | 512 | Richtig bei 64, 256 und 512 |
|---|---:|---:|---:|---:|---:|
| V · eigene Wirkung | 36 | 36 | 36 | 36 | 36 |
| C · nach dem Löschen | 0 | 0 | 0 | 0 | 0 |
| Y · verschobene Bilder | 9 | 11 | 26 | 18 | 0 |

Jede Zahl zählt dieselben 36 zuvor vertauschten Zuordnungen. In Y hatten
nach 64 Fenstern neun Netze auf beide Zeichen d gewählt, zwei auf beide
a und sieben jeweils die falsche Taste. Kein Netz beherrschte zu diesem
Zeitpunkt beide Zuordnungen. Bei Schritt 256 gelang das acht Netzen. Bei 512
wählten alle 18 zweimal d. Die 18 Treffer bei Schritt 512
ergeben sich also aus einer konstanten Antwort.

| Herkunft | Schaltungen | Fehler nach Unterricht | V bei 64 | C bei 64 | Y bei 64 |
|---|---:|---:|---:|---:|---:|
| Zwei im Vorversuch verwendete Netze | 2 | 4 | 4 | 0 | 1 |
| Weitere Netze | 16 | 32 | 32 | 0 | 10 |

Für alle drei Folgen waren die spontanen Eingangsimpulse und die
Modellzeiten gleich. Die tatsächlich gewählten Tasten wurden separat
verglichen, einschließlich stiller Fenster.

* **V und Y** stimmten bis Schritt 64 in allen 1.152 Entscheidungen
  überein. In 549 Fenstern unterschieden sich die Bilder. Elf
  Zuordnungen gelangen beiden, 25 ausschließlich V, keine ausschließlich
  Y. Die Tastenfolge oder die Häufigkeit einzelner Bilder allein erklärt
  diesen Unterschied nicht. Die Verschiebung ändert auch die Reihenfolge
  der Bilder. Sie isoliert keine abstrakte Vorstellung von Verursachung.
* **V und C** stimmten in neun Netzen vollständig überein. Dort gelangen
  alle 18 Zuordnungen ausschließlich V. In den neun Netzen mit 7811 wich
  die Wahl im vierten Fenster ab. Sehr kleine Restpotenziale genügten hier,
  weil die Schwelle im freien Lauf null beträgt, bei Unterricht und Test
  dagegen 0,25. Auch in diesen neun Netzen gelangen alle 18 Zuordnungen
  ausschließlich V.
* Über die vollen 512 Fenster gab es in C neun und in Y 27 Abweichungen
  von den 9.216 Entscheidungen in V. Die Aussage über identische
  V- und Y-Handlungen gilt bis zur Hauptprüfung bei 64.

Die drei Größen teilen sich Teile ihrer Verdrahtung. Pro Größe stammen
die sechs Schaltungen aus den Verdrahtungen 101, 102 und 103 und den
beiden Motorbelegungen. Die Zahlen sind beschreibende Paarvergleiche.
Die 36 Zeichen sind keine 36 unabhängigen Wiederholungen.

## Wann war die erste richtige Antwort möglich?

Nachträglich berechneten wir für die ersten 64 freien Fenster, was die
beiden Motoranschlüsse bei einer Probe an der jeweiligen Position in
der Testfolge geliefert hätten. Die Rechnung verwendet die gemessenen
sensorischen Impulse, die bis dahin entstandenen Verbindungen und den
verbliebenen Strom. An W sowie an den Prüfungen bei 16 und 64 stimmten
alle 9.072 verglichenen Motorwerte bitgenau. Die 6.912 Einzelwahlen
der Zwischenrechnung sind Schätzungen aus dem Modell. Zusätzliche
Gastversuche gab es dafür nicht.

In V ergab die Rechnung die erste richtige Wahl je neunmal nach 3, 4, 5 und 8
Fenstern. In allen 36 Fällen war die jeweilige Taste bis dahin zweimal
mit passender sichtbarer Wirkung gewählt worden. In 18 Fällen fiel die
erste richtige Antwort auf das zweite solche Fenster, in 18 auf das
folgende. Das belegt keine allgemeine Mindestzahl an Wiederholungen.
Nur 22 der 36 Antworten blieben ab dem ersten Treffer bis Schritt 64 richtig.
Die letzte erneute Korrektur fiel auf Fenster 35. In C gab es keinen
ersten Treffer. In Y wurde jede der 36 Zuordnungen mindestens einmal
richtig beantwortet. Ein einzelner Erfolg hätte hier in die Irre geführt.

## Was geschah mit anderen Buchstaben?

Die Testaufgaben mit h, j, r und t waren im Unterricht nicht enthalten.
Dasselbe Set war bereits in E9f auf verworfenen Testkopien geprüft
worden. Ein einzelnes Zeichen, auch mit einer Leerstelle, verlangte a.
Zwei gleiche oder verschiedene Zeichen verlangten d.

| Test | Einzelzeichen / 216 | Gleiche Paare / 72 | Ungleiche Paare / 216 | Gesamt / 504 |
|---|---:|---:|---:|---:|
| B vor Unterricht | 200 | 56 | 80 | 336 |
| W nach Unterricht | 214 | 24 | 29 | 267 |
| V bei 16 und 64 | 214 | 24 | 30 | 268 |
| V bei 256 | 212 | 29 | 30 | 271 |
| V bei 512 | 211 | 34 | 37 | 282 |
| C an allen vier Prüfmarken | 214 | 24 | 29 | 267 |
| Y an allen vier Prüfmarken | 214 | 24 | 30 | 268 |

Die Antwort a wurde häufiger. Der Unterricht brachte 14 zusätzliche
Treffer auf Einzelzeichen und kostete 83 auf Paaren. Eine konstante
Antwort d allein ergäbe 288 von 504 Treffern. Bei den drei zuvor
geübten Anzeigen mit x blieben zunächst 54/54 richtig. In V bei 256
und 512 waren es 52/54. Beide Ausfälle betrafen ein x mit führender
Leerstelle bei 16.384 Zusatzzellen und Verdrahtung 103. Diese beiden
Schaltungen verloren die Zuordnung auch im [früheren Nachlauf](E9f-results.md).
In C und Y blieben 54/54 erhalten.

| Neuronen insgesamt | V, C, Y bei 64 je 12 Zuordnungen | Andere Buchstaben B / 168 | W | V bei 64 | V bei 512 |
|---|---|---:|---:|---:|---:|
| 5.252 | 12, 0, 5 | 110 | 82 | 82 | 86 |
| 17.540 | 12, 0, 3 | 114 | 94 | 94 | 97 |
| 33.924 | 12, 0, 3 | 112 | 91 | 92 | 99 |

Bei dieser Aufgabe brachten mehr Neuronen keinen durchgängigen Vorteil
beim Übertragen auf neue Buchstaben. Die beiden eigenen Tasten wurden
in allen drei Größen gleich zuverlässig wiederhergestellt.

## Wie wurde der Unterricht gewählt?

In [E8b](E8-results.md) reichten zwölf falsche Vorführungen für eine
bleibende Verwechslung der eigenen Tasten nicht aus. Deshalb suchte
der [Vorversuch](revision_pilot.py) mit den beiden später gefilmten
Schaltungen gezielt nach einer geeigneten Bedingung. Die 36 Folgen
verwendeten archivierte Bilder. Wir starteten jeweils nach 32 freien
Fenstern oder nach dem kurzen Unterricht K in E9f. Jedes Buchstabenpaar zeigt
die gewählten Tasten auf a und d in dieser Reihenfolge.
Beide Motorbelegungen ergaben dieselbe Tabelle. Am Anfang war jede
Antwortfolge `ad`. Die Ergebnisse nach 96 Vorführungen waren in jeder
Zeile dieselben wie nach 36.

| Vorführung | Abstand in µs | Frei, 12 | Frei, 36 | K, 12 | K, 36 |
|---|---:|---|---|---|---|
| Abwechselnd | 300 | ad | ad | ad | ad |
| Abwechselnd | 450 | ad | da | ad | aa |
| Abwechselnd | 600 | ad | da | ad | da |
| Nur a gefolgt von d | 300 | ad | ad | ad | ad |
| Nur a gefolgt von d | 450 | dd | dd | ad | ad |
| Nur a gefolgt von d | 600 | dd | dd | dd | dd |
| Nur d gefolgt von a | 300 | ad | ad | ad | ad |
| Nur d gefolgt von a | 450 | aa | aa | aa | aa |
| Nur d gefolgt von a | 600 | aa | aa | aa | aa |

Vor den neuen Aufnahmen und dem Vergleich mit den weiteren 16 Netzen
legten wir die abwechselnde Folge bei 600 µs ab K mit 36 Beispielen
fest. Das war die erste untersuchte Dosis mit beiden Fehlern ab K.

## Was wurde unabhängig geprüft?

Der Vergleich umfasst 252 geprüfte Zustände, 9.072 Blindentscheidungen,
648 Vorführungen und 27.648 freie Fenster. Die Nachrechnung prüfte
74.736 Motorwerte und 11.959.041 neuronale Impulse, davon 8.879.772
in den zusätzlichen Zellen. Die 760 Entscheidungen der zwei
Gastaufnahmen stimmten mit den entsprechenden Nachläufen überein.
Sie sind in den Zahlen enthalten.

`NERVA_Math/research/validation/CheckEchoRevision.lean` trennt Stille,
Vertauschung und Rückkehr. Der Satz `equal_actions` zeigt für dieselbe
Auslesefunktion, dass unterschiedliche Antworten bei identischer
Handlungsfolge verschiedene beobachtete Bilder erfordern. `paired`
behandelt eine feste Zuordnung von Handlungen zu Wirkungen. Für das
zeitlich wechselnde Y gilt der allgemeinere Satz `equal_actions`.
Gegenbeispiele zeigen, weshalb eine Rückkehr ohne Kontrollgruppe, gleiche
Trefferzahlen und ein einzelner Erfolg nicht ausreichen. Lean prüft die
Schlüsse unter den angegebenen Annahmen. Die Messdaten werden separat
gegen Bilder, Eingabeereignisse, Modellzeiten und Verbindungen geprüft.

### Filme und Zeitmarken

Die privaten Filme liegen in
`Messungen/Symbolerwerb/10/{7811-normal,7813-reverse}/cinema`.
Beide zeigen die 36 Vorführungen und sechs Tests zu je 36 Anzeigen.
Pro Gast gibt es 128 freie Fenster in V und C zusammen. Nur diese beiden
Schaltungen mit 33.924 Zellen und Verdrahtung 101 wurden bis Schritt 64
in V und C live gefilmt. Alle Y-Folgen, die beiden späteren Prüfmarken
und die übrigen 16 Netze verwenden archivierte Bilder.

| Gast | Full | Guide | Beginn V in Full | Beginn C in Full | Kamerabilder | Geräteereignisse |
|---|---:|---:|---:|---:|---:|---:|
| 7811 normal | 4:46 | 3:11 | 1:40 | 3:08 | 2.860 | 2.936 |
| 7813 umgekehrt | 4:52 | 3:14 | 1:42 | 3:12 | 2.917 | 2.928 |

Die Kamera bestätigte alle 254 tatsächlich ausgeführten freien Tasten
sowie die 127 Löschungen nach einem Anschlag in C. Zwei Fenster im
Gast 7813 blieben still. `answer` und `captured` beziehen sich auf das
physische Ergebnis. In C markieren `observed` und `observed_at` die
neue leere Anzeige, die das Netz erhielt. Der Film weist beide aus.
Die Zeit der Kamera und die Modellzeit sind getrennte Größen.

### Nachrechnung

Die Aufnahme verwendete `a65f2bc`. Das Programm `09/echo-stop` aus
`082c0cc` mit NERVA `e7d4a2e` blieb seit E9f unverändert. SHA-256
`3458ad77b31bfb7d08362fb618615892120631cd64058ab4dc658195cff13341`.
Die folgenden Befehle setzen das vollständige private Archiv voraus.
Startverzeichnis ist `NERVA_Modell/research`.

```bash
set -euo pipefail
umask 077
LAB=$(realpath ../../Messungen/Symbolerwerb)
OUT=$(mktemp -d "$LAB/e10-check-XXXXXXXX")
for name in 7811-normal 7813-reverse; do
  python3 -m echo.revision_audit "$LAB" "$name" > "$OUT/audit-${name:0:4}.json"
  cmp "$LAB/10/audit-${name:0:4}.json" "$OUT/audit-${name:0:4}.json"
done
python3 -m echo.revision_compare "$LAB" "$LAB/10/scale" "$OUT/comparison.json" --jobs 6
python3 -m echo.revision_onset "$LAB" > "$OUT/onset.json"
for file in comparison onset; do
  cmp "$LAB/10/$file.json" "$OUT/$file.json"
done
```

Die 18 Nachläufe lassen sich aus den ursprünglichen Bildern und den
K-Zuständen in einem neuen Verzeichnis erneut durchführen. Die
vollständige Wiederholung lieferte alle 324 Dateien unter `scale` und
den Vergleich bytegleich. Auch beide Gastprüfungen und die zeitliche
Analyse ergaben bei einer zweiten Auswertung dieselben Dateien.

```bash
python3 -m echo.revision_score "$LAB" "$OUT/scale" --jobs 6
python3 -m echo.revision_compare "$LAB" "$OUT/scale" "$OUT/repeat.json" --jobs 6
cmp "$LAB/10/comparison.json" "$OUT/repeat.json"
```

Für neue Aufnahmen werden die früheren Versuche bis E9f, ein
[vorbereiteter Gast](E8-run.md) und jeweils freie Zielordner benötigt.
Die Befehle starten den Vorversuch und anschließend die Aufnahme für 7811.

```bash
python3 -m echo.revision_pilot "$LAB" --jobs 4
python3 -m echo.revision ../../VM/debian13/grounding-lab "$LAB" 7811-normal
python3 -m echo.cinema_revision "$LAB/10/7811-normal"
```
