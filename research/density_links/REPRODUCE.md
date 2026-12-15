# Daten und Wiederholung

Im Verzeichnis `NERVA_Modell/research` mit Linux, Python samt NumPy,
lokalem Cargo-Cache und dem Schwestermodell `NERVA` ausführen.

```bash
python3 -m density_links.audit density_links/results
PYTHON=python3 WORKERS=6 bash density_links/verify.sh
```

Der erste Befehl vergleicht alle archivierten Auftrags- und
Ausgabeprüfsummen. Der zweite baut den [Host](../examples/density_links.rs)
und erzeugt und prüft das vollständige Raster. Ein neuer Zielordner
als einziges Argument des Skripts behält die vollständigen JSON-Daten.
Bei einer Wiederholung dürfen sich Prozesskosten, Umgebung und
Binärdatei ändern. Die Tabellenvergleiche umfassen alle deterministischen
Werte einschließlich der Digests der vollständigen nativen Verläufe.
Auf langsamen Rechnern kann insbesondere der dichteste Arm an das
Zeitlimit stoßen. Fehlgeschlagene Läufe stehen in `failures.json`.

## Serien und Ressourcen

Die Messung verwendet die Arbeitsstände auf `NERVA f89b4fe`,
`NERVA_Modell 3728306` und `NERVA_Math 28c83b3`. Die Manifeste
enthalten die vollständigen Ausgangs-IDs, Quelldigests und den
Digest der tatsächlich ausgeführten Binärdatei. Die Quellstände
enthalten lokale Ergänzungen. Die Summen der Laufzeiten aller
Parallelprozesse sind keine verstrichene Gesamtzeit.

| Serie | Sitzungen | CPU-s summiert | Prozesslaufzeiten summiert in s | Höchster RSS in KiB |
|---|---:|---:|---:|---:|
| [Regressionsprüfung](results/reference) | 6 | 7,84 | 10,52 | 76.536 |
| [Technikprobe](results/pilot) | 5 | 15,03 | 17,97 | 88.652 |
| [Screening](results/screen) | 680 | 3.446,96 | 5.120,47 | 208.440 |
| [Bestätigung 1](results/one) | 448 | 1.122,04 | 1.989,07 | 104.204 |
| [Bestätigung 2](results/two) | 448 | 1.015,15 | 1.648,07 | 111.076 |

Jede Sitzung umfasst 206 fortgesetzte Fenster à 32 ms, also 6,592 s,
und 133 vorgesehene Diagnosekopien. Die Zeit einer Kopie geht nicht in
die Entwicklung des Systems ein. Die kumulierten Aufwände der
Regressionsprüfung, Technikprobe und Wiederholungen gehen nicht in
die Erfolgsraten ein.

## Abbrüche und Vergleich

1. Der [erste Anlauf](results/initial) umfasste auch die 6 alten
   Referenzen und 5 Technikproben. Im Screening brachen 13 Läufe
   wegen noch unterwegs befindlicher Signale bei der diagnostischen
   Sperre ab, 10 am 90-s-Limit. In Serie 1 waren es 8 und 3.
   Alle betrafen k≥127 im explorativen Teil. Die übrigen 1105
   abgeschlossenen Ausgaben sind unter `initial/complete.csv.gz` erfasst.
2. Wie im [Nachtrag](PLAN.md) festgehalten bleibt die Diagnosekopie
   bei einem laufenden Signal über einer zu sperrenden Kante fehlend.
   Das Ergebnis enthält `pending`, es gibt keine Ersatzantwort.
   Die unabhängigen ungestörten Proben bleiben erhalten. Bei mittlerem
   Grad ab 127 gilt ein Zeitlimit von 360 s je Prozess. Alle 1587
   Sitzungen liefen damit vollständig durch. Fehlende einzelne
   Sperrproben gab es 152, 60 und 48 in Screening, Serie 1 und Serie 2.
   Alle zentralen Vergleiche bei Grad 8 und 64 haben vollständige
   Interventionsdaten. Bei fehlender Intervention bleibt auch die
   entsprechende Prüfung gleicher erster Antworten offen.
3. Der [weitere Abgleich](results/replay) umfasst genau die fehlenden
   34 und die 448 Sitzungen der zweiten Serie. Zwei große Aufträge
   erreichten beim technischen Wiederholen das Zeitlimit von 360 s.
   Ihr letzter Abgleich mit 720 s Limit lieferte identische Digests.
   Die beiden Abbrüche sind in `recheck-screen-limits.json` dokumentiert.
   Der Archivprüfer verwirft Lücken, Doppelzählung und Hashabweichungen.
4. Zum Kontaktausfallversuch kam ein optionaler Aufruf vor jedem Fenster
   hinzu. Der Dichteversuch verwendet dabei eine leere Funktion.
   Die Messung selbst lief mit dem früheren Binärprogramm `c1ae1467…`.
   Beim Start späterer Teilserien kann der Quelldigest schon den
   erweiterten Arbeitsbaum zeigen. Die Rückwärtsdifferenzen
   `initial/measurement.patch` und danach `initial/first_attempt.patch`
   dokumentieren beide älteren Rust-Fassungen. Nach Neubau wurden
   alle sechs Referenzläufe, alle fünf technischen Proben und die
   156 Sitzungen des [Transfers](../dense_transfer/README.md)
   erneut auf deterministische Identität geprüft.

## Tabellen

* `runs.csv.gz` enthält Anfangs- und Endbeträge, Gradgrenzen,
  Aktivität, Zahl veränderter Gewichte, Prüfsummen von Graph, Lernstand,
  Reizauftrag und Antwort. `targets` zählt die Zielbeobachtungen über
  die zwölf Direktbindungen. `eligible` zählt zugehörige erregende
  Kontakte und `two_exc` Ziele mit mindestens zwei davon. `potential`
  zählt Ziele mit mindestens einer Einheit erregender Betragssumme
  nach Lernen unter ideal gleichzeitiger Aktivierung. Diese vereinfachte
  Rechnung berücksichtigt weder die Hemmung noch den zeitlichen Ablauf.
* `windows.csv.gz` enthält Entladungen, Zustellungen und
  Gewichtsänderungen je durchlebtem Fenster ab `at` in µs.
* `probes.csv.gz` enthält Zellmasken der drei Zeitpunkte, unterbrochene
  Kontakte und deren Gewichts- und Aktivitätsdaten. `cases.csv.gz`
  beschreibt jede einzeln geprüfte Folge mit allen Erfolgskriterien.
* `depth.csv.gz` und [diagnostic.csv](results/diagnostic.csv) messen
  die volle X-Probe vor Lernen und nach Ruhe. `silent` und `full`
  betreffen alle vier Gruppen der aktuellen Zielstufe. `coactive`
  verlangt mindestens das Quorum in einer Konkurrenzgruppe. `active`
  erfasst alle gleichzeitig aktiven Zellen. `margin` summiert Ziel
  minus stärkste Konkurrenz in Zellen. `resources.csv.gz` erfasst
  Wanduhr- und CPU-Zeit in µs sowie maximalen Speicher je Kindprozess.
* [matrix.csv](results/matrix.csv) lässt die unmögliche Kombination
  leer. [summary.csv](results/summary.csv) führt mehrfach verwendete
  physische Bedingungen über `roles` nur einmal. Die Zähler zu
  `cut`, `sham` und `same_y` haben jeweils eigene Nenner.
  [effects.csv](results/effects.csv) gibt Differenzen als Anteile an.
