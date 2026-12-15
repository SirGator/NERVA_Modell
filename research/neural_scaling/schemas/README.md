# Datenvertrag · LR-0074

Die Schlüssel für einen Lauf sind `series` und `id`, für eine Bedingung
`stage` und `group`. Innerhalb der Trialtabelle bezeichnet `stage`
den Zeitpunkt im Versuchsablauf. `step` adressiert die Folge einschließlich
diagnostischer Verzweigungen. Eingriffsereignisse liegen im nativen
Journal und in den Zustandsbilanzen. Diagramme und Erfolgsmessungen
verwenden ausschließlich nachgelagerte Auswertungen.

## Manifest und Integrität

* [Ursprung](../manifests/runs.json.gz) speichert pro Serie den damaligen
  Git-HEAD der drei Repositories, SHA-256 des gebauten Programms, Compiler,
  CPU-Backend, Quellhashes, Grenzen, Arbeiterzahl und alle beabsichtigten
  Konfigurationen. Für jeden Lauf stehen die Hashes von Eingabe, Ablauf,
  Spikes, kompletter nativer Ergebnismenge und ggf. Checkpoint daneben.
  Die Eltern-IDs stammen aus LR-0073. Die neuen Quellen lagen bei der
  Erhebung im Arbeitsbaum. Ein Checkout allein dieser IDs enthält die
  Untersuchung nicht.
* [Wiederholung](../manifests/replay.json.gz) enthält für jede Serie die
  gemeine Menge getesteter Fälle und die erneuten Build- und Quellhashes
  einschließlich `retina.rs`. [Zustandsdaten](../manifests/audit.json.gz)
  ordnen jedem Lauf die vollständig aufgelöste Konfiguration, Kosten und
  Zustandsbilanzen zu. Die FNV-1a-Fingerabdrücke dienen zur Diagnose
  identischer Abläufe. Sie ersetzen weder eine kryptographische Signatur
  noch einen Beweis gleicher Zustände. Für den nativen Ausgabevergleich
  werden die zusätzlichen Bilanzfelder separat behandelt. Die JSON-Hashes
  beruhen auf sortierten Schlüsseln ohne Leerraum. Die Serde-Darstellung
  bleibt versionsgebunden.
* [Referenz](../manifests/reference.sha256) bindet alle 13 CSV-Dateien.
  [Abbruchprotokoll](../manifests/aborted.json.gz) enthält Konfiguration
  der verworfenen Kontrastserie und 24 Fehler einschließlich Prozessdaten.
  Die anderen 480 Fälle dieses Versuchs werden nicht doppelt ausgewertet.
* [Bank](../results/bank.json.gz) enthält vier Serien 71–74 mit je 36
  Ereignissen im Format `changes = [[Pixelindex,[ΔR,ΔG,ΔB]],...]` und
  `compact` für die alte Verdichtung. [Nachweise](../results/evidence.json.gz)
  enthalten Aufnahmebedingungen, Hashes von Bildern, Aktionsjournal, Uhr
  und Video. Die ersten 30 Einträge sind je fünf Ansichten für sechs
  Zeichen. Es folgen zwei Paare und vier isolierte Partner mit Leerzeichen.
  Die Rohaufnahmen bleiben lokal.
* Das lokale Archiv enthält pro Lauf `ID.json.gz` mit Aktionsfolge, Reizindex,
  Tags, relativen Spikezeiten in µs, Neuronen-IDs, Strömen, Kontaktzahlen
  und Anfangs- und Endgraphmessungen. Die beiden binären E00-Checkpoints
  liegen unter `small`. Für fortgesetzte Messungen gehören das Eingabejournal
  und die Position im Ablauf zum Checkpoint. Ein Standalone-Checkpoint
  enthält keine absolute Bildschirmhistorie.

## Auslese und Einheiten

| Tabelle | Felder und Nenner |
|---|---|
| [Einzelereignisse](../results/trials.csv.gz) | Physische Lernfenster und Diagnosezweige. `A` zählt geänderte skalare RGB-Adressen, `pixels` die Orte. `contrast` ist die Summe absoluter Pegeldifferenzen. `contacts` zählt nichtleere Eingangsimpulse, `charge` den aggregierten skalierten Strom. `peak_bin` zählt maximal exakt zeitgleiche Spikes. `latency_us` ist relativ zum Bild, −1 bedeutet fehlende Antwort. Fünf fraktionale Spikezahlen beziehen sich auf alle Zellen im Messfenster. Numerische Trialdaten sind portabel. Die einzelnen SHA-256-Werte je Stufe liegen zusätzlich lokal vor. |
| [Läufe](../results/scores.csv.gz) | `P` Orte, `R` skalare Adressen, `bits` pro Kanal. `n` und `s` Start, `actual` und `final_s` Ende. `degree_min/max` realisierter Endgrad. `reached` strukturell erreichbare Messzellen, `first_path_us` nominal kürzeste Leitung. `spikes_sha` bindet alle Spikezeiten. `cpu_us`, `wall_us` pro Prozess, `peak_kib` Prozesshöchstwert laut wait4 einschließlich Startaufwand, `sim_us` nur die fortgesetzte Hauptzeit. |
| [Bedingungen](../results/summary.csv) | Zählwerte summieren sich über die Läufe. Für 6 Klassen × 3 Testansichten gilt `queries = 18 · runs`. `known` hat 12, `novel` 6 Möglichkeiten je Lauf. Die letzten zwei Klassen kommen nur in diagnostischen Zweigen vor. `moved`, `perturbed` und `background` bezeichnen Ansicht 2, 3 und 4, je sechs Fälle. In Debian entsprechen sie Verschiebung, Kombination aus Schrift und Zoom sowie Fettdruck mit Verschiebung. `baseline` gegen `pre_n` nur Ansicht 2 vor Lernen. `bin1/2/4/8`, `count`, `first` sind Trefferzahlen. `accuracy`, `lo`, `hi` sind Anteil und 95%-Intervall. `benefit`, `tlo`, `thi` geben die gepaarte Differenz vier gegen einen Abschnitt an. |
| [Verwechslungen](../results/confusion.csv) | `choice` −2 ist still, −1 ist Gleichstand. Fehlende Kombinationen haben Anzahl null. Kosinuswerte mit Differenz höchstens 10⁻¹⁰ gelten als gleich. Jeder Fehler bleibt im Nenner. |
| [Gedächtnis](../results/memory.csv.gz) | Vier Bild- und Kopieproben je Zeitpunkt vor A, nach A, nach Ruhe, nach B. `early_A` zählt zunächst alle korrekten A-Fälle, auch schon vorher richtige. Erwerb erfordert zusätzlich Ausschluss früherer Identitäten. `retained` ist die Schnittmenge der A-Erfolge nach A und B. Leere Retention ist undefiniert. `new_B` schließt Treffer vor B aus. |
| [Kontext](../results/attention.csv) | Zwei Doppelreize je Netz und Aufnahme. `strict` bewertet die Referenz mit Umkehr bei vertauschter Kopie sowie Gegenproben ohne begleitende Kopie und nur mit Motorreiz. `switches` in den Summen ist die schwächere, unkorrigierte Zahl der Richtungswechsel. |
| [Regionen](../results/regional.json.gz) | Pro Zustand fünf Zellmassen, hemmende Zellmassen, lokale Spuren und gerichtete 5 × 5 Matrizen für Kontakte, hemmende Kontakte, summierte Stärke und gewichtete Verzögerungen in µs. Bei normierter Partition summieren sich die beiden Hauptbilanzen auf die tatsächlichen Zell- und aktiven Kontaktzahlen. |
| [Effekte](../results/effects.csv) | Angegebene Gruppe minus Referenz bei identischen Netz- und Reizindizes. `activity_match` prüft Stille, Sättigung und mittlere Belegung im ausgewerteten Kollektiv. Der separate Erfolg der Kalibrierung steht in [matching.json](../results/matching.json). |
| [Modelle](../results/fits.json) und [Vorhersagen](../results/predictions.csv) | Leistung, Aktivität, Zahl gelesener Codes, Erwerb, Latenz und Ressourcen. `residual` ist Beobachtung minus Prognose. Konfidenzintervalle der Modellmittel erfassen allein Unsicherheit aus der Kalibrierung. |

`different_*` summiert verschiedene Codes innerhalb jeder Ansicht.
`collisions` zählt die über den ersten Vertreter einer Äquivalenzklasse
hinausgehenden Fälle. Die Zahl ungeordneter kollidierender Paare wäre ein
anderes Maß. Die mittlere Hamming-Distanz verwendet 45 Paare pro Lauf.
Die effektive Dimension ist tr(K)² / tr(K²) der zentrierten Gram-Matrix
der 18 Rasterantworten. Bei Nullkovarianz bleibt sie leer. Die
Zusammenfassung mittelt nur definierte Werte. `defined_dimension` gibt
deren Zahl an. `p90_us` verwendet das empirische 90%-Quantil auf allen
Proben und 12.001 µs als Zensurwert außerhalb des Fensters. Der Fit
`late90_us` modelliert dagegen Mittelwerte der Quantile einzelner Läufe.

## Lokale Ablage und Fassungen

Für die hier beschriebene Messung lautet der relative Pfad ab dem
gemeinsamen Projektordner
`Messungen/Beobachtung/20261212/DebianEntwicklung/NSCRD-01/`.
Der Ordner dieser Debian-Serie begann am 12. Dezember, der NSCRD-Lauf
fand am 15. Dezember statt. Die Eingabejournale und Einzelbilder liegen
unter `guest`, die Ergebnisse in den nach Serien benannten Unterordnern,
die technische Wiederholung unter `audit` und die verworfenen Erstversuche
unter `attempt`. `reference`, `recheck73` und `pinned/reference` enthalten
die Referenzmessungen vor der Änderung, danach und aus Git-Archiven.
Die Dateien in `results` im Repository reichen zur Auswertung und zum
Replay ab der Kameraänderung. Für ein erneutes Kodieren der vollständigen
Bilder ist das lokale Aufnahmeverzeichnis nötig.

Die Erstläufe und ihre Wiederholung stammen aus aufeinanderfolgenden
Entwicklungsständen. Die Wiederholung ergänzt einen unabhängigen
Zustandsfingerabdruck. Darauf folgten Formatierung, Prüfskripte und
eine äquivalente Schreibweise des Geradheitstests im Wachstumscode.
Alle 72 Wachstumsarme wurden nach dem letzten Rust-Eingriff nochmals
gegen ihre Sollhashes geprüft. Die Prüfsummen in den Laufmanifesten
beziehen sich immer auf den damaligen Stand. Die Listen
`manifests/sources.sha256` und `manifests/data.sha256` binden die
ausgelieferte Fassung. Der erste Pfad bezieht sich auf den gemeinsamen
Projektordner, der zweite auf `neural_scaling`.
