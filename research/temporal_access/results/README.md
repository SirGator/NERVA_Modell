# Tabellen zu LR-0075

Alle CSV-Dateien verwenden Dezimalpunkte. `.gz` ist gzip. Zeitwerte sind
Mikrosekunden, Ausnahmen stehen ausdrücklich im Namen. Anteilswerte und
Differenzen liegen in Einheiten von 1, also ist 0,1 ein Unterschied von
zehn Prozentpunkten. Leere numerische Felder bedeuten undefiniert. Die
Rohdaten können mit [verify.sh](../verify.sh) neu erzeugt werden.

## E09b

* `manifest.json.gz` enthält Basiscommits der drei Repositories, SHA-256
  der verwendeten Laborquellen, Pläne und Binärdatei, Hardwarearchitektur,
  Compiler, Bauparameter, Zeitgrenzen und die angeordnete Versuchsliste.
  Die Arbeitsfassung enthielt bereits den neuen Laborauftrag. Der
  Basiscommit allein enthält ihn noch nicht. `migration.json` vergleicht
  den Stand vor und nach Umstellung auf GraphBuilder. Der gemeinsame
  Hash umfasst die JSON-Liste `[id, request_sha, output_sha]` je Lauf in
  Manifestreihenfolge, kompakt kodiert mit `neural_scaling.runner.digest`.
* `runs.csv.gz` hat 1.536 Zeilen. Eine Sitzung wird durch `id` bezeichnet.
  Sie enthält Netzseed, Formfamilie, Vorlauf, Variante, Ergebniszähler,
  Graph- und Zustandsprüfwerte, Reiz-, Auftrags- und Ausgabehashes.
  `state_0` und `state_1` prüfen vor und nach den Anfangsproben auf gleiche
  Zustände, weitere Prüfpunkte liegen nach A, der Ruhe und B.
  `wall_us` und `cpu_us` beziehen sich auf den jeweiligen Kindprozess,
  `peak_kib` ist sein maximaler residenter Speicher, `exit` sein Status.
* `trials.csv.gz` hat 24.576 Kopieproben. `case` ist die Identität
  0–3, `phase` der Prüfzeitpunkt und `primary` markiert die vier
  vorab ausgewählten Proben. `ports` zählt aktive Eingangsstellen vor
  Bildbeginn, `access` und `ms1` zeigen an, ob mindestens eine im ganzen
  bzw. ersten Millisekundenfenster aktiv war. `outside` erfasst irgendeine
  Aktivität außerhalb aller 32 Motorstellen, `first_us` die erste solche
  Latenz ab der Kopie, `after_ms1` die Anzahl dort nach der ersten
  Millisekunde aktiver Zellen. `blank` ist die gleichzeitige leere Kontrolle.
  `choice` und `choice_pre` sind externe Entscheidungen mit laufender
  bzw. anfänglicher Galerie, −2 bei Stille und −1 bei Gleichstand.
  `margin` ist der Abstand des korrekten Kosinuswerts zum besten Rivalen.
* `image` und `both_image` zählen am Bildzeitpunkt aktive Eingangsstellen
  ohne bzw. mit vorheriger Kopie. `lost` und `added` markieren Fälle mit
  mindestens einem verschwundenen bzw. zusätzlichen Mitglied der
  Aktivitätsmenge. Beide können für denselben Fall wahr sein.
  `max_exc` und `max_net` sind die maximalen Zahlen direkter erregender
  Kontakte und die höchsten vorzeichenbehafteten Summen der Amplituden
  an einem Ziel aus Ruhe, `_port` beschränkt auf die 64 Eingangsstellen.
* `all`, `paired`, `control` messen Zugang nach vollständiger, paarbarer
  bzw. kontrollgleicher Unterbrechung der direkten Kontakte.
  `_edges` zählt entfernte Kontakte, `_mass` summiert ungerichtete
  Gewichtsbeträge, `_history` summiert frühere Spikes der Quellen pro
  entfernter Kante, `_cancel` zählt gelöschte ausstehende Ankünfte.
* `images.csv.gz` hat 27.648 getrennte visuelle Prüfungen nach B.
  `fired` zählt aktive Zellen unter den letzten 256. `summary.csv`
  fasst Zähler, Nenner und gekreuzte Intervalle zusammen. `held` bezieht
  sich auf alle zwei A-Fälle, `retention` nur auf die gewonnenen.
  `both` bedeutet mindestens einen gehaltenen A- und einen neuen B-Fall.
  `effects.csv` gibt jeweils gekoppelt 3400 µs minus den genannten
  Vergleichsarm und Vorlauf an. `gates.json` prüft die [Kriterien](../PLAN.md).

## E09c und E09d

* `pairing_manifest.json.gz` und `pairing_runs.csv.gz` erfassen Aufbau,
  Auftrags- und Ausgabehashes und Ressourcen für 768 Sitzungen plus
  256 Neuaufbauten. `pairing_trials.csv.gz` enthält je Sitzung die
  Erfolge der [festgelegten Kontrollen](../PAIRING.md). `first` ist
  0 für X vor Y und 1 für Y vor X im ersten Block. `start_0…3` sind die
  angeforderten Gewichte vor f32-Umwandlung, `end_0…3` die gemessenen
  Endgewichte in der Reihenfolge X→U, Y→U, X→V, Y→V. `gap_D` verlangt
  korrekte Trennung beider Richtungen bei Abstand D, `sync` misst
  irgendeine Antwort bei gleichzeitigem Reiz. `restore` und `flatten`
  prüfen den Neuaufbau mit erhaltenen bzw. vereinheitlichten Laufzeiten.
* `pairing.csv` und `pairing_effects.csv` berichten Anteile und den
  gepaarten Vorteil vollständiger Erfolge über die jeweilige Kontrolle.
  `pairing_gates.json` enthält die Kriterien. `trajectory.csv.gz`
  dokumentiert 4.096 Präsentationen im gekoppelten Arm. `before` und
  `after` summieren die beiden Gewichte zur Zelle mit gleichzeitigem
  Eingang vor und nach der Präsentation. `other_changed` zeigt Änderungen
  des anderen Paars, `first_us` den ersten Ausgangsspike ab Fensterbeginn.
* `transfer_weights.csv` enthält die neuen Endgewichte nach reinem
  Training. `transfer_train_runs.csv.gz` enthält die Prüfwerte dieser
  64 Sitzungen. Die gesonderte [Prognoseprüfung](../TRANSFER.md)
  erzeugt `transfer_check_runs.csv.gz`, `transfer_manifest.json.gz`,
  `transfer_gates.json` und `transfer.csv` mit Prognose, Beobachtung
  sowie den aktiven Ausgangsmengen für XY und YX (2 = U, 3 = V, leer
  bei Stille).
