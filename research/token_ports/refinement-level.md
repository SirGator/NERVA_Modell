# Die mittlere Antwort verändert die entstehende Hemmung

Auf 20 neuen Graphen steigt die Zahl vollständig richtiger Bilder
bei früher Variation von **634 auf 777 von 960**. Die Zahl neuer
hemmender Kontakte sinkt von 4.182 auf 2.763 bei insgesamt 20.480
neuen Kontakten. Beide Effekte treten auf allen 20 Graphen auf.
Die relativen Ziele sind erfüllt. Die [geforderte Zahl](refinement-level-protocol.md)
von 816 Bildern verfehlt das primäre Verfahren um 39.

## Lokale Regel

Der [gemeinsame Code](https://github.com/SirGator/NERVA/blob/bffdffb/src/development/complementary.rs)
erhält bei der [Auswahl ergänzender Kontakte](refinement-residual.md)
einen Teil der konstanten Komponente. Seien x der Zuwachs der
Quellaktivität beim Bild, r die Änderung der Empfängerantwort zwischen
Bild und Zeichen und p das Vorzeichen der Quelle. Der Vergleichswert
ist p g / √q mit

    g = Cov(x,r) + a Mittel(x) Mittel(r)
    q = Var(x) + 0,01 + a Mittel(x)².

Nach jeder Wahl zieht der Empfänger den vorläufigen Beitrag
x g / (16 q) ab. Bei a = 0 bleibt der bisherige zentrierte Abzug mit
derselben Kovarianz bestehen. Die Regel schreibt keine Polarität vor.
Der [Beweis in Lean](https://github.com/SirGator/NERVA_Math/blob/97b15fd/docs/recruitment-level.md)
gilt für die Zulassung einer Quelle bei gegebenen Beobachtungen.
Die Anzahl der hemmenden Kontakte nach mehreren Runden muss nicht
monoton sein. [NERVA Token](https://github.com/SirGator/Nerva-Token/blob/f4d045f/docs/benchmarks/direct-local-level.md)
verwendet dieselbe Gewichtung der Mittelwerte, bildet aber jeweils
nur einen neuen Kontakt auf einmal. Dort verfehlt die Regel das
relative Verbesserungsziel.

## Auswahl und Prüfung

Auf 22021 bis 22030 mit früher Variation V bleiben bei vollständiger
Zentrierung 361 Bilder von 480 unter allen vier Benennungen richtig.
Für a = 1/256, 1/64, 1/32, 1/16, 1/8, 1/4, 1/2 und 1 sind es
374, 392, 398, 400, 398, 384, 364 und 354. Gewählt wird 1/16.
Danach auf 22031 bis 22050 bei umgekehrtem Klassenzyklus in beiden
[Erwerbsbedingungen](refinement-imprint.md) mit denselben
256 Übungspaaren nach den ersten 64 Bild-Zeichen-Paaren.

| Erwerb | a | Punkte | Vollständig / 960 | Einzeln / 3.840 | I | Stumm | Weitere aktiv | Dunkel / hell |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Variation | 0 | 628 | 634 | 3.313 | 4.182 | 376 | 211 | 301 / 333 |
| Variation | 1/16 | 772 | 777 | 3.577 | 2.763 | 88 | 223 | 416 / 361 |
| Wiederholung | 0 | 814 | 816 | 3.640 | 2.658 | 142 | 104 | 409 / 407 |
| Wiederholung | 1/16 | 851 | 852 | 3.713 | 2.360 | 74 | 93 | 434 / 418 |

Ein Punkt für vier richtige, minus ein Punkt für vier falsche
Benennungen. Die zusätzlichen 144 Punkte bei V gehen mit 288
weniger stillen Zielzellen und zwölf weiteren aktiven Konkurrenten
einher. Bei F erreichen beide Verfahren die absolute Zahl von 816.
Die Kontrollen dieser Untersuchung gelten ausschließlich für V.

## Kontrollen für V mit a = 1/16

| Eingriff | Vollständig | Einzeln | Ziel stumm | Weitere aktiv |
|---|---:|---:|---:|---:|
| Keine Kontakte gebildet | 0 | 1 | 3.839 | 0 |
| Gleiche Polaritäten, Zufallsquellen | 73 | 1.760 | 2.033 | 115 |
| Wechselnde Benennung | 0 | 111 | 3.705 | 445 |
| Neue E gesperrt | 0 | 0 | 3.840 | 0 |
| Neue I gesperrt | 641 | 3.354 | 77 | 611 |

Trotz der verringerten Zahl hemmender Kontakte kostet ihre Sperre
136 vollständige Bilder. Die Übung lernt nur die Stärken der neuen
Verbindungen weiter. Weitere Mechanismen werden nicht eingeschaltet.

## Reproduktion

[Prüfdaten und Ressourcen](refinement_level). Zehn Auswahlprozesse
zusammen 330,50 s und maximal 17.664 KiB RSS, 20 Prüfprozesse
556,76 s und maximal 36.604 KiB RSS je Prozess.

~~~sh
(cd Modell && cargo test --release --locked --example token_binding)
python3 -B research/token_ports/refinement_level.py
python3 -B research/token_ports/refinement_level.py --run /tmp/new-level --jobs 4
~~~
