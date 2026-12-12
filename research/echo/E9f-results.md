# E9f · Wann sollte der Lernpartner aufhören?

**Bei neuen Zeichenpaaren half es, die Übung früher zu beenden.**
Der Lernpartner beendete den Unterricht, sobald alle drei geübten
Anzeigen seit dem letzten Fehler bei der ersten Wahl richtig beantwortet
worden waren. Gegenüber 48 festen Lernfenstern gewann er auf den neuen
Aufgaben in 16 von 18 Vergleichen. Zweimal gab es Gleichstand. Die vorab
gewählte Kontrolle mit 32 Lernfenstern war in allen 18 Fällen besser
als die Stoppregel.

Das Ergebnis hat eine wichtige Grenze. Schon vor der Übung gelangen
342 von 504 neuen Aufgaben. Die kurze Kontrolle erreichte danach
336 Treffer. Die Netze lernten, einzelne Zeichen mit Leerstelle
anders zu behandeln. Dabei verloren sie viele richtige Antworten
auf Zeichenpaare.

[Versuchsplan](E9f.md) · [Lernpartner](stop.py) · [Neue Netze](stop_birth.py)
· [Aufnahmeprüfung](stop_audit.py) · [Nachlauf](stop_score.py)
· [Gegenprüfung](stop_compare.py) · [Analyse der letzten Antworten](stop_witness.py)

## Drei Arten, dieselbe Übung zu beenden

Wie in [E9e](E9e-results.md) zeigte der regelbasierte Partner nach
Fehlern eine wachsende Anzahl von Beispielen und prüfte anschließend
die Anwendung. Er sah die aktuelle Aufgabe und die auf dem Bildschirm
erschienene Antwort. Die nächste Gruppe begann ohne Beispiel und ohne
Rückmeldezeichen. Für die Stoppregel zählte ausschließlich diese erste
Wahl. So konnte eine gelungene Nachahmung den Unterricht nicht beenden.

Die 18 Schaltungen erhielten ab ihrer Entstehung 4.096, 16.384 oder
32.768 zusätzliche Verarbeitungszellen. Es gab je Größe drei neue
Verdrahtungen und zwei Gäste mit entgegengesetzter Motorbelegung.
Jede Schaltung durchlief alle drei Verfahren ab identischem eigenem
Ausgangszustand. In jedem Vergleich stimmten die Lernbilder, eigenen
Antworten und neuronalen Verläufe der beiden kürzeren Zweige bis zu
ihrem jeweiligen Ende exakt mit dem Anfang des langen Zweigs überein.

| Verfahren | Lernfenster insgesamt | Vorführungen | Alle drei geübten Anzeigen sofort | Alle drei an allen vier Prüfzeitpunkten | Neue Aufgaben sofort | Nach 512 freien Fenstern |
|---|---:|---:|---:|---:|---:|---:|
| Vor dem Unterricht | 0 | 0 | 0/18 | – | 342/504 | – |
| K, 32 Fenster | 576 | 246 | 18/18 | 16/18 | 336/504 | 348/504 |
| S, sichtbarer Erfolg | 616 | 244 | 16/18 | 16/18 | 276/504 | 287/504 |
| L, 48 Fenster | 864 | 248 | 16/18 | 16/18 | 254/504 | 261/504 |

S stoppte 16-mal nach 35 und zweimal nach 28 Fenstern. Alle 18 erreichten
das sichtbare Kriterium. Insgesamt ersparte es gegenüber L 248 Fenster
und vier Vorführungen. Der Unterschied in der Dauer betraf also
überwiegend weitere eigene Versuche.

In den beiden gefilmten Gästen mit 33.924 Zellen und Verdrahtung 101
gelangen nach dem letzten Fehler bei einer ersten Wahl in Fenster 26
die vier ersten Antworten in den Fenstern 32 bis 35. Dabei kam xx
zweimal vor. Die früheren gelungenen Wiederholungen in den Fenstern
24 und 31 trugen noch ein Zeichen und zählten nicht zum Stopp.
In jedem Gast lösten K, S und L unmittelbar danach 21, 17 und 15 der
28 neuen Aufgaben. Alle drei Verfahren zeigten je 14 Beispiele und
erreichten alle drei geübten Antworten.

## Was ließ sich übertragen?

Die neuen Anzeigen enthielten h, j, r und t. Ein Einzelzeichen
verlangte a, ein Zeichenpaar d. Während der Blindversuche war der
Partner deaktiviert. Alle 84 Testbilder ergaben in den gefilmten
Gästen 84 verschiedene sensorische Muster.

| Verfahren | Einzelzeichen mit und ohne Leerstelle | Verdopplungen | Verschiedene Zeichen im Paar |
|---|---:|---:|---:|
| Vor dem Unterricht | 54/216 | 72/72 | 216/216 |
| K | 200/216 | 56/72 | 80/216 |
| S | 200/216 | 34/72 | 42/216 |
| L | 200/216 | 22/72 | 32/216 |

Die kurze Übung K brachte gegenüber dem Ausgangspunkt 146 zusätzliche
Treffer bei Einzelzeichen und kostete 152 Treffer bei Paaren.
Bei den 298 geänderten Antworten wechselte jedes Mal d zu a. Bei
S im Vergleich zu L blieben 22 weitere richtige Paarantworten erhalten.
Eine konstante Wahl d hätte auf diesen Aufgaben 288/504 erreicht.

Auch die Kontrolle der verstrichenen Modellzeit ergab dieselbe
Reihenfolge. Nach K und S setzten wir jeweils eine **separate Kopie**
mit freien Entscheidungen bis zu insgesamt 48 Fenstern seit Beginn
des Unterrichts fort. K erreichte dann 338, S 278 und L 254 Treffer.
Beim Vergleich mit S lag K in 16 Fällen vorn und zweimal gleichauf.
Freies Handeln verändert die Erfahrung. Diese Kontrolle prüft die
Wirkung der kürzeren Übung mit anschließender freier Erfahrung.

| Zusätzliche Zellen | Zellen insgesamt | Neue Aufgaben K | Neue Aufgaben S | Neue Aufgaben L | Alle drei geübten Antworten dauerhaft je Verfahren |
|---:|---:|---:|---:|---:|---:|
| 4.096 | 5.252 | 110/168 | 96/168 | 86/168 | 6/6 |
| 16.384 | 17.540 | 114/168 | 90/168 | 86/168 | 4/6 |
| 32.768 | 33.924 | 112/168 | 90/168 | 82/168 | 6/6 |

Die Verdopplung von 16.384 auf 32.768 Zusatzzellen brachte bei
den neuen Aufgaben keinen konsistenten Gewinn. Bei der früheren
Buchstabengruppe b, e, k und w erreichten K, S und L unmittelbar
336, 298 und 272 Treffer von je 504. Diese Gruppe war bereits aus
früheren Untersuchungen bekannt.

## Weshalb konnte der Stopp trotz richtiger Antworten zu früh sein?

Die folgende Analyse entstand nach Sichtung der Ergebnisse.
Bei 16.384 Zusatzzellen und Verdrahtung 103 beendeten beide Gäste
im Nachlauf die Übung nach 28 Fenstern. In der anschließenden
Blindprobe fiel die Wahl beim x mit führender Leerstelle auf d.
Während des Unterrichts war die letzte erste Antwort darauf a gewesen.

Wir rekonstruierten für jede der 54 Antworten, die für den Stopp
maßgeblich waren, die zeitlich auf den Reiz bezogenen Impulse bis
zur Wahl. Sie stimmten jeweils mit den Impulsen der zugehörigen
Blindprobe überein. Für die Zwischenzeit berechneten wir den
Motorvorsprung aus diesen Impulsen und den historisch entstandenen
Verbindungen. Die Zwischenwerte sind rechnerische Ablesungen.
Sie erzeugten keine Sinnesreize oder Handlungen.

| Zeitpunkt für das x mit führender Leerstelle | Motorwert a minus d | Beobachtung |
|---|---:|---|
| Erste Wahl in Fenster 26 | +0,020 | a selbst gewählt |
| Nach Abschluss von Fenster 26 | −8,639 | nachgerechnet |
| Nach Fenster 27 | −8,535 | nachgerechnet |
| Nach Fenster 28 | −8,548 | durch die Blindprobe mit d bestätigt |

Der Wechsel trat in beiden Fällen bereits innerhalb des Lernfensters
der richtigen Wahl auf. In Fenster 17 hatte das Netz nach zwei
Beispielen beim erneuten Versuch d gewählt. Beim nächsten Auftreten
der betreffenden Eingangsimpulse verarbeitete die lokale Lernregel
noch die frühere zeitliche Kopplung mit dieser eigenen Taste.
Auf 136 Verbindungen von Zusatzzellen entfielen rechnerisch +7,164
für d und auf 28 direkte Verbindungen +1,427. Zusammen erklären diese
aus Fenster 17 stammenden Beiträge etwa +8,591 des Zuwachses von
+8,630 im Motorwert d. Die verbleibenden Beiträge stammen von anderen
Impulsen. Die Zerlegung gruppiert die Beiträge nach der früheren
Aktivierung jeder Verbindung. Die Rundungsabweichung zu den Motorwerten
blieb bei allen 54 Vergleichen unter 0,000022.

Bei K war die Antwort hier sofort und nach 32 und 128 freien Fenstern
wieder richtig, nach 512 falsch. Bei S und L blieb sie an allen vier
Zeitpunkten falsch. Ein einzelner sichtbarer Erfolg kann daher bereits
beim Ende derselben Übung seine Vorhersagekraft verlieren.

## Reichweite und Kontrollen

* Die beiden Gäste gaben in jeder Verdrahtung und Größe bei allen
  unmittelbaren Prüfungen dieselben Antworten. Die Größen enthalten
  jeweils dieselben ersten Verbindungen. Die 18 Vergleiche sind abhängig.
* Die kurze Dauer von 32 Fenstern stammt aus dem früheren E9e-Verlauf.
  Der Vergleich wurde vor E9f festgelegt. Eine allgemein optimale
  Übungsdauer lässt sich daraus nicht ableiten.
* Im Gast wurden die beiden größten Netze mit Verdrahtung 101 gefilmt.
  Alle übrigen Schaltungen, der Vorlauf und spätere Zeitpunkte sind
  Nachrechnungen mit den realen Vollbildern und den jeweils eigenen
  Handlungseffekten. Das Echo-Netz ist eine Versuchsschaltung.
* [CheckEchoStop.lean](../../../NERVA_Math/research/validation/CheckEchoStop.lean)
  prüft die früheste zulässige Beendigung, die Grenze bei Fenster 48
  und die Unabhängigkeit der Stoppzählung von Beispielen und Blindproben.
  Ein konstruiertes Gegenbeispiel erfüllt das Kriterium bei null von
  28 neuen Aufgaben. Die [Lernregel des Partners](../../../NERVA_Math/research/validation/CheckEchoRepeat.lean)
  und die empirische Prüfung der neuronalen Messwerte sind getrennt.
* Die 18 Vorläufe umfassten 54 gespeicherte Zustände und 680.808
  Impulse. Der anschließende Vergleich bestätigte 2.056 Lernfenster,
  28.184 freie Fenster, 22.680 Blindentscheidungen, 25.029.396 Impulse,
  105.840 Motorwerte und 270 Graphen. Diese Zahlen enthalten die
  getrennten Zeitkontrollen und wiederholte Prüfungen derselben Netze.

## Filme und Nachrechnung

Die beiden privaten Verzeichnisse
`Messungen/Symbolerwerb/09/stop/{7811-normal,7813-reverse}/cinema`
enthalten je einen Messfilm und eine Kurzfassung. In Full erscheint
bei 37,0 bzw. 36,8 Sekunden zum ersten Mal 3/3 in der Anzeige für die
Stoppregel. Die sichtbare Wirkung im Gast hat eine eigene Zeitmarke.
Der erwähnte Fehler bei Verdrahtung 103 gehört ausschließlich zur
Nachrechnung.

Je Gast wurden 367 Entscheidungen und 3.892 Geräteereignisse geprüft,
mit 3.026 bzw. 3.023 Kamerabildern. 4.105 verschiedene Zusatzzellen
feuerten je Gast insgesamt 353.408 Mal. Alle 120 sichtbaren
Rückmeldezeichen beider Aufnahmen ließen sich im Video bestätigen.
Die ersten drei Lesungen jedes neuen Bildes stimmten überein. Kein
Reizbild wurde zurückgewiesen.

Der Stand für die Aufnahme war `e559ced`. Das Programm `09/echo-stop`
aus `082c0cc` mit NERVA `e7d4a2e` hat die SHA-256-Prüfsumme
`3458ad77b31bfb7d08362fb618615892120631cd64058ab4dc658195cff13341`.
Ab `NERVA_Modell/research` im vollständigen privaten Archiv lassen
sich die gespeicherten Zustände und Vergleiche wie folgt prüfen.

```bash
set -euo pipefail
umask 077
LAB=$(realpath ../../Messungen/Symbolerwerb)
OUT=$(mktemp -d "$LAB/stop-check-XXXXXXXX")
python3 -m echo.stop_birth "$LAB" --jobs 4
for name in 7811-normal 7813-reverse; do
  python3 -m echo.stop_audit "$LAB" "$name" > "$OUT/audit-${name:0:4}.json"
  cmp "$LAB/09/stop/audit-${name:0:4}.json" "$OUT/audit-${name:0:4}.json"
done
python3 -m echo.stop_compare "$LAB" "$LAB/09/stop/scale" "$OUT/comparison.json" --jobs 6
python3 -m echo.stop_witness "$LAB" > "$OUT/witness.json"
for file in comparison witness; do
  cmp "$LAB/09/stop/$file.json" "$OUT/$file.json"
done
```

Für vollständig neue Nachläufe mit den gespeicherten Bildschirmbildern
kann ein eigenes Zielverzeichnis gewählt werden.

```bash
python3 -m echo.stop_score "$LAB" "$OUT/scale" --jobs 4
python3 -m echo.stop_compare "$LAB" "$OUT/scale" "$OUT/regenerated.json" --jobs 6
```

Für neue Gastaufnahmen benötigt man einen [vorbereiteten Gast](E8-run.md),
die früheren Aufnahmen bis E9d, das Programm `09/echo-stop` und einen
freien Zielpfad. `stop_birth` baut fehlende Anfangszustände aus den
früheren Bildern auf und prüft vorhandene. Die Befehle für 7811 lauten

```bash
python3 -m echo.stop_birth "$LAB" --jobs 4
python3 -m echo.stop ../../VM/debian13/grounding-lab "$LAB" 7811-normal
python3 -m echo.cinema_stop "$LAB/09/stop/7811-normal"
```
