# Daten und Einheiten · AESM

CSV-Dateien sind in UTF-8 kodiert, `.gz` bezeichnet gzip, leere
Messfelder bedeuten undefiniert. Zeiten sind in µs, außer ausdrücklich
anders angegeben. Git-Basisstände und Quellhashes stehen zusammen
in den Manifesten. Die Versuche entstanden während der Entwicklung.
Ein Basiscommit allein enthält die neuen Regeln noch nicht.

## Dateien

| Datei | Inhalt |
| --- | --- |
| [replay_manifest.json.gz](replay_manifest.json.gz) und [replay_recall_manifest.json.gz](replay_recall_manifest.json.gz) | Quellstände und Konfigurationen der abschließenden Wiederholung von Haupt- und Zusatzmessung |
| [manifest.json.gz](manifest.json.gz) | 2832 Sitzungen in vier Gruppen mit Parametern, Dateien, Backend, Aufnahmearchiv und Prozessorgrenzen |
| [runs.csv.gz](runs.csv.gz) | Eine Zeile pro Sitzung mit Parametern, Start- und Endgraph, Lernkosten, Erwerbs- und Erhaltszählern, SHA-256 und Laufzeitkosten |
| [windows.csv.gz](windows.csv.gz) | 210.192 Einzelzeitfenster einschließlich der unverbundenen Diagnosezweige |
| [identities.csv.gz](identities.csv.gz) | Identitätsschnitte als hexadezimale Bitmengen, Bit j steht für Zellkennung j |
| [summary.csv](summary.csv) | Zählwerte und Summen je Versuchsbedingung, jeweils über die Spalte `sessions` |
| [intervals.csv](intervals.csv) | Anteile, Verhältniswerte, Latenzen, Nenner und gekreuzte 95%-Intervalle |
| [effects.csv](effects.csv) | Gepaarte Differenzen der Variante `both` zu `compare` und `other_budget` bei derselben Geometrie |
| [gates.json](gates.json) | Hauptkriterien für beide synthetischen Serien |
| [recall_manifest.json.gz](recall_manifest.json.gz) | 288 native Zusatzläufe mit frischen Netzen und gesondertem Plan |
| [recall_runs.csv.gz](recall_runs.csv.gz) und [recall_identities.csv.gz](recall_identities.csv.gz) | Sitzungsergebnisse für normale Proben und Gewichtsübertragung in neue Systeme |
| [recall_pairs.csv](recall_pairs.csv) | 144 paarige Vergleiche, A und B zählen nur Fälle mit derselben Identität in beiden Systemen |
| [recall_summary.csv](recall_summary.csv), [recall_effects.csv](recall_effects.csv), [recall_gate.json](recall_gate.json) | Erfolge, Unsicherheit und Zusatzkriterium |
| [replay.json](replay.json) | Vergleich der SHA-256-Werte von ursprünglichen und erneut ausgeführten Sitzungen |

## Leseschlüssel

Die Primärbedingung wird durch `cohort=confirm` bzw. `repeat`,
`n=256`, `mixed=True`, `arm=both`, `budget=mid` bezeichnet. `seed`
ist der Netzstart und `family` der unabhängige Quellenschlüssel.
Zwei Serien von je 1188 Sitzungen, 312 Wiedergaben aus `debian`
und 144 Zusatzsitzungen aus `morph` ergeben die Haupttabelle.
`id` verbindet alle Sitzungstabellen. Jede Sitzung hat 50
aufeinanderfolgende Fenster zu 32 ms und 24 Diagnosezweige.
`debian` verwendet zwei zusätzliche Zoomproben.

* `fixed` bezeichnet STDP bei festen Kontakten und Laufzeiten. `lag`
  verändert zusätzlich die Laufzeiten, `edge` stattdessen die
  Kontaktgeometrie und `both` beides. `frozen` sperrt alle Änderungen.
  `development` lässt Kontakte und Laufzeiten bei abgeschalteter STDP
  variieren. `no_drive` unterdrückt den Hintergrundpuls, `again`
  wiederholt nur A. Im Zusatzversuch zur Gewichtsübertragung bleiben
  bei `again` auch Kontakte und Laufzeiten fest. Die Schalter
  `stdp`, `wiring`, `delay`, `mobile`, `growth`, `lock` und `center`
  dokumentieren die tatsächlichen Varianten. `protect` schützt vor
  Abbau, `lock` zusätzlich vor Gewichts- und Laufzeitänderungen.
* `mobile`, `birth` und `mobile_birth` variieren Gründermobilität und
  Zellwachstum. `left` und `right` verschieben die gemeinsame Quelle.
  `free`, `low`, `extra` und `mid` entsprechen unbegrenzter Deckung
  oder 20, 21 und 29 Einheiten Zufluss je Zelle und Fenster.
* In `windows` ist `at` der Anfang auf der gemeinsamen Uhr. `test=train`
  bezeichnet den fortgesetzten Lern- oder Ruhezweig. Nur dessen Werte
  fließen in die Sitzungskosten ein. `clean`, `omit` und `zoom` sind
  Diagnosezweige mit vollständigen, teilweise fehlenden oder vergrößerten
  Reizen. Für Proben bezeichnet `index` 0 die erste trainierte Richtung
  A und 1 die Gegenrichtung B. Für Lern- und Ruhefenster zählt er die
  Fenster ab 0 im jeweiligen Block.
* `cells` und `active` geben die aktiven **nicht direkt als X oder Y
  angesprochenen Gründer** als Bitmenge und Anzahl an. `first_us`
  misst den frühesten solchen Spike relativ zum Fensterbeginn.
  `before_input` zählt diese Spikes vor 1000 µs, auch wenn ein
  Ruhefenster keinen Eingang hat. `silent` und `saturated` bezeichnen
  null bzw. mindestens 90 % aktive Zellen in der Auslesemenge.
  `descendant_spikes` zählt Spikes nachgeborener Zellen separat.
  `far_arrivals` erfasst Ankünfte auf Kanten ab Länge 1,4 nach
  Positionen zu Fensterbeginn.
* `pre`, `early`, `rest`, `post`, `quiet`, `interference` sind
  Prüfpunkte unmittelbar vor A, nach A, vor B, nach B, nach der langen
  Ruhe und nach der Störung. `new_a` bzw. `new_b` erfordern zuvor
  stille Ausgangszellen. `post_a`, `quiet_a`, `held_a` sind die
  aufeinanderfolgenden Schnitte mit den bei B-Abschluss, nach Ruhe
  und nach Störung A-selektiven Zellen. Entsprechend für B.
  `robust` prüft zusätzlich den Ausfall jedes vierten Eingangs.
  `zoom` schneidet die gehaltenen Fälle mit der Zoomprobe getrennt vom
  Ausfall. `_joint` bedeutet mindestens einen Fall pro Richtung in
  derselben Sitzung. `paired_cells` nimmt das Minimum der robusten
  Fallzahlen. Ein Zellfall ist keine unabhängige Netzinitialisierung.
* `initial_` und `end_` zählen Zellen `n`, aktive Kontakte `s`,
  Fernkontakte `long`, summierte geometrische Länge, Gewichtsmasse
  und Summe der Laufzeiten. `long_kept` zählt ursprüngliche Fernkanten,
  die am Ende mit identischer Kontaktkennung und gleichen Endpunkten
  aktiv sind. `long_still_far` verlangt am Ende zusätzlich Länge ≥1,4.
* `before` und `after` sind die gesamten Vorräte vor und nach dem
  Fenster, `supplied` die wirklich aufgenommene Zufuhr, `overflow`
  der nicht aufgenommene Zufluss. `transferred` bezeichnet interne
  Weitergabe aus einem gemeinsamen Vorrat. `discarded` zählt beim
  Entfernen einer Zelle verfallene Einheiten. Bei begrenztem Budget
  gilt `before + supplied = after + spent + discarded`.
  Unabhängig vom Budget gilt `demand = spent + shortage`.
  `uncovered_operation` zählt davon den ungedeckten Betrieb.
  `rejected` zählt abgelehnte Entwicklungsanträge. `masked` und
  `protected` zählen betroffene Kontakte je Fenster. Wiederholte
  Anträge und fortgesetzter Schutz zählen mehrfach. `born`, `removed`,
  `moved`, `formed`, `pruned` und `delay_changes` sind Ereigniszahlen.
* In `intervals` ist `value = num / den × scale`. `efficiency` und
  `covered_efficiency` sind robuste Zellpaare je Million angeforderter
  bzw. gedeckter Einheiten, `retention_a` und `retention_b` sind
  gehaltene geteilt durch neu erworbene Fälle. `undefined` zählt
  Bootstrapziehungen ohne Nenner. `lo95` und `hi95` sind die Grenzen.
* `cpu_us`, `wall_us` und `peak_kib` messen Kindprozess-CPU, reale
  Dauer und maximalen residenten Speicher einschließlich Diagnosezweigen.
  In den Zusammenfassungen werden die Zeiten addiert, der Speicher
  als Maximum ausgewiesen. `sim_us` erfasst den fortgesetzten Zweig.
  `learning_sha` prüft im Zusatzversuch identische Lern- und
  Ruheverläufe mit beiden Diagnoseverfahren.

## Reproduktion und Datenstand

Die Hauptmessung benötigte summiert 489,60 CPU-Sekunden bei höchstens
80.400 KiB pro Kindprozess. Die Zusatzmessung benötigte 79,59
CPU-Sekunden bei höchstens 66.948 KiB. Kein Kindprozess brach ab.
Alle 3120 Aufträge wurden wiederholt. Verglichen wurden jeweils die
vollständigen Auftrags- und Ausgabehashes. Der Hash pro Serie in
[replay.json](replay.json) beruht auf einer geordneten Liste aus
`id`, `request_sha`, `output_sha` je Zeile mit der JSON-Kodierung
von `neural_scaling.runner.digest`. Die dort genannte spätere
Binärdatei enthält auch die zusätzliche API für Faserproben und die
neue Gewichtsübertragung. An den ursprünglichen Hauptaufträgen und
Ergebnissen änderte sich nichts. Prozesskosten gehören nicht zum
Gleichheitstest. Die vollständigen Rohdaten bleiben außerhalb von Git.
Die [Wiederholungsbefehle](../README.md) erzeugen sie erneut.
