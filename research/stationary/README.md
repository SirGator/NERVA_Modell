# LR-0079 · Feste Zellorte und Archiv der beweglichen Geometrie

Die Gründungsposition oder der Ort bei Geburt bleibt für die Lebenszeit
der Zelle erhalten. Die Bibliothek führt weiterhin die räumliche Suche,
Fernkontakte, lokale Kosten, Gründung, Abbau und optionale Änderungen
der Leitungszeit aus. Die [Vorabprüfung](PLAN.md) trennt unveränderte
Vergleichsfälle von den neu gemessenen Wachstumsbedingungen.

## Umstieg

* `AesmConfig` bietet keinen Bewegungsschalter mehr. Eine fehlende oder
  leere `mobility`-Option in JSON bleibt lesbar. Das frühere Preisfeld
  kann beim Einlesen vorkommen. Aktive Bewegung wird bei JSON und Postcard
  mit Verweis auf die alte Laufzeit abgewiesen. Auch bei den Aufträgen des
  alten Hauptversuchs ist `mobile=true` unzulässig.
* Die private Version-1-Darstellung erhält die Feldreihenfolge für
  Postcard. Der historische Bewegungspreis beeinflusst keinen Vorgang.
  Der Ergebniszähler `moved` bleibt für Ausgabevergleiche bei null.
  Die [Tests](../tests/aesm_checkpoint.rs) laden echte frühere Bytes mit
  abweichendem Preis 37, Geburt und unterwegs befindlichem Impuls.
  Nach vier weiteren Fenstern stimmt der gesamte Zustand byteweise
  mit der Fortsetzung in der archivierten Laufzeit überein.
* In Rust müssen Aufrufer frühere Bewegungsfelder und Versetzungsaufrufe
  entfernen. Eine allgemeine Zellaktualisierung darf weder die Kennung
  noch den Ort austauschen. Alte bewegliche Versuche nur separat fortsetzen.
  [Kern und Kompatibilität](https://github.com/SirGator/NERVA/blob/main/docs/aesm.md)

## Regressionsbefund

| Historische Reihe | Aufträge | Prüfung im aktuellen Kern |
|---|---:|---|
| LR-0077 Haupt- und Erinnerungsreihe | 2724 + 288 | [Gleiche Ausgaben](results/replay.json) |
| LR-0077 Fernwege | 432 | Gleiche native Ausgaben |
| LR-0078 Selektivität | 1476 | Gleiche native Ausgaben |
| LR-0077 Bewegung im Hauptversuch | 108 | Ausschließlich Archiv |
| LR-0077 Geburten | 144 | [Neue stationäre Messung](results/birth/birth.csv) |
| LR-0078 junge Zellen | 324 | [Neue stationäre Messung](results/children/summary.csv) |

Bei 4920 unveränderten Aufträgen stimmten die Ausgaben. Alle 468
veränderten Aufträge wurden gegen die neuen Tabellen erneut geprüft.
Die ursprünglichen Ergebnisse in `aesm`, `aesm_paths` und `child_integration`
bleiben erhalten. Die beiden Geburtsreihen ändern mit der Geometrie
auch die Weglängen und die Belastung durch frühere Bewegungskosten.

Im ersten Versuch entstanden 1564 Zellen gegenüber 1277 im Archiv.
Mit einem Startkontakt von 0,4 oder 0,8 blieb die Zahl der ersten
Entladungen bei null. Bei 1,4 feuerten 146/193 und 136/183 Zellen.
Im zweiten Versuch feuerten bei drei lokalen Startkontakten zu je 0,4
im aktiven Arm 273/1253 und 392/1212 junge Zellen, zusammen 665/2465.
Bei einem einzelnen schwachen Kontakt waren es 0/1419 und 0/1502.
Die Geburten und Entladungen belegen für sich keinen Gedächtnisgewinn.
Die [Reifungsstudie](../maturation/README.md) prüft den Einfluss der
frühen Schwelle und unterbricht die Ausgänge.

## Wiederholen

Ab `NERVA_Modell/research` mit benachbarten vollständigen Git-Checkouts,
lokal verfügbaren Cargo-Abhängigkeiten und Python mit NumPy ausführen.
Die benannten Ausgabeordner müssen neu sein.

```bash
export PYTHON=python3 WORKERS=6
cargo test --locked --offline --test aesm_checkpoint
bash aesm/verify.sh --full /tmp/nerva-stationary-main
bash aesm_paths/verify.sh
bash child_integration/verify.sh
bash selectivity/verify.sh
```

[archive.sh](archive.sh) erstellt lokale, auf die drei früheren
Commits fixierte Kopien. [fixtures.py](fixtures.py) ergänzt nur in der
Modellkopie einen temporären Exporttest, um die [Vergleichsdaten](fixtures)
mit dem alten Kern neu zu erzeugen. Das Archiv benötigt keinen VM-Start.

```bash
bash stationary/archive.sh /tmp/nerva-history
python3 stationary/fixtures.py /tmp/nerva-history /tmp/nerva-rebuilt
diff -r stationary/fixtures /tmp/nerva-rebuilt
cd /tmp/nerva-history/NERVA_Modell/research
bash aesm/verify.sh --full /tmp/nerva-historical-main
bash aesm_paths/verify.sh
bash child_integration/verify.sh
```
