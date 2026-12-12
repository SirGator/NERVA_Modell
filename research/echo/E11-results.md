# E11 · Wann gehen richtige Antworten auf neue Zeichenpaare verloren?

**Schon vor der ersten Korrektur.** Die 18 Schaltungen antworteten
anfangs auf 94 von 216 ungleichen Paaren mit c, f, n und s richtig.
Nachdem sie siebenmal ein einzelnes g mit folgender Leerstelle
gesehen hatten, beantworteten sie keines dieser Paare mehr richtig.
Die erste Vorführung im fehlerabhängigen Unterricht folgte erst im
neunten Fenster.

In der vorab festgelegten Hauptprüfung ergab die Übung mit
fehlerabhängiger Hilfe auf den neuen Zeichen **dieselben 504 Antworten**
wie die Übung ohne Hilfe. Alle Antworten lauteten a. Damit gelangen
alle 216 Einzelzeichen und keines der 288 Paare. Freies Handeln ohne
diese Übungsfolge erreichte ab demselben Ausgangszustand 360 Treffer.
Die bloße Wiederholung der Aufgaben genügte hier für den Verlust.

[Versuchsplan](E11.md) · [Lernpartner und Aufnahme](contrast.py) ·
[Prüfung der Aufnahme](contrast_audit.py) · [Nachlauf](contrast_score.py) ·
[Gepaarter Vergleich](contrast_compare.py) · [Motorwerte](contrast_witness.py) ·
[Zwischenrechnung](contrast_timing.py) · [Weitere Blindproben](contrast_checkpoints.py)

## Welche Information hatte der Lernpartner?

Alle Verläufe begannen in [E10 V64](E10-results.md), nach 200 Lernfenstern
ab Geburt. Zu diesem Zeitpunkt beherrschten alle Schaltungen beide
eigenen Tasten wieder. Die Übung mit g und l verwendete acht gleich
breite Anzeigen. In der folgenden Zeile steht ein Punkt für eine
Leerstelle.

`g·` · `gl` · `·l` · `lg` · `l·` · `gg` · `·g` · `ll`

Ein Einzelzeichen sollte a auslösen, zwei Zeichen d. Der regelbasierte
Lernpartner in A erhielt nur die Übungsaufgabe und die am Bildschirm
sichtbare erste Antwort. Bei einer falschen oder fehlenden Antwort
zeigte er in den nächsten fünf Fenstern jeweils dieselbe Aufgabe mit
angehängtem Beispiel. Andernfalls wiederholte er sie fünfmal ohne
Beispiel. Die siebte Wahl erfolgte wieder ohne Hilfe. Die Eingabezeile
wurde vor der eigenen Tastenausgabe gelöscht. Jede Entscheidung und
ihre sichtbare Folge blieben dem Netz überlassen.

Jede Prüfung umfasste 72 Anzeigen auf einer eingefrorenen Kopie ohne
Lernpartner. Keine Prüfung wurde fortgesetzt. Die vier Buchstaben
c, f, n und s kamen erstmals in diesen Prüfungen vor. Die älteren
Aufgaben mit h, j, r und t blieben getrennt. Das Labor übergab nur
reguläre Bildschirmbilder. Es gab keinen Zugriff des Lernpartners auf
Motorpotenziale, Zustände, Gewichte oder Testergebnisse.

## Vergleich nach 56 Lernfenstern

Jedes Zahlenpaar gibt die Treffer sofort und nach weiteren 64 freien
Fenstern an. Die Obergrenze steht im Spaltentitel. Die Zeile B enthält
nur die Ausgangswerte. Jede Schaltung sah dieselben Prüfaufgaben in der
für ihren Gast festgelegten Reihenfolge.

| Verlauf | Neue Zeichen / 504 | Frühere Zeichen / 504 | Übungen / 144 | Eigene Tasten / 36 | Geübte x / 54 |
|---|---:|---:|---:|---:|---:|
| B vor Unterricht | 358 | 268 | 86 | 36 | 54 |
| A nach Fehlern | 216 / 216 | 216 / 216 | 72 / 72 | 18 / 36 | 54 / 54 |
| D in jeder Gruppe | 216 / 216 | 216 / 216 | 72 / 72 | 18 / 36 | 50 / 54 |
| U ohne Vorführungen | 216 / 216 | 216 / 216 | 72 / 72 | 26 / 36 | 54 / 54 |
| F freie Erkundung | 360 / 363 | 269 / 271 | 86 / 86 | 36 / 36 | 54 / 52 |
| R um eine Gruppe verschoben | 216 / 216 | 216 / 216 | 72 / 72 | 18 / 36 | 54 / 54 |
| P um zwei Gruppen verschoben | 216 / 216 | 216 / 216 | 72 / 72 | 18 / 36 | 54 / 54 |

Beim Vergleich von A mit U gab es auf den neuen Aufgaben an beiden
Prüfmarken 18 Gleichstände und keinen Antwortwechsel. Dasselbe galt
für D, R und P im Vergleich zu A. Gegenüber B gewann A sechs
Einzelantworten und verlor 148. Gegenüber F waren es sechs gewonnene
und 150 verlorene Antworten, später sechs gewonnene und 153 verlorene.
In jeder der 18 Schaltungen erzielte F mehr Treffer als A.

Die Auswirkungen auf die eigenen Tasten unterschieden sich. Nach A
antworteten alle 18 Netze auf a und d jeweils mit a. Nach U blieben
acht Netze auf beiden Anzeigen richtig. Die 64 freien Fenster mit
sichtbarer eigener Tastenwirkung stellten die beiden Antworten in
allen Netzen wieder her. Der Verlust bei den neuen Zeichenpaaren blieb.

## Was leistet die höhere Neuronenzahl?

| Neuronen | B | F sofort | F später | A sofort | A später |
|---|---:|---:|---:|---:|---:|
| 5.252 | 108 | 108 | 109 | 72 | 72 |
| 17.540 | 116 | 118 | 120 | 72 | 72 |
| 33.924 | 134 | 134 | 134 | 72 | 72 |

Je Größe sind 168 Treffer auf den neuen Zeichen möglich. Der Vorteil
der größeren Schaltungen vor der Übung verschwand im Hauptvergleich.
Er galt auch vorher nur für diese Auswahl von Zeichen. Auf den
früheren Aufgaben mit h, j, r und t lagen die drei Ausgangswerte bei
82, 94 und 92. Pro Größe verwenden wir drei Verdrahtungen und zwei
Motorbelegungen. Gleich verdrahtete Schaltungen unterschiedlicher
Größe enthalten gemeinsame Zellen. Die Zahlen sind beschreibende
Vergleiche unter abhängigen Bedingungen.

## Welche Hilfe kam tatsächlich an?

In jeder der 18 A-Folgen war die erste Antwort auf jede Aufgabe a.
Der Partner zeigte daher in den vier Gruppen mit Paaren je fünf d
und in den übrigen Gruppen keine Hilfe. D zeigte zusätzlich 20 a
pro Schaltung. Die um eine Gruppe verschobene Folge R zeigte nur die
20 a. P verschob die Folge um zwei Gruppen. Weil sich das Muster aus
einer Gruppe ohne und einer Gruppe mit Hilfe wiederholte, stimmte P
in allen 18 Fällen mit A überein, einschließlich gespeicherter
Zustände und Impulsfolgen. P liefert hier keinen unabhängigen Kontrast.

Kein einziges der 360 in A vorgeführten d löste ein eigenes d aus.
Auch die abschließende unassistierte Wahl fiel bei allen 72
Paargruppen auf a. In den fünf Übungsvarianten einschließlich der
Wiederholung P gab es bei 5.040 Entscheidungen nur 18 eigene d.
Sie betrafen ein l mit führender Leerstelle in den Fenstern 16, 18
und 20 der Folgen A, U und P bei 16.384 Zusatzzellen und Verdrahtung
103 in beiden Belegungen. Dort wäre a richtig gewesen.

## Wann war die Änderung erstmals messbar?

Nachträglich berechneten wir für A, D und U die zu erwartenden
Antworten nach jedem Lernfenster. Dazu verwendeten wir die gemessenen
sensorischen Impulse der Prüfung B und die jeweilige Entwicklung der
Verbindungen. Die Rechnung berücksichtigt auch die Restaktivität aus
V64. An den tatsächlichen Prüfungen in B und nach 56 Fenstern stimmten
alle 10.368 geprüften Motorwerte bitgenau. Die Zwischenrechnung umfasste
213.840 mögliche Entscheidungen zwischen diesen Prüfungen.

Für A führten wir danach **zusätzliche Prüfungen mit dem unveränderten
Programm** nach Fenster 1, 7 und 10 aus. Jeder der 54 Nachläufe begann
erneut in V64 und wiederholte den zugehörigen Unterricht bis zum
ausgewählten Schritt. Sämtliche Entscheidungen und neuronalen
Protokolle dieser kurzen Folgen stimmten mit den ursprünglichen
Lernfenstern überein. Jeweils eine neue Prüfkopie sah dann die 72
archivierten Anzeigen. Alle 7.776 Motorwerte entsprachen der Rechnung.
Diese zusätzlichen Messungen fanden außerhalb der Gastaufnahme statt.

| Lernfenster in A | Neue Einzelzeichen / 216 | Gleiche Paare / 72 | Ungleiche Paare / 216 | Gesamt / 504 | Eigene Tasten / 36 |
|---|---:|---:|---:|---:|---:|
| 0, Ausgangswert | 210 | 54 | 94 | 358 | 36 |
| 1, erste eigene Wahl auf g mit Leerstelle | 210 | 52 | 78 | 340 | 36 |
| 7, Ende der ersten Gruppe | 212 | 0 | 0 | 212 | 36 |
| 10, nach dem zweiten Beispiel bei gl | 214 | 0 | 0 | 214 | 18 |
| 56, Ende des Unterrichts | 216 | 0 | 0 | 216 | 18 |
| 120, nach weiteren 64 freien Fenstern | 216 | 0 | 0 | 216 | 36 |

Die erste Aufgabe war beim ersten und letzten Versuch in allen
Schaltungen richtig. Ein Lernpartner, der ausschließlich diese beiden
Antworten sieht, bemerkt den Verlust auf anderen Aufgaben nicht.
Die nachträgliche Auswahl der Zwischenstände erlaubt keine Aussage
darüber, welche andere Reihenfolge den Verlust verhindern würde.

## Was geschah in den 360 Vorführungen von d?

Das Aufgabenbild erreichte die Sensoren bei 300 µs, das ergänzte
Beispiel bei 600 µs. Die Wahl fiel bei 620 µs. Beide Bilder lagen
innerhalb derselben Refraktärzeit. Bei gl waren zehn der 80 für die
zweite Änderung ausgewählten Sensorkanäle bereits beim Aufgabenbild
aktiv gewesen. Bei lg, gg und ll waren es 22, 20 und 16.

Wir zerlegten den Beitrag zum Motorwert d minus a nach den tatsächlichen
Ankunftszeiten. Die frühere Aktivität begünstigte in allen 360 Fällen
a. Die spätere begünstigte nur 36-mal d, jeweils beim ersten und zweiten
Beispiel für gl. Dann war der frühere Vorsprung für a mindestens
23,5-mal so groß wie der spätere Beitrag für d. In den übrigen 324
Fällen begünstigten beide Anteile a. Die Zerlegung folgt den Impulsen
der jeweiligen Entscheidung. Wie eine Entscheidung ohne Vorführung
ausgefallen wäre, lässt sich daraus allein nicht ableiten.

| Zusätzliche Zellen | Erste Wahl | Erstes Beispiel | Letztes Beispiel | Abschließende Wahl |
|---|---:|---:|---:|---:|
| 4.096 | −8,73 | −10,17 | −14,40 | −13,88 |
| 16.384 | −21,84 | −25,05 | −38,10 | −38,28 |
| 32.768 | −42,00 | −47,71 | −72,43 | −73,51 |

Die Werte sind Mittel über die 24 Paargruppen jeder Größe. Negative
Werte bedeuten einen Vorsprung für a. Die absoluten Potenziale hängen
von der Zahl der Eingänge ab. In allen 72 Gruppen nahm der Vorsprung
für a zwischen der ersten und letzten Wahl ohne Hilfe zu. Alle 2.016
Motorwerte der A-Übung wurden in der Rechenreihenfolge des Modells
bestätigt. Bei getrennter Summierung der 1.008 Paarwerte betrug der
größte absolute Rundungsrest weniger als 0,000053.

## Grenzen und Überprüfung

`NERVA_Math/research/validation/CheckEchoContrast.lean` beweist, wie sich
die Zahl der Beispiele unter R und P verteilt und wann die verschobenen
Pläne mit A übereinstimmen. Für die neuen 28 Aufgaben liefert eine
konstante Antwort höchstens 16 Treffer und die Cursorposition allein
höchstens 20. Schon in B übertrafen die beiden Gäste mit je 22 Treffern
diese Schranke. Ein Gegenbeispiel in Lean zeigt, dass selbst alle
70 bewerteten Anzeigen mit einer auf zwei Positionen begrenzten Regel
und einer Ausnahme für die eigene Taste d lösbar sind. Daraus folgt
keine allgemeine Fähigkeit zu zählen.

Die Gastaufnahmen 7811 und 7813 verwenden je 33.924 Zellen und
Verdrahtung 101 mit entgegengesetzter Motorbelegung. Ihre 1.168
Entscheidungen waren mit den entsprechenden Nachläufen identisch.
Der Gesamtvergleich enthält diese beiden Netze und 16 weitere.
Er umfasst 234 geprüfte Zustände, 16.848 Blindentscheidungen,
5.040 Übungsfenster und 7.920 freie Fenster. Geprüft wurden 59.616
Motorwerte und 16.740.549 Impulse, davon 12.456.621 in den zusätzlichen
Zellen. Die später hinzugefügten Zwischenprüfungen zählen separat.

Die beiden Filme je Gast liegen privat unter
`Messungen/Symbolerwerb/11/{7811-normal,7813-reverse}/cinema`. Sie zeigen
B, A, D, U und F bis zur unmittelbaren Prüfung. Die beiden verschobenen
Pläne und die späteren Prüfungen gehören zum Nachlauf.

| Gast | Full | Guide | Kamerabilder | Davon technisch wiederholt | Verworfene Zwischenbilder der Eingabe |
|---|---:|---:|---:|---:|---:|
| 7811 normal | 7:38 | 5:05 | 4.581 | 2 | 5 |
| 7813 umgekehrt | 7:40 | 5:07 | 4.602 | 1 | 3 |

Vor der Entscheidung ersetzte das Labor die acht noch unvollständigen
Eingabebilder durch neu ausgelesene, bestätigte Gastbilder. Für jede
der 44 erstmals gezeigten Anzeigen je Gast stimmten drei aufeinander
folgende Vollbilder überein. Die Kamera bestätigte pro Gast 528
Aufgabenbilder, 60 Vorführungen und 56 spontane Tastenwirkungen.
Die Zeitmarken der Kamera und die Modellzeit sind getrennt. Das
physische Ergebnis nach der Wahl zählt erst als Folge der Handlung.

## Nachrechnung

Die beiden Aufnahmen liefen mit Stand `1c4b6a8`. Das Programm
`09/echo-stop` aus `082c0cc` mit NERVA `e7d4a2e` blieb seit E9f
unverändert. Seine SHA-256-Prüfsumme lautet
`3458ad77b31bfb7d08362fb618615892120631cd64058ab4dc658195cff13341`.
Mit vollständigem privatem Archiv ab `NERVA_Modell/research` lassen
sich die gespeicherten Zustände und Vergleiche unabhängig prüfen.

```bash
set -euo pipefail
umask 077
LAB=$(realpath ../../Messungen/Symbolerwerb)
OUT=$(mktemp -d "$LAB/e11-check-XXXXXXXX")
for name in 7811-normal 7813-reverse; do
  python3 -m echo.contrast_audit "$LAB" "$name" > "$OUT/audit-${name:0:4}.json"
  cmp "$LAB/11/audit-${name:0:4}.json" "$OUT/audit-${name:0:4}.json"
done
python3 -m echo.contrast_compare "$LAB" "$LAB/11/scale" "$OUT/comparison.json" --jobs 4
python3 -m echo.contrast_timing "$LAB" > "$OUT/timing.json"
python3 -m echo.contrast_witness "$LAB" > "$OUT/witness.json"
for file in comparison timing witness; do
  cmp "$LAB/11/$file.json" "$OUT/$file.json"
done
python3 -m echo.contrast_checkpoints "$LAB" "$OUT/checkpoints" --jobs 4
cmp "$LAB/11/checkpoints/results.json" "$OUT/checkpoints/results.json"
```

Der vollständige Vergleich kann auch ab den früheren V64-Zuständen
mit den aufgezeichneten Vollbildern neu erzeugt werden.

```bash
python3 -m echo.contrast_score "$LAB" "$OUT/scale" --jobs 6
python3 -m echo.contrast_compare "$LAB" "$OUT/scale" "$OUT/repeat.json" --jobs 4
cmp "$LAB/11/comparison.json" "$OUT/repeat.json"
```

Für eine neue Gastaufnahme benötigt man einen [vorbereiteten
Gast](E8-run.md), die früheren Versuche bis E10 und einen freien
Zielpfad. Die Befehle für 7811 lauten

```bash
python3 -m echo.contrast ../../VM/debian13/grounding-lab "$LAB" 7811-normal
python3 -m echo.cinema_contrast "$LAB/11/7811-normal"
```
