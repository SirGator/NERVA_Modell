# LR-0082 reproduzieren

Ab `NERVA_Modell/research` auf Linux mit benachbartem `NERVA`,
lokalem Cargo-Cache, Python und NumPy. Die optionalen letzten Argumente
sind jeweils neue Verzeichnisse. Ohne diese Argumente arbeitet das
Skript in einem eigenen temporären Verzeichnis.

```bash
PYTHON=python3 WORKERS=6 bash overlap_learning/verify.sh --main /tmp/nerva-82-main
PYTHON=python3 WORKERS=6 bash overlap_learning/verify.sh /tmp/nerva-82-full
```

Der kurze Lauf prüft die fünf unveränderten Ausgaben aus LR-0080 und
wiederholt die beiden vorab festgelegten Validierungsserien mit den
gespeicherten Kalibrierwerten. Die [Ergänzung](spot_check.py) prüft
hierbei zusätzlich die Ausgabehashes aller 36 fein abgeglichenen
Validierungsläufe und eine Stichprobe aus der ersten Kalibrierung und
dem Screening. Dafür jedes Mal das erste Netz und die erste Belegung
für k = 0, 4, 8, 16 verwenden. Der vollständige Lauf berechnet zusätzlich
beide Kalibrierungen, das Screening und die explorativen Zusatzarme.
Beide vergleichen die Ausgabehashes und alle zugehörigen deterministischen
Einzeltabellen. Der vollständige Lauf vergleicht auch die gruppierte
Auswertung. Buildumgebung und Laufzeitkosten werden erfasst und bleiben
vom Gleichheitsvergleich ausgenommen.

## Daten und Prüfpfade

* [Versuchsplanung](PLAN.md) und [Feinabgleich](REFINE.md) dokumentieren
  die Trennung von Kalibrierung, Screening und unabhängigen Serien.
* [Aufträge](schedule.py) verwenden nur für die technische Brücke die
  alten Diagnoseunterbrechungen. In den neuen Prüfungen bleibt die
  Sperrliste immer leer. Der [Rust-Host](../examples/overlap_learning.rs)
  übernimmt den Graphgenerator und die dynamischen Parameter aus
  LR-0080. Das Gewichtslernen ist bei Proben auf der Kopie gesperrt.
  Der lokale Zusatzabzug und die vorhandene native Kurzzeitdepression
  sind separat schaltbar. Der Kern blieb unverändert.
* [Steuerung](study.py) und [Verfeinerung](refine.py) speichern je
  Messserie die gestarteten Aufträge, Laufzeitgrenzen, Basiscommits
  und zusätzliche Quellhashes. Die frühe Serie enthält den damaligen
  Stand der externen Analyse. Nachdem beim Screening Aktivität in
  Leerkopien auftrat, wurde die anfängliche Abbruchprüfung durch die
  Erfassung dieser Aktivität und die zusätzliche `strict_quiet`-Spalte
  ersetzt. Alle Fälle blieben erhalten. Rust, Reizfolge und das
  primäre Kriterium blieben gleich. Die [Auswertung](analysis.py)
  prüft Auftrags- und Ausgabehashes, Paarung, Einheiten, Geometrie,
  Dosis, Kollisionen und die Anzahl möglicher Zielstellen.
* [Statistik](effects.py) berechnet die [Übersicht](results/summary.csv),
  [Intervalle](results/effects.csv), [Aktivitätsdifferenzen](results/activity.csv)
  und [Vorabentscheidung](results/gates.json). Die Kontrastnamen
  geben die Subtraktionsrichtung an. Ein Vergleich mit `zero` meint
  die Paarregel von LR-0080 ohne Überlappung. `common4` bzw. `common8`
  bezeichnet die Standardgeometrie mit vier bzw. acht gemeinsamen
  Orten an allen Stufen. Die Auswahl der Parameter im [ersten](results/calibration.csv)
  und [zweiten](results/fine/calibration.csv) Raster erfolgt unabhängig
  von Erfolgswerten. Die Werte für `plus` sind in Tausendsteln angegeben.
* Die komprimierten CSV-Dateien sind UTF-8. `runs` enthält je Auftrag
  Ausgangsgraph-, Endgewichts- und Ausgabehashes, Zeit in µs sowie
  Aktivitätszahlen. `resources` enthält CPU- und Wandzeit in µs sowie
  den Spitzenverbrauch je Prozess in KiB. `cases` zählt Erfolge pro
  Zuordnung, `windows` die fortgesetzten Zeitfenster und `probes` die
  Ereignisse der Prüfkopien. Bit i in `stimulus` und `at1` bis `at3`
  bezeichnet Zellkennung i. Eine leere Kopie prüft die Aktivität ohne
  zusätzlichen Eingang. Die fünf Zeitpunkte 0 bis 4 stehen für den
  Anfang, die drei Blockenden und die abschließende Ruhe.
* `weights` zählt erregende Kontakte zu eindeutigen Zellen der jeweils
  nächsten Stufe und summiert ihre Endgewichte. `paired` bezeichnet
  Quellen der erwarteten exklusiven Vorgängergruppe, `rival` die anderen
  exklusiven Gruppen und `shared` allen vier gemeinsame Quellen.
  Gruppierung und Verteilen auf Klassen erfolgen erst in der externen
  Auswertung. Im durchmischten Arm ist die Referenzzuordnung die des
  unveränderten Vergleichsarms.
* `activity` in der Übersicht teilt die Zahl aktiver Zellfälle durch
  256 × Anzahl vollständiger X-Hinweise nach Ruhe. `silent` und `high`
  sind rohe Anzahlen solcher Hinweise, die Raten stehen in
  `p_silent` und `p_high`. Letzteres meint Rekrutierung von mindestens
  64 Zellen an den drei Prüfzeitpunkten. `nonquiet` zählt Sitzungen
  mit mindestens einem Spike auf mindestens einer leeren Prüfkopie.
  `changes` zählt sichtbare Gewichtsänderungsereignisse, `changed`
  die am Ende vom Start abweichenden Gewichte.

Lokale Rohdaten liegen in
`Messungen/Beobachtung/20261212/DebianEntwicklung/Overlap-01/study`.
Die fünf Brückenläufe, 384 Kalibrierläufe, 624 Rasterläufe und je 252
Validierungsläufe ergeben 1.517 Aufträge. Zusätzlich 168 Aufträge für
die feinere Kalibrierung, 96 für die zusätzlichen Rasterarme und
zweimal 18 für den feineren Kontrollvergleich. Insgesamt 1.817
Ausführungen. Die Zahl der statistischen Einheiten richtet sich nach
Netzstarts und Reizbelegungen. Technische Wiederholungen und physisch
identische Varianten erhöhen sie nicht.

Die ursprünglichen Aufträge benötigten zusammen 3.092,36
CPU-Sekunden. Die maximale Prozess-Spitze lag bei 89.620 KiB.
Im Screening waren 576 der 624 physischen Anfragen verschieden.
Die 48 planmäßigen Wiederholungen durch identische Parameter
lieferten jeweils dieselben Antwort- und Gewichthashes. Das
Manifest der Fein-Kalibrierung erfasste zusätzlich eine frühere
Version von `spot_check.py`, die damals noch nicht aufgerufen wurde.
Die spätere Stichprobenprüfung bezieht beide vollständigen
Validierungsserien in das kurze Replay ein.

Die [nachträgliche Fehlerdiagnose](diagnose.py) verwendet die
gespeicherten Probe-Masken und ändert keinen Erfolg. Die Tiefe 1,
2 bzw. 3 in [diagnosis.csv](results/diagnosis.csv) steht für Y, Z
bzw. W nach einem isolierten X. Pro Tiefe zählen genau 72 Fälle
aus 18 Sitzungen. `empty` bedeutet Stille aller exklusiven
Kandidaten, `tie` Gleichstand der besten Alternative mit dem
aktiven Ziel, `wrong` mehr Zellen in mindestens einer Alternative
als im Ziel, `weak` einen Zielvorsprung mit weniger als vier
Zellen und `hit` einen Zielvorsprung mit mindestens vier Zellen.
Bei `active_rival` zählt ein Fall, sobald irgendeine exklusive
Konkurrentenzelle feuert. Das kann auch bei korrekten Zielen
vorkommen.

## Tatsächlich wiederholter Umfang

Der Lauf `--main` unter `Overlap-01/replay` verglich 600 physische
Anfragen und Ausgaben erfolgreich. Darunter waren alle 504 Aufträge
der beiden Hauptserien, alle 36 zusätzlichen fein kalibrierten
Validierungen, fünf Brückenläufe sowie Stichproben von 29 Aufträgen
der ersten Kalibrierung und 26 des Screenings. Alle elf überprüften
deterministischen Einzeltabellen der Hauptserien und der Brücke
stimmten exakt überein. Alle drei Rust- und drei Python-Tests
bestanden. Das gesamte Kalibrierungs- und Screeningraster wurde
einmal durchgeführt. Ein erneuter Lauf aller 1.817 Aufträge ist mit
dem zweiten Befehl möglich.

Als zusätzliche Gegenprobe wurden die gespeicherten Masken für die
4.512 Zuordnungen des Screenings und der beiden Hauptserien in die
bisherige Funktion `link_learning.analysis.judge` überführt.
Die Stufenerfolge `strict1` bis `strict3`, die strengen Enderfolge
`strict` und `strict_prior` sowie der vollständige und der unvollständige
Endabruf `clean4` und `omit4` stimmten in allen Fällen überein.
Diese Gegenprobe umfasste keine Interventionswerte.
