# LR-0090-F · Längere Erfahrung und Umlernen

Nach zwölf vertauschten Erfahrungen je Kontext wiederholte
der native Kontextgraph das Ergebnis von LR-0090-D mit
**0/24** beidseitig richtigen neuen Zuordnungen. Nach 24
Erfahrungen waren es **9/24**, nach 48 **11/24**. Derselbe
Satz von elf Paaren blieb bis zur 192. Erfahrung erfolgreich.
Die vorab verlangten zwölf Treffer wurden knapp verfehlt.

[Vorabplan](PLAN.md) · [Gruppenergebnisse](results/summary.csv) ·
[Gepaarte Effekte](results/effects.csv) · [Entscheidung](results/gates.csv)

## Vergleich

Sechs neue Netzstarts und vier neue Reizbelegungen
ergaben 24 Paare. Alle drei Varianten nutzten denselben
unveränderten [nativen Graphen](../examples/link_learning.rs)
mit 256 Zellen und 16.384 aktiven Kontakten. Die Anzahl
der Trainingsframes und die Zahl der Pulse je Kontext
waren über die Varianten gleich. Der Wechselarm erlebte
nach der ursprünglichen D-Vorgeschichte die vertauschten
Nachfolger. Die aktiv lernende Fortsetzung erlebte in
denselben Zeitfenstern die alten Nachfolger. Die ab Start
eingefrorene Kontrolle erhielt die vollständige physische
Wechselfolge. Ausschließlich Pulse und der gewählte
Plastizitätsmodus gelangten in den Simulator. Die Bewertung
fand in diagnostischen Kopien statt.

| Erfahrungen je Kontext | Wechsel, alte Zuordnung | Wechsel, neue Zuordnung | Fortsetzung, alte Zuordnung | Fortsetzung, neue Zuordnung | Eingefroren, neue Zuordnung |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 19/24 | 0/24 | 19/24 | 0/24 | 0/24 |
| 12 | 0/24 | 0/24 | 22/24 | 0/24 | 0/24 |
| 24 | 0/24 | 9/24 | 23/24 | 0/24 | 0/24 |
| 48 | 0/24 | 11/24 | 23/24 | 0/24 | 0/24 |
| 96 | 0/24 | 11/24 | 23/24 | 0/24 | 0/24 |
| 192 | 0/24 | 11/24 | 23/24 | 0/24 | 0/24 |
| Nach 1,024 s Ruhe | 0/24 | 11/24 | 23/24 | 0/24 | 0/24 |

Der Gewinn am Endpunkt gegenüber zwölf Erfahrungen
betrug **45,8 Prozentpunkte**. Das gepaarte 95-%-Intervall
lag bei **16,7 bis 75,0**. Der Vergleich mit der
Fortsetzung lieferte denselben gepaarten Effekt. Beide
Differenzkriterien wurden erfüllt. Die absolute Quote
blieb bei 11/24. Von den 19 Wechselpaaren mit beidseitig
nachgewiesenem ursprünglichem Abruf zeigten sieben
danach beide neuen Zuordnungen. Vier der elf Endtreffer
hatten vorab keine beidseitig bewiesene alte Zuordnung.
Die elf neuen Zuordnungen blieben nach der Ruhe erhalten.

## Erhalt und Grenze der Selektivität

Die zwei mit jeweils eigenen Kontext- und Cue-Gruppen
adressierten Nebenassoziationen waren vor ihrer
Exposition in **0/24** Paaren beidseitig abrufbar.
Unmittelbar vor dem Hauptwechsel waren es **24/24**.
Alle 24 Wechselpaare behielten beide Nebenassoziationen
am Ende und nach Ruhe. Die Retentionsvorgabe für diese
Anker wurde erfüllt. Ihre Reizgruppen waren disjunkt
von den während des Wechsels dargebotenen Gruppen.
Die Messung betrifft daher keine überlappende Interferenz.

Im Wechselarm erreichten beide Ausgabegruppen in jeder
der 48 gemeinsamen Prüfproben nach 192 Erfahrungen
jeweils mindestens vier aktive Zellen. Die strikte
Zuordnung prüft deshalb zusätzlich einen Vorsprung um
zwei Zellen. Von diesen 48 Antworten erfüllten 35 das
Kriterium für die neue Gruppe, eine für die alte und
zwölf enthielten sich. Bei isolierten Komponenten fiel
die Enthaltung in allen 24 Sitzungen mindestens einmal
aus. Die strengere Konjunktionsanforderung ergab damit
am Endpunkt **0/24**.

Zwischen 48 und 192 Erfahrungen wurden im Median
7.210,5 weitere lokale Gewichtsänderungsereignisse
gezählt. Es kamen keine weiteren beidseitig richtigen
Paare hinzu. Der Versuch zeigt einen begrenzten Gewinn
durch längere Exposition im fortgesetzten Zustand.
Stabile selektive Neuzuordnung und Erhalt bei räumlich
überlappenden Erfahrungen bleiben offen. Der Endpunkt lag
bei etwa 14,8 s simulierter Erfahrung seit Initialisierung
und 15,9 s einschließlich der abschließenden Ruhe.

## Wiederholung

```bash
cd NERVA_Modell/research
bash context_relearning/verify.sh
export OPENBLAS_NUM_THREADS=1
root=$(mktemp -d ../../Messungen/context-relearning-XXXXXXXX)
python3 -B -m context_relearning.study --collect --output "$root/run"
python3 -B -m context_relearning.study --replay "$root/run/observations.json.gz"
```

Alle 72 nativen Zweitläufe stimmten bis auf Laufzeit- und
Speichermessung überein. Das [Archiv](results/observations.json.gz)
enthält Eingangs-, Graph- und vollständige Ergebnis-Hashes,
äußere Probeauswertungen und Aufwandsmessungen. Die
Tabellen werden daraus erzeugt.
