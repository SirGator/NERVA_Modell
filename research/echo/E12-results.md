# E12 · Helfen wechselnde Übungen beim Transfer?

**Kein einziges Zeichenpaar mit einer Lücke wurde richtig beantwortet.**
Die 18 Schaltungen erkannten vor dem Unterricht 148 von 288 direkt
benachbarten Paaren. Stand zwischen denselben Buchstaben ein Leerzeichen,
wählten alle a. Die richtige Taste wäre d gewesen. Auch nach den Übungen
und nach 64 weiteren freien Fenstern blieben es in jeder Bedingung
0 von 288. Die Leerstelle verschiebt zugleich den zweiten Buchstaben
und die Schreibmarke. Welche dieser Änderungen entscheidend ist,
bleibt offen.

Im [vorab festgelegten Hauptvergleich](E12.md) lösten die Schaltungen
mit wechselnden Aufgaben I **204 von 504** neuen Anzeigen, mit
zusammenhängenden Wiederholungen A **216 von 504**. Alle Treffer
entfielen auf Einzelzeichen. Bei 16 Schaltungen stimmte jede Wahl
überein. In zwei Schaltungen gingen je sechs richtige Antworten
verloren. Es gab keinen Gewinn. Dieselbe Differenz blieb nach den
freien Fenstern bestehen.

[Unterricht](weave.py) · [Prüfung der Aufnahme](weave_audit.py) ·
[Nachlauf](weave_score.py) · [Vergleich](weave_compare.py) ·
[Filme](cinema_weave.py)

## Was durfte der Partner sehen und ändern?

Alle Verläufe begannen in [E10 V64](E10-results.md), nach 200 Fenstern
ab Geburt. Der Partner kannte die jeweilige Übung und die am Bildschirm
sichtbare Antwort. Er konnte die nächste Übung wählen und im Unterricht
ein Beispiel anhängen. An das Netz gelangten ausschließlich reguläre
Bildschirmbilder. Es wählte selbst eine Taste und sah deren Wirkung
auf der geleerten Zeile. Der Partner erhielt weder neuronale Messungen
noch Ergebnisse der Blindprüfungen.

Jede der acht Übungen mit g und l kam siebenmal vor. Ein Buchstabe
sollte a auslösen, zwei Buchstaben d. Ein Punkt steht hier und in den
Tabellen für eine eingegebene Leerstelle.

`g·` · `gl` · `·l` · `lg` · `l·` · `gg` · `·g` · `ll`

* A wiederholt wie in [E11](E11-results.md) jede Aufgabe siebenmal am Stück.
* I zeigt die acht Aufgaben in sieben Runden in der angegebenen Reihenfolge.
* J kehrt die Reihenfolge jeder Runde um.
* H beginnt und endet wie J. In den fünf mittleren Runden wählt der
  Lernpartner unter den übrigen Aufgaben der Runde jeweils diejenige,
  bei der er die insgesamt seltenere Taste am ehesten erwartet.
* N verwendet J ohne Beispiele. F lässt das Netz gleich lange frei handeln.

In A, I, J und H löste nur eine falsche oder ausbleibende erste
Antwort auf die jeweilige Aufgabe fünf sichtbare Vorführungen aus.
Der siebte Versuch war wieder selbstständig. In H schätzte ein
statistischer Lernpartner die Antwortanteile pro Aufgabe aus den
bisherigen Antworten einschließlich Stille. Er addierte eins pro
Möglichkeit und verglich die Anteile als exakte Brüche. Bei gleichen
Anteilen galt die Reihenfolge von J. Das Verfahren prüft eine
Anpassung an das beobachtete Verhalten. Freier Dialog und das
Verständnis sprachlicher Korrekturen bleiben offen.

## Unabhängige Prüfung und spätere Erinnerung

Jede Prüfung bestand aus 72 Anzeigen auf einer eingefrorenen Kopie
ohne Partner. Danach wurde die Kopie verworfen. Die beiden Sätze
mit c, f, n und s enthalten jeweils zwölf Einzelzeichen und 16 Paare.
In den 28 neuen Anzeigen steht der Cursor immer hinter drei Spalten.
Eine Einzelanzeige belegt eine beliebige Spalte, ein Paar beide
Randspalten. In den 28 früheren Anzeigen aus E11 sind Paare bündig.
Die früheren Ergebnisse waren uns bei der Planung bekannt.

Die Tabelle zeigt Treffer nach 56 Lernfenstern und nach weiteren 64
freien Fenstern. B bezeichnet den gemeinsamen Ausgangszustand.
Die Spalte x umfasst `x·`, `·x` und `xx`. Das einzelne unaufgefüllte
x gelang durchweg allen 18 Schaltungen. Zwei Leeranzeigen blieben
unbewertet. Es gab in den Blindprüfungen keine ausbleibende Antwort.

| Verlauf | Drei Spalten / 504 | E11 / 504 | Übungen / 144 | Eigene Tasten / 36 | x / 54 |
|---|---:|---:|---:|---:|---:|
| B vor Unterricht | 216 | 358 | 86 | 36 | 54 |
| A Wiederholungen | 216 / 216 | 216 / 216 | 72 / 72 | 18 / 36 | 54 / 54 |
| I wechselnd | 204 / 204 | 218 / 218 | 72 / 72 | 16 / 36 | 52 / 52 |
| J umgekehrt | 200 / 200 | 220 / 220 | 72 / 72 | 16 / 36 | 52 / 52 |
| H adaptiv | 200 / 200 | 220 / 220 | 72 / 72 | 16 / 36 | 52 / 52 |
| N ohne Beispiele | 200 / 202 | 220 / 222 | 72 / 72 | 26 / 36 | 52 / 52 |
| F frei | 216 / 216 | 360 / 363 | 86 / 86 | 36 / 36 | 54 / 52 |

J und N führten während der 56 Übungen zu denselben Tastenfolgen.
Unmittelbar danach unterschieden sich zehn Antworten auf die eigenen
Tasten zugunsten von N. An beiden Prüfmarken gab es zwischen H und J
keine einzige abweichende Wahl auf den 72 Anzeigen. Die freie Phase
stellte die Antworten auf die beiden eigenen Tasten in allen Netzen
wieder her. Bei den neuen Dreispaltenaufgaben gewann nur N zwei
Einzelantworten zurück, beide auf `··n`. Die 64 Fenster prüfen kurze
Behaltenszeiten mit eigenem Handeln. Ein Langzeitgedächtnis ist damit
nicht belegt.

## Wann hat der Partner tatsächlich etwas verändert?

| Verlauf | Erste Wahl richtig / 144 | Letzte Wahl richtig / 144 | Beispiele | Wahl wie vorgeführt | a / d im Unterricht |
|---|---:|---:|---:|---:|---:|
| A | 72 | 72 | 360 | 0 | 1.002 / 6 |
| I | 74 | 72 | 350 | 0 | 954 / 54 |
| J | 84 | 72 | 300 | 0 | 940 / 68 |
| H | 84 | 72 | 300 | 0 | 940 / 68 |
| N | 84 | 72 | 0 | — | 940 / 68 |

Keine anfangs falsche Zuordnung war beim letzten Versuch richtig.
Der Partner zeigte Beispiele gerade bei Aufgaben, an denen das
Netz bereits gescheitert war. Aus den null Übereinstimmungen allein
folgt deshalb keine schädliche Wirkung der Vorführung. Auch I und A
unterscheiden sich in der Zahl der Beispiele. H und J haben pro
Aufgabe dieselben Beispiele und dieselbe erste Runde.

In 16 von 18 Schaltungen ergab die adaptive Auswahl dieselbe
Reihenfolge wie J. Dort stimmten auch die vollständigen Verläufe
und Endzustände überein. Nur bei 16.384 Zusatzzellen und Verdrahtung
103 änderte H in beiden Motorbelegungen jeweils 20 der 40 mittleren
Positionen. In jeder dieser fünf Runden wurde aus `ddaaddaa` die
Folge `dadadada`. In beiden Fällen waren genau vier von acht
Antworten richtig. Die Gleichverteilung der Tasten sagt hier wenig
über die Zuordnung zur Aufgabe aus.

## Neuronenzahl und räumliche Anordnung

Je Größe gibt es drei Verdrahtungen und zwei Motorbelegungen.
Die Tabelle zeigt die unmittelbaren Treffer von jeweils 168 möglichen.
Die Schaltungen enthalten 1.156 Grundzellen und 4.096, 16.384 oder
32.768 Zusatzzellen. Die größeren Felder erweitern die kleineren.
Die beiden Belegungen verwenden jeweils dieselbe Verdrahtung.
Die 18 Vergleiche sind daher voneinander abhängig.

| Neuronen | Drei Spalten B | I | J und H | E11 B | E11 I | E11 J und H | E11 F |
|---|---:|---:|---:|---:|---:|---:|---:|
| 5.252 | 72 | 72 | 72 | 108 | 72 | 72 | 108 |
| 17.540 | 72 | 60 | 56 | 116 | 74 | 76 | 118 |
| 33.924 | 72 | 72 | 72 | 134 | 72 | 72 | 134 |

Auf den kompakten Anzeigen stieg die Ausgangsleistung mit der Größe.
Auf den neuen Anzeigen wählte jedes Netz zunächst immer a. Das löst
12 von 28 Aufgaben. Stets d würde 16 lösen. Keine untersuchte Größe
lieferte hier einen Vorteil beim Übertragen der Paarantwort.

## Nachträgliche Untersuchungen

### Was ändert schon ein Lernfenster?

Für [diese zusätzlichen Blindproben](weave_first.py) startete das
Originalprogramm je Schaltung neunmal neu von V64. Es erhielt eine
der acht Aufgaben ohne Vorführung oder durfte ein Fenster frei
handeln. Dann folgte jeweils ein eingefrorener Test auf 72 Anzeigen.
Alle Aufgaben waren vorgegeben. Keine Antwort aus dem Test bestimmte
den Unterricht. Die Nachläufe verwenden die archivierten Vollbilder.
Es sind keine neuen Gastaufnahmen.

| Erstes Fenster | Eigene Wahl a / d | E11 richtig / 504 | Veränderte E11-Antworten gegenüber frei |
|---|---:|---:|---:|
| Frei | 9 / 9 | 358 | 0 |
| `g·` | 18 / 0 | 340 | 18 |
| `gl` | 18 / 0 | 332 | 26 |
| `·l` | 18 / 0 | 346 | 12 |
| `lg` | 16 / 2 | 348 | 10 |
| `l·` | 18 / 0 | 336 | 22 |
| `gg` | 18 / 0 | 340 | 18 |
| `·g` | 16 / 2 | 353 | 7 |
| `ll` | 4 / 14 | 346 | 12 |

Alle veränderten Antworten auf die früheren Aufgaben waren Verluste.
Auch nach der meist richtig beantworteten Startaufgabe ll gingen
zwölf Treffer verloren. Auf den Dreispaltenaufgaben änderte sich
in keiner dieser neun Bedingungen eine Antwort gegenüber B.
Die Rechnung umfasst 144 Übungsfenster, 18 freie Fenster, 11.664
Blindentscheidungen und 23.652 geprüfte Motorwerte. Der Zustand nach
`g·` stimmte in allen Schaltungen mit dem ersten Zwischenstand
aus E11 überein.

### Woher kommt der Unterschied zwischen benachbarten und getrennten Paaren?

Die [Auswertung der räumlichen Anordnung](weave_position.py)
rekonstruiert alle 5.184 Motorwerte aus B und J. Bei jeder der 18
Schaltungen hatten die 56 Anzeigen mit c, f, n und s jeweils 56
verschiedene Impulsmuster an den Sensoren und im Zusatzfeld.
Die unterscheidbaren Muster führten häufig zur gleichen Taste.

Bei den 148 anfangs richtigen Paaren sank der mittlere Vorsprung
von d gegenüber a beim Wechsel von der kompakten zur getrennten
Anordnung von +1,236 auf −2,745. In allen 148 Vergleichen trugen
sowohl direkte Sensorverbindungen als auch Zusatzzellen dazu bei.
Im Mittel entfielen −1,051 auf die Sensoren und −2,930 auf die
Zusatzzellen.

Von 80 aktiven Sensoren blieben beim Wechsel zur getrennten Anzeige
jeweils 10 bis 17 dieselben. Dagegen feuerten 68 bis 74 der 80
Sensoren des getrennten Paars auch bei mindestens einem seiner
einzeln gezeigten Randzeichen. Die Impulse, die mit diesen
Einzelanzeigen übereinstimmten, sprachen zusammen in 288 von 288
Fällen für a. Die übrigen Impulse sprachen in 286 Fällen ebenfalls
für a.

Von B zu J blieben die eingehenden Impulse derselben Anzeige vor
der Entscheidung gleich. Bei allen 288 getrennten Paaren wuchs der
Vorsprung von a, im Mittel um 14,666. Davon entfielen 10,728 auf
die Zusatzzellen und 3,938 auf die Sensoren. Bei benachbarten Paaren
wechselten 142 Antworten von d zu a und sechs von a zu d.
Die Zerlegung ordnet Summanden der gemessenen Motorwerte zu.
Es wurden keine Zellen entfernt oder von außen aktiviert.

### Wann kippt die Wahl auf ein einzelnes n?

Die [zeitliche Zuordnung](weave_witness.py) betrachtet nachträglich
die beiden auffälligen Schaltungen mit 17.540 Zellen. Die gespeicherten
2.592 Motorwerte der Anfangs- und Endprüfungen stimmen bitgenau mit
der Rechnung überein. Für die Zwischenzeit wurden die Eingangsimpulse
aus B mit den jeweils erreichten Verbindungen verrechnet. Die
Zwischenwerte sind Projektionen, keine zusätzlichen Blindversuche.

In J, H und N geht der Vorsprung von a bei `·n·` nach dem fünften
Lernfenster von rund +0,306 auf −0,220 zurück. Das erste Beispiel
in J und H folgt erst im zehnten Fenster. Im zweiten Fenster
hatte das Netz auf `·g` irrtümlich mit d geantwortet. Acht Sensoren
und drei Zusatzzellen feuerten sowohl dort als auch bei `lg` im
fünften Fenster. Die 22 dann verbuchten Verbindungsänderungen an
diesen Zellen erklären in beiden Belegungen rund 93 Prozent des
Rückgangs. In I tritt der erste rechnerische Verlust auf `·n·` erst
im 27. Fenster auf.

Am gemessenen Ende verlieren beide Schaltungen in I alle vier
mittleren Einzelzeichen und rechts c und f. In J, H und N verlieren
sie zusätzlich rechts n und s. Der letzte Unterschied geht mit
einer abweichenden ersten Antwort auf `·l` einher. Die Zerlegung
allein zeigt nicht, wie eine andere erzwungene Antwort gewirkt hätte.

## Lean und Grenzen der Prüfung

`NERVA_Math/research/validation/CheckEchoWeave.lean` prüft die
sieben Besuche, die gleiche Zahl an Vorführungen pro Aufgabe bei
gleicher erster Runde und die Auswahl des Partners. Die noch offenen
Aufgaben haben in jeder Runde gleich viele frühere Besuche. Deshalb
führt der Vergleich der geglätteten Anteile zur gleichen Reihenfolge
wie der Vergleich der absoluten Anzahlen der gesuchten Taste.

Weitere Sätze betreffen den Testaufbau. Wer nur den Cursor auswertet,
kann höchstens 16 der 28 neuen Anzeigen lösen. Allein die Information,
ob eine feste Randspalte belegt ist, reicht für bis zu 24 Treffer,
die mittlere Spalte für 20. Schon die Regel „mindestens zwei Spalten
und beide Ränder belegt“ löst beide Sätze vollständig, scheitert aber
an `cf·` im Vergleich zu `c·f`. Ein Folgetest sollte deshalb auch
linksbündige und rechtsbündige Paare gleicher Breite einschließen.
Selbst ein perfektes Ergebnis hier würde kein allgemeines Zählen
belegen. Die Beweise betreffen den Versuchsaufbau. Die gemessenen
Antworten werden anhand der Aufzeichnungen geprüft.

## Aufnahmen und neuronale Messungen

Die beiden Debian-Gäste liefen mit 33.924 Zellen und Verdrahtung 101.
Je Gast wurden B, I, J und H aufgezeichnet. Auf den Dreispaltenaufgaben
lautete die Wahl durchgehend a. Auf den E11-Aufgaben fielen beide
Gäste von 22 auf 12 Treffer. In I wählten sie 56-mal a. In J und H
wählten sie beim ersten ll einmal d und anschließend 55-mal a.
In den Gastfilmen kam dadurch kein Unterschied der Reihenfolge
zwischen H und J zustande.

| Gast | Full | Guide | Kamerabilder | Entscheidungen | Vorführungen |
|---|---:|---:|---:|---:|---:|
| 7811 normal | 5:20 | 3:34 | 3.204 | 456 | 50 |
| 7813 umgekehrt | 5:21 | 3:34 | 3.211 | 456 | 50 |

Je Gast stimmten bei allen 28 neuen Anzeigen drei aufeinanderfolgende
Vollbilder überein. Es gab weder verworfene Eingabebilder noch
technisch wiederholte Kamerabilder. Die vier Filme wurden nach
der Kodierung geprüft. Aufgaben und Beispiele erscheinen ab dem
ersten für den Sensor sichtbaren Bild, die Wahl ab der Entscheidung.
Gastbestätigung, Abtastung der Kamera mit 10 Hz und Modellzeit
sind getrennte Zeitmarken.

Ein Modellfenster dauert 50 ms. Aufgabe, optionales Beispiel,
Entscheidung, interne Kopie und sichtbare Wirkung liegen bei 300,
600, 620, 720 und 8.000 µs ab Fensterbeginn. Pro Gast wurden 481.754
Impulse erfasst, davon 405.198 aus dem Zusatzfeld. Jede der 912
aufgezeichneten Entscheidungen stimmte mit dem Nachlauf überein.

Der Hauptvergleich umfasst 234 geprüfte Zustände, 5.040 Übungen,
7.920 freie Fenster, 16.848 Blindentscheidungen und 59.616
Motorwerte. Von 16.655.768 Impulsen stammten 12.407.360 aus den
Zusatzzellen. Für B, A und F stimmten in 3.960 Vergleichen der
gemeinsamen Anzeigen mit E11 die Wahl, beide Motorwerte und die
relativen Impulszeiten samt Zellnummern überein. Die Aufnahmen,
Rohdaten und Einzelzustände verbleiben im privaten Archiv.

## Nachrechnung

Aufnahmestand `82e806d`, Modellprogramm `09/echo-stop` aus
`082c0cc` mit NERVA `e7d4a2e`, SHA-256
`3458ad77b31bfb7d08362fb618615892120631cd64058ab4dc658195cff13341`.
Für die Nachrechnung ab `NERVA_Modell/research` werden die früheren
Zustände und Aufnahmen im lokalen Archiv einschließlich der
Zwischenstände aus E11 benötigt.

```bash
set -euo pipefail
umask 077
LAB=$(realpath ../../Messungen/Symbolerwerb)
OUT=$(mktemp -d "$LAB/e12-check-XXXXXXXX")
for name in 7811-normal 7813-reverse; do
  python3 -m echo.weave_audit "$LAB" "$name" > "$OUT/audit-${name:0:4}.json"
  cmp "$LAB/12/audit-${name:0:4}.json" "$OUT/audit-${name:0:4}.json"
done
python3 -m echo.weave_compare "$LAB" "$LAB/12/scale" "$OUT/comparison.json" --jobs 4
python3 -m echo.weave_position "$LAB" > "$OUT/position.json"
python3 -m echo.weave_witness "$LAB" > "$OUT/witness.json"
for file in comparison position witness; do
  cmp "$LAB/12/$file.json" "$OUT/$file.json"
done
python3 -m echo.weave_first "$LAB" "$OUT/first" --jobs 6
cmp "$LAB/12/first/results.json" "$OUT/first/results.json"
```

Der vollständige Nachlauf kann aus den archivierten Vollbildern
neu erzeugt werden.

```bash
python3 -m echo.weave_score "$LAB" "$OUT/scale" --jobs 6
python3 -m echo.weave_compare "$LAB" "$OUT/scale" "$OUT/repeat.json" --jobs 4
cmp "$LAB/12/comparison.json" "$OUT/repeat.json"
```

Für eine neue Gastaufnahme benötigt man einen [vorbereiteten
Gast](E8-run.md), die früheren Versuche bis E11 und einen freien
Zielpfad. Die Befehle für 7811 lauten

```bash
python3 -m echo.weave ../../VM/debian13/grounding-lab "$LAB" 7811-normal
python3 -m echo.cinema_weave "$LAB/12/7811-normal"
```
