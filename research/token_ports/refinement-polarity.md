# Die Verteilung der Polaritäten erklärt den Vorteil der Wiederholung

Im [Austauschversuch](refinement-imprint.md) hatte das Wiederholen
weniger Bilder bei der Kontaktbildung einen Vorteil gegenüber
früher Variation. Auf 20 neuen Graphen können wir den Unterschied
weitgehend darauf zurückführen, **wie viele erregende und hemmende
Kontakte pro Zelle in welcher Reihenfolge entstehen**.

Der gemittelte Vorteil der Verteilung beträgt 117,5 Punkte bei
17 positiven Grundgraphen. Bei gleicher Reihenfolge der Vorzeichen
hat die Quellenwahl aus den wiederholten Bildern keinen eigenen
Vorteil (−13,5 Punkte, 7 positive Graphen). Auch der Austausch
nur der hemmenden Quellen ergibt keinen solchen Vorteil (−8 Punkte,
3 positive Graphen). Nur das erste der drei
[vorab definierten Kriterien](refinement-polarity-protocol.md) ist erfüllt.

## Der Vergleich

Alle Hauptbedingungen verwenden denselben Graphzustand nach der
ersten Phase mit Wiederholung F. Das erste Kürzel steht für die
Verteilung der Polaritäten. Beim zweiten Kürzel stammen die lokalen
Messungen zur Wahl der Quelle aus der Wiederholung F oder der
Variation V. Pro Empfänger wählen die zwei ursprünglichen Verfahren
ihre Polaritäten frei. Für die Kreuzvergleiche beschränkt das
[Framework](https://github.com/SirGator/NERVA/blob/acad010/src/development/complementary.rs)
nur das Vorzeichen jeder Runde auf das des anderen Verlaufs.
Jede Quelle muss ihre eigene positive Evidenzschwelle überschreiten.
Alle 40.960 angeforderten Positionen beider Kreuzvergleiche wurden
besetzt. Die spätere Übung verwendet identische wechselnde Masken.

| Verteilung und Quellen | Neue E | Neue I | Punkte | Vollständig / 960 | Einzeln / 3.840 | Stumme Ziele | Weitere aktiv | Dunkel / hell |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| FF | 18.037 | 2.443 | 797 | 798 | 3.640 | 131 | 109 | 401 / 397 |
| FV | 18.037 | 2.443 | 807 | 807 | 3.641 | 126 | 108 | 405 / 402 |
| VF | 16.360 | 4.120 | 676 | 684 | 3.379 | 416 | 73 | 322 / 362 |
| VV | 16.360 | 4.120 | 693 | 696 | 3.424 | 373 | 72 | 326 / 370 |
| FF mit I aus FV | 18.037 | 2.443 | 805 | 806 | 3.642 | 126 | 112 | 404 / 402 |
| FF mit E aus FV | 18.037 | 2.443 | 800 | 800 | 3.631 | 125 | 115 | 408 / 392 |

Punkte sind vollständige Bilder abzüglich der Bilder mit vier falschen
Antworten. Für den Verteilungseffekt mitteln wir FF − VF und FV − VV.
Für den Quelleffekt mitteln wir FF − FV und VF − VV. 1.209 der
2.443 hemmenden Kontakte und 7.752 der 18.037 erregenden Kontakte
sind in FF und FV identisch. Die Reihenfolge beeinflusst die
nachfolgende Schätzung der übrigen Quellen. Aus diesem Versuch
lässt sich keine optimale feste Hemmquote ableiten.

## Kontrollen am selbständig gewachsenen Netz FF

| Eingriff | Vollständig | Einzeln | Ziel stumm | Weitere aktiv |
|---|---:|---:|---:|---:|
| Kein Wachstum | 0 | 0 | 3.840 | 0 |
| Gleiche Polaritäten, Zufallsquellen | 61 | 1.662 | 2.148 | 108 |
| Wechselnde Benennung | 0 | 43 | 3.796 | 155 |
| Neue E gesperrt | 0 | 0 | 3.840 | 0 |
| Neue I gesperrt | 729 | 3.528 | 96 | 366 |

FF verfehlt die Qualitätsgrenze von 816 um 18 Bilder. Der Austausch
zwischen zwei gelernten Listen mit gleichen Vorzeichen gelingt hier
gut. Die Wahl zufälliger Quellen mit denselben Vorzeichen kostet
737 vollständige Bilder. Das stimmt mit den früheren
[Ersatzversuchen](refinement-residual-sources.md) überein.
Die Steuerung der Vorzeichen dient ausschließlich der Ursachenprüfung.

## Reproduktion

[Archiv](refinement_polarity) für die Graphen 22001 bis 22020.
42.240 Einzelentscheidungen, 644,42 s summierte Laufzeit und maximal
17.096 KiB RSS je Prozess. Rust prüft die exakte Wiederholung eigener
Quellen und die Ablehnung unvollständiger Listen. Python prüft jede
Position und die beiden nach Polarität getrennten Austausche.

~~~sh
(cd Modell && cargo test --release --locked --example token_binding)
python3 -B research/token_ports/refinement_polarity.py
python3 -B research/token_ports/refinement_polarity.py --run /tmp/new-polarity --jobs 4
~~~
