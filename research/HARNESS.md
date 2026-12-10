# Gemeinsamer Forschungs-Harness

Stand **05.11.2026**. Der Harness ergänzt den bestehenden Research-Runner um
gemeinsame Versuchsplanung, fünf Analyseverfahren, ein Verhaltensarchiv und
Forschungsgedächtnis. Die bisherigen Protokolle verwenden den Rust-Adapter
`m0_selection`. Zusätzlich bindet der [sensomotorische Größen-/Umweltadapter](SENSORIMOTOR.md)
jetzt das bestehende Modell mit eigenem Profil `sensorimotor_size` ein.
Die Python-Schicht verwendet ausschließlich die
Standardbibliothek. NERVAs neuronale Regeln werden nicht geändert.

## Start

Vom Projektverzeichnis `DSVLM`:

```bash
# Vollständiges Protokoll prüfen und speichern, ohne neuronale Simulationen:
./NERVA_Modell/research/run.sh research-plan NERVA_Modell/research/config/research_smoke.toml

# Alle fünf Verfahren und getrennte Abschlussvalidierung ausführen/fortsetzen:
./NERVA_Modell/research/run.sh research NERVA_Modell/research/config/research_smoke.toml

# Vorhandenen vollständigen Lauf verifizieren und Katalog/Karten neu erzeugen:
./NERVA_Modell/research/run.sh research-report NERVA_Modell/research/config/research_smoke.toml

# Größeres Einstiegsprotokoll: Morris und 4×4-Parameterkarte:
./NERVA_Modell/research/run.sh research NERVA_Modell/research/config/research_screening.toml
```

Ohne `--output` liegt das Archiv unter `research/results/<research.name>/`.
`--output /tmp/nerva-forschung` wählt einen anderen Ordner. Ein geänderter
Programmstand oder ein anderes Protokoll benötigt einen neuen Ordner.
`--binary <pfad>` verwendet eine vorhandene Research-Binärdatei.

Die bisherigen Befehle `plan/run/report` und `select-plan/select/selection-report`
bleiben eigenständig nutzbar. Ihre Auswahllogik wird nicht umgeschaltet.

## Ressourcenmessung

Ein erfolgreicher nativer Aufruf von `./run.sh run ...` legt eine
JSON-Messung unter `resource-usage/` im Laufordner ab. Das Protokoll
erfasst die Dauer des Aufrufs sowie Wallclock-Zeit, User- und
System-CPU-Zeit und den maximalen Prozess-RSS getrennt für
den Cargo-Aufruf und den nativen Runner. Mit `--binary` ist
der Wert für den Build `null`. CPU-Zeiten stammen aus der
Prozessabrechnung des Betriebssystems, der RSS-Wert ist in Bytes
angegeben. Auf Plattformen ohne unterstützte Messung tragen die
betroffenen Felder `null`.

Die Messung umfasst jeweils einen Runner-Aufruf einschließlich
seiner Wiederholungen und Ausgaben. Beim Fortsetzen entsteht eine
weitere Messdatei desselben Manifests. Die Feldzahl
`trials_in_manifest` gibt den Umfang des Plans an. Ein
Fortsetzungsaufruf kann seine Rohdaten aus früheren Aufrufen
übernehmen. Manifest- und Binärhash verbinden die Messung mit
dem Versuch. Die Kennzahlen der Simulation und die Replayprüfung
lesen die Ressourcendateien nicht ein.

## Nativer Abruf im 4×8×4-Netz

`recruited_native_baseline` führt Paar-STDP im nativen 4×8×4-Netz aus.
Der Runner vergleicht je Seed das normale Training mit eingefrorener
Plastizität, zeitlich getrennten Paarimpulsen und deaktivierter
Gewichtsnormalisierung. Die Abfragen verwenden eingefrorene Netzkopien.
Die [Entwicklungs-](config/recruited_native_dev.toml) und
[Validierungskonfiguration](config/recruited_native_validation.toml)
haben disjunkte Seeds und verlangen deterministische Wiederholungen.

```bash
./run.sh run config/recruited_native_dev.toml
./run.sh run config/recruited_native_validation.toml
```

`recruited_native_protected` prüft zusätzlich die lokale Rekrutierung mit
Abdeckung aller aktiven Afferenzen und lateraler Hemmung. Die Kontrollen
testen Überlappung, Einzelzellpools, eingefrorene Plastizität und zeitlich
getrennte Paarimpulse auf gepaarten Seeds. Die Auswertung prüft die beobachteten
Spike-Muster und bildet das Erwerbskriterium aus unveränderten alten Abrufen
und neu positiven Gewichten entlang eines weiteren Pfads.

```bash
./run.sh run config/recruited_protected_dev.toml
./run.sh run config/recruited_protected_validation.toml
```

`recruited_native_temporal` prüft dieselben Abruf- und Erwerbskriterien
bei zeitversetzten Paarpulsen. Ein lokales Fenster von `200 µs` sammelt die
Afferenzen bis zur Auswahl des Gewinners. Gepaarte Zusatzkontrollen
verwenden exakte Zeitstempelentscheidung oder einen Abstand von `201 µs`.

```bash
./run.sh run config/recruited_temporal_dev.toml
./run.sh run config/recruited_temporal_validation.toml
```

`recruited_native_regulation` kombiniert die vorhandene lokale Homöostase
mit moderater synaptischer Depression. Die Kontrollarme schalten beide
Mechanismen einzeln und gemeinsam ab, prüfen starke Depression und
vergleichen eingefrorene und zeitlich getrennte Lerndurchläufe. Das Archiv
enthält die tatsächlich geschwächten Synapsen und die beobachteten Änderungen
des intrinsischen Stroms und des strukturellen Antriebs.

```bash
./run.sh run config/recruited_regulation_dev.toml
./run.sh run config/recruited_regulation_validation.toml
```

`recruited_native_development` startet mit leerer Synapsentabelle und
prüft Wachstum und Pruning im zeitversetzten Abrufprotokoll. Die lokalen
Wachstumsentscheidungen verwenden Aktivität und homöostatischen Bedarf.
Die Nutzengedächtniskontrolle bewertet stumme Afferenzen, die einen
falschen Teiltreffer sperren. Das Archiv enthält die tatsächlich
gebildeten und entfernten Synapsen jeder Entwicklungsentscheidung.

```bash
./run.sh run config/recruited_development_dev.toml
./run.sh run config/recruited_development_validation.toml
```

`recruited_native_scaling` verwendet dieselbe lokale Rekrutierung und
Entwicklung in Netzen mit bis zu 256 Zellen und vergleicht geblockte,
verschachtelte und zusätzliche wiederholte Präsentationen. Die externen
Abfragen prüfen eindeutige Paar- und Mischreizantworten nach zwei Pausen.
Ein getrennter gepaarter Versuch variiert die Dauer der lokalen Nutzenspur
bei gleicher geblockter Exposition.

```bash
./run.sh run config/recruited_scaling_dev.toml
./run.sh run config/recruited_scaling_validation.toml
./run.sh run config/recruited_scaling_horizon_dev.toml
./run.sh run config/recruited_scaling_horizon_validation.toml
```

Der gepaarte Versuch zur verschachtelten Exposition variiert die
gemeinsame Formation zeitnah aktiver Afferenzen und die Probezeit
frisch gebildeter Kanten. Zeitlich getrennte Sensorspikes und
eingefrorene Gewichtsplastizität dienen als Kontrollen.

```bash
./run.sh run config/recruited_interleaving_dev.toml
./run.sh run config/recruited_interleaving_validation.toml
```

Der Vergleich der Auslöser verschiebt Darbietungsanfänge pro Reiz
und prüft Spike-gesteuerte Formation gegen reizgebundene Prüfpunkte.
Gemeinsame Wiederbesuche prüfen 16 und 32 Sekunden Pruning-Probezeit
bei gleichzeitigem Erwerb von Mischreizen und Wiederholung alter Paare.

```bash
./run.sh run config/recruited_clock_dev.toml
./run.sh run config/recruited_clock_validation.toml
```

Der gepaarte Afferenzbudget-Versuch vergleicht vier mit sechs
Eingängen je Verarbeitungszelle bei gemeinsamen Wiederbesuchen.
Beide Varianten verwenden 32 Sekunden Pruning-Probezeit.

```bash
./run.sh run config/recruited_afferent_budget_dev.toml
./run.sh run config/recruited_afferent_budget_validation.toml
```

Die Konkurrenz bei geteilten Teilreizen wird bei gleicher Gradgrenze
mit festem Rang sowie mit gelerntem Vorrang aus beobachteter
Quellenzahl und Beginn positiver Stütze verglichen.

```bash
./run.sh run config/recruited_established_dev.toml
./run.sh run config/recruited_established_validation.toml
```

`recruited_native_cold` beginnt mit leerem Synapsengraph und führt
die vollständige Reizmenge im ersten Umlauf ein. Beide Reihenfolgen
eines Zweierreizes müssen dieselbe eindeutige Ausgabe ergeben und
einen vollständigen positiven Pfad besitzen.

Die Spike-gesteuerten Varianten installieren den Strukturcontroller
der Rust-Bibliothek. Der Harness sammelt die bestätigten
Kantenänderungen als Beobachtungen. Die frühere reizbezogene
Prüfvariante bleibt als Kontrolle verfügbar.

```bash
./run.sh run config/recruited_cold_dev.toml
./run.sh run config/recruited_cold_validation.toml
```

`recruited_native_retention` mischt die Reizfolge in jedem Umlauf
neu und prüft den Erhalt bis 900 Sekunden. Die Varianten vergleichen
180 Sekunden feste Nutzenspur, 360 Sekunden feste Nutzenspur und
einen lokalen Wechsel auf 360 Sekunden nach bestätigter positiver
Evidenz. Eine eingefrorene Variante kontrolliert die Konsolidierung.

```bash
./run.sh run config/recruited_retention_dev.toml
./run.sh run config/recruited_retention_validation.toml
```

`recruited_native_late_learning` hält aus der anfänglichen
Reizreihenfolge drei Reize zurück. Nach 900 Sekunden ohne Reize
zeigt der Harness ausschließlich die drei zurückgehaltenen Reize,
jeweils zwölfmal. Das Netz muss seine alten Reiz-Ausgangs-Zuordnungen
behalten und für die neuen Reize vollständige positive Pfade zu
bisher unbelegten, jeweils eindeutigen Ausgängen ausbilden. Die
Auswertung verwendet eingefrorene Kopien und bestätigt den Abruf
nach einer weiteren Ruhezeit von 2,4 Sekunden.

Zusätzlich zu den vier Erhaltungskontrollen friert `late_frozen`
die Plastizität und die Nutzenevidenz eines konsolidierten Netzes
erst bei Beginn der zweiten Lernphase ein. Strukturpflege bleibt
Teil des simulierten Netzes.

```bash
./run.sh run config/recruited_late_learning_dev.toml
./run.sh run config/recruited_late_learning_validation.toml
```

`recruited_native_prediction` lernt zunächst Paar- und Mischreize
mit der nativen Strukturentwicklung. Eine zusätzliche
Vorhersagezelle pro Motorausgang empfängt dessen schnelle Kopie.
Anfangs gewichtlose verzögerte Afferenzen verbinden jeden
Motorausgang mit jeder Vorhersagezelle. Die sensorischen Reize
belegen die Motorausgänge während des Lernens. Die Afferenzen
lernen aus den lokalen Spike-Zeiten.

Der Harness zeigt nach dem Erwerb wiederholt dieselbe geordnete,
die umgekehrte oder eine jeweils neu gemischte Reizfolge. Die
Kontrolle `frozen_transition` friert nur die verzögerten
Afferenzen ein. Eine eingefrorene Einzelreizprobe zeigt anschließend jeweils
einen Reiz und zählt Vorhersagespikes vor dem Zeitpunkt, an dem
der nächste Reiz eintreffen würde. Eine passende Ausgabe ist
die schnelle Kopie des vorab beobachteten Motorausgangs des
Nachfolgereizes. Mit blockierten Übergangsafferenzen prüft der
Harness dieselben Eingaben, Motorantworten und schnellen Kopien.

```bash
./run.sh run config/recruited_prediction_dev.toml
./run.sh run config/recruited_prediction_validation.toml
```

`recruited_native_prediction_adaptation` führt im selben Netz
drei Phasen aus. Nach 24 Folgen wechselt die Darbietung auf die
umgekehrte Reihenfolge und dann wieder zurück. Die verzögerte
Afferenz erhält bei einer späteren Ankunft eine lokale
Gewichtszunahme, falls die frühere Ankunft durch die schnelle
Kopie bestätigt wurde. Bei fehlender Bestätigung nimmt das
Gewicht ab. Die Phasenwechsel ändern ausschließlich die
Reizreihenfolge. Im Einfrierkontrollarm wird die Plastizität
der Übergänge zusätzlich beim ersten Wechsel deaktiviert.

Die Kontrolle mit unveränderter Reihenfolge verwendet dieselbe
Regel. Weitere Kontrollen verwenden klassische Paar-STDP mit
LTP oder lokale Bestätigung mit Depression null. Eingefrorene
Proben nach der 1., 4., 8. und 24. Folge jeder Phase prüfen
Reizabruf, erwarteten Nachfolger und Frühantworten bei
blockierter Übertragung.

```bash
./run.sh run config/recruited_prediction_adaptation_dev.toml
./run.sh run config/recruited_prediction_adaptation_validation.toml
```

`recruited_native_generalization` prüft die tatsächliche
Motoraktivität auf eingefrorenen Netzen. Dieselben Sensorpaare
erscheinen mit sechs zurückgehaltenen Zeitabständen innerhalb
und drei außerhalb des 200-µs-Fensters. Einzelreize prüfen
den Teilabruf. Alle nie trainierten Zweierkombinationen aus
den bekannten Sensoren dienen als weitere Kontrolle.

Die Variante `pool_coverage` verlangt im Verarbeitungspool
beim Lernen und Abrufen eine eintreffende Afferenz von jeder
Quelle des Zeitfensters. `coverage_at_probe` aktiviert dieselbe
Regel erst in der Abfragekopie des Referenznetzes. Die
Trainingszustände der gepaarten Abfragekontrolle werden über
ihre Fingerabdrücke abgeglichen. Der feste Hamming-Abstand
zwischen einem eindeutigen Ausgang und einem anderen
gelernten Ausgang beträgt zwei.

```bash
./run.sh run config/recruited_generalization_dev.toml
./run.sh run config/recruited_generalization_validation.toml
```

`recruited_native_recombination` trainiert disjunkte Sensorpaare und
prüft ihre gemeinsame Antwort an den nativen Motorzellen. Der Harness
zeigt jede Kombination erst bei eingefrorenem Lernen. Dreierreize aus
einem vollständigen und einem unvollständigen Paar prüfen die Abweisung.
Die Kontrollarme lassen entweder höchstens einen Gewinner je Pool
zu oder geben nur den Verarbeitungszellen mehrere Gewinner. Ein
weiterer Arm ändert die Regel erst in der Abfragekopie und vergleicht
die Ausgabe beim selben Trainingszustand. Separate A-, B- und
A-dann-B-Läufe prüfen die exakte Superposition der Antwortzahlen.

```bash
./run.sh run config/recruited_recombination_dev.toml --output results/recombination_dev
./run.sh run config/recruited_recombination_validation.toml --binary target/release/nerva-research --output results/recombination_validation
```

`recruited_native_overlapping_recombination` erlernt Zweierreize mit
gemeinsamen Quellen in einer Viererkette und einem Dreieck mit
zusätzlichem Randkontakt. Die Probe enumeriert alle Dreiermengen
und die beiden zusammenhängenden Vierermengen je Gruppe in
beiden Spike-Reihenfolgen. Eine vollständige Enumeration im
Harness bestimmt die irredundanten Abdeckungen. Alle drei Arme
nutzen denselben gesicherten Trainingszustand. Die eingefrorene
Probe schaltet Einzelauswahl, eine disjunkte Greedy-Auswahl
oder die eindeutig erzwungene Abdeckung ein.

```bash
./run.sh run config/recruited_overlapping_recombination_dev.toml --output results/overlapping_recombination_dev
./run.sh run config/recruited_overlapping_recombination_validation.toml --binary target/release/nerva-research --output results/overlapping_recombination_validation
```

`recruited_native_context_prediction` lernt vier Folgen aus zwei
Kontextreizen, zwei aktuellen Reizen und vier Folgereizen. Alle
Motorzellen besitzen denselben Satz kurzer und langer Kandidatenpfade.
Die beiden Pfade tragen den älteren beziehungsweise den jüngeren
Motorimpuls im Vorhersagefenster zusammen. Der tatsächlich eintreffende
Folgereiz liefert nur eine lokale Bestätigung an seiner Vorhersagezelle.
Die Abfragen zeigen den Folgereiz nie. Sie prüfen ungezeigte Abstände,
isolierte Reize, einen weit versetzten Kontext und beide Pfadblockaden
beim selben Gewichtsstand. Die Kontrollen entkoppeln Folge und Kontext
bei gleichen Reizhäufigkeiten oder frieren die Kandidatengewichte ein.

```bash
./run.sh run config/recruited_context_prediction_dev.toml --output results/context_prediction_dev
./run.sh run config/recruited_context_prediction_validation.toml --binary target/release/nerva-research --output results/context_prediction_validation
```

`recruited_native_context_growth` verwendet dieselben vier Folgen,
Abfragen und Kontrollen. Die Vorhersagezellen beginnen nur mit ihren
festen Beobachtungsafferenzen. Ein lokales Beobachtungssignal kann
verzögerte Kandidaten aus zeitlich passenden Quellspikes bilden.
Neue Kandidaten starten bei Gewicht null. Der Harness protokolliert
ihre Anzahl, Verzögerungen und Endgewichte.

```bash
./run.sh run config/recruited_context_growth_dev.toml --output results/context_growth_dev
./run.sh run config/recruited_context_growth_validation.toml --binary target/release/nerva-research --output results/context_growth_validation
```

`recruited_native_context_replacement` begrenzt die Vorhersage-
afferenzen auf einen Kontakt je Ziel und Verzögerung. Nach
dem Erwerb vertauscht eine einzelne abweichende Lernrunde
zwei Folgereize. Auf die Reizpause und eine bestätigende
Runde folgen ein anhaltender Wechsel und der Rückwechsel.
Die drei Arme ersetzen nach drei übereinstimmenden lokalen
Beobachtungen, nach einer Beobachtung oder behalten die
vorhandenen Kontakte bei. Eingefrorene Proben protokollieren
Vorhersagen und Kontaktidentitäten bei intakten Motorantworten.

```bash
./run.sh run config/recruited_context_replacement_dev.toml --output results/context_replacement_dev
./run.sh run config/recruited_context_replacement_validation.toml --binary target/release/nerva-research --output results/context_replacement_validation
```

## Gemeinsame Schnittstelle

```python
propose(context: ExperimentContext) -> ExperimentPlan
analyze(results: list) -> AnalysisReport
```

`contracts.py` definiert diese Verträge. Der Kontext enthält Basisparameter,
Designseed und ausschließlich Explorationsseeds. Ein Plan enthält vollständige
Parameterpunkte und Designmetadaten, etwa Morris-Kanten. Der Scheduler validiert
jeden Punkt über den nativen Runner vor dem ersten neuronalen Lauf. Dieselbe
effektive Konfiguration wird studienübergreifend wiederverwendet; explizite
Koordinaten der jeweiligen Studie bleiben bei der Analyse erhalten.

`planning/backend.py` verwendet die vorhandene `NativeBackend`-Studienausführung
und ergänzt verifizierte Messwerte je Seed/Kontrollgruppe sowie SHA-256 jedes
Roh-Records. Replayprüfung, Hard Gates und Bestätigungsentscheidung bleiben im
nativen Runner beziehungsweise im bestehenden unabhängigen
`evolution/evaluator.py`; die Analyseverfahren können sie nicht lockern.

| Teil | Aufgabe |
|---|---|
| `analysis/sensitivity.py` | Morris-Screening |
| `analysis/phase_mapping.py` | Zweidimensionale Zustandskarten |
| `analysis/causal.py` | Gepaarte 2×2-Mechanismeninterventionen |
| `analysis/robustness.py` | Gepaarte Parameter-Stresstests |
| `analysis/quality_diversity.py` | MAP-Elites auf einem endlichen Parameterraum |
| `planning/experiment_designer.py` | Morris-Trajektorien und faktorielle Designs |
| `planning/scheduler.py` | Prioritäten, Budgetreservierung und native Vorabvalidierung |
| `planning/profiles.py` | Szenariospezifische Kontrollen, Endpunkte, Budgetfaktoren und Bewertungsregeln |
| `analysis/size_environment.py` | Gepaarter Größen-/Rückkopplungsvergleich für `sensorimotor_size` |
| `harness.py` | Ausführung, gemeinsame Ergebnisse, Einfrieren und Bestätigung |
| `research_memory/knowledge.py` | Evidenzverweise, SQLite und regelbasierte Folgeversuche |

## Konfiguration und Budget

Die folgenden M0-Beispiele behalten ihre bisherigen Bewertungsregeln.
Das neue Szenarioprofil hat sechs Kontrollen und zwei native Ausführungen je
Job inklusive Wiederholung; sein konkretes Protokoll steht in
[sensorimotor_sizes.toml](config/sensorimotor_sizes.toml).

Die [kleine vollständige Konfiguration](config/research_smoke.toml) zeigt alle
Verfahren; [research_screening.toml](config/research_screening.toml) konzentriert
sich auf die ersten beiden Prioritäten.

`[research]` enthält Namen, `training_seeds`, `validation_seeds`, `design_seed`
und `max_trials`. Beide Seedmengen müssen eindeutig und disjunkt sein. `[base]`
setzt gemeinsame Parameter einschließlich `retention_delay_us` (Default zwei
Sekunden). `[requirements]` und `[validation]` verwenden dieselben Grenzen und
Prüfungen wie die [externe Selektion](SELECTION.md).

Jede `[[studies]]` hat eine eindeutige `id`, eine `method`, optional `priority`
und verfahrensspezifische `options`. Höhere Priorität kommt zuerst, bei gleicher
Priorität entscheidet die ID. Ein vollständiges Design wird entweder eingeplant
oder mit Begründung zurückgestellt. Ein Morris-Pfad wird nicht mitten in einer
Trajektorie abgeschnitten.

`max_trials` zählt Studienjobs einschließlich aller vier Kontrollen. Vor der
Exploration werden die Kosten von Finalist und Baseline auf den
Bestätigungsseeds reserviert. Ein Studienjob enthält zwei Endpunkte mit
vollständiger Wiederholung, also vier native Trainingsdurchläufe; jeder davon
enthält zusätzlich die bestehenden internen eingefrorenen Proben. Beide
Budgetzahlen stehen im Manifest. Auch die Baseline gehört zum Budget.

Gemeinsame Konfigurationen sparen Jobs. MAP-Elites reserviert konservativ bis
zu `max_evaluations` zusätzliche Konfigurationen. Da seine spätere Auswahl vom
Archiv abhängt, rechnet der Scheduler deren mögliche Wiederverwendung in
nachfolgenden Studien nicht vorab als Ersparnis an. Der tatsächliche Aufwand
kann deshalb unter dem geplanten Maximum liegen. Ungültige Punkte werden auch
in budgetbedingt zurückgestellten Designs abgewiesen.

## Verfahren und Interpretation

**Morris:** `axes` enthalten numerische `min/max`-Grenzen, `trajectories`
liegt zwischen 2 und 64, `levels` ist gerade und liegt zwischen 4 und 20.
Jede Trajektorie verändert jeden Parameter genau einmal; die normierte
Schrittweite beträgt `p/(2*(p-1))`. Der Nenner der Auswertung berücksichtigt
die tatsächlich gespeicherten f32-Parameter. Gemeinsame Seeds reduzieren
Unterschiede durch unterschiedliche Ausgangsnetze. Ausgewertet werden
`mu`, `mu_star` und die Stichprobenstreuung `sigma` über Trajektorien der
seedgemittelten Zielmetrik (`metric`). `sigma` trennt Interaktionen und
Nichtlinearität nicht. Es gibt keine Sobol-Indizes, optimierte Trajektorien
oder Konfidenzintervalle. Kontinuierliche Achsen müssen vom nativen Adapter
als Fließkommaparameter akzeptiert werden.
Methodenreferenz: [SALib Morris-Dokumentation](https://salib.readthedocs.io/en/stable/api.html).

**Phasenkarte:** genau zwei `axes` mit diskreten `values`. Jeder Seed erhält
einen Zustand: `collapse` bei vollständiger Stille bzw. Null-Proberate,
`overactive` bei persistent aktiven Zellen bzw. einer Rate über `max_rate_hz`,
sonst `unstable` bei verletztem Stabilitätskriterium und andernfalls `stable`.
Unterschiedliche Seedzustände ergeben `mixed`. Karten enthalten Scores, Raten
und Gate-Status. SVG und CSV zeigen gemessene Punkte ohne Interpolation.
Die Farben sind operationalisierte Zustandsklassen, kein Nachweis
physikalischer Phasen oder genauer Übergangsgrenzen.

**Kausalvergleich:** vier frisch konstruierte Konfigurationen für
STDP an/aus × Homöostase an/aus mit identischen Seeds. Der Bericht enthält
gepaarte Effekte beider Mechanismen unter beiden Bedingungen und die
Differenz der Differenzen als Interaktion. Die Schalter sind die vorhandenen
Runtime-Schalter. Erfasst werden totale Interventionseffekte einschließlich
nachgelagerter Veränderungen. Die deskriptiven Kontraste sind kein
Bestätigungsnachweis eines isolierten biologischen Mechanismus.

**Robustheit:** ein Basislauf und einzelne Änderungen an den konfigurierten
`axes.values`, jeweils mit denselben Seeds. Standardmetrik ist
`retained_sequence_score`. Berichtet werden seedgepaarte Veränderungen und
Hard Gates. Es sind Parameter-Stresstests auf frischen Netzwerken, keine
Störungen während einer bereits trainierten Episode. Beispielsweise können
sensorische Gewichte, Zeitparameter oder die eingefrorene Retentionsdauer
variiert werden. Ein vom nativen Adapter nicht messbarer Versuch, etwa ohne
auslösenden Cue-Spike, stoppt als Ausführungsfehler; er wird nicht in einen
erfundenen Messwert umgewandelt.

**MAP-Elites:** `axes.values` definieren einen endlichen, vollständig
vorvalidierten Raum mit höchstens 4.096 Punkten. `max_evaluations` begrenzt
besuchte Punkte. Zwei `descriptors` mit `metric/min/max/bins` bestimmen die
Verhaltenszellen; Defaults sind mittlere Proberate und verzögerter Score.
Nur Kandidaten mit bestandenen Mindestanforderungen dürfen Zellen besetzen.
Pro Zelle gewinnt höhere kontrolladjustierte Lernqualität, dann geringerer
Ereignisaufwand, dann die stabile Kandidaten-ID. Werte außerhalb der Grenzen
werden mit Grund ausgeschlossen; die obere Grenze gehört zur letzten Zelle.
Ein gleichverteilt gewählter Archiv-Elternteil erzeugt einen unbesuchten
Nachbarn mit genau einer veränderten Parameterachse. Ohne Archiv oder freie
Nachbarn wird aus den übrigen Punkten gezogen. Es werden keine trainierten
Gewichte vererbt. Referenz: [Mouret und Clune, 2015](https://arxiv.org/abs/1504.04909).

## Exploration, Bestätigung und Forschungsgedächtnis

Auswahl und Analyse sehen ausschließlich `training_seeds`. Vor dem ersten
Zugriff auf Bestätigungsergebnisse wird `frozen-finalist.json` unveränderlich
geschrieben. Ein geeigneter Finalist wird nach maximaler Trainingsqualität,
minimalem Aufwand und stabiler ID festgelegt. Danach prüft die bestehende
Bestätigungsregel ihn einmal gegen die Baseline auf `validation_seeds`.
Ist kein Kandidat geeignet, wird keine Bestätigung ausgeführt. Negative
wissenschaftliche Ergebnisse beenden einen technisch erfolgreichen Lauf regulär.

Diese Abschlussprüfung untersucht **nur den Qualitätsgewinn des Finalisten**.
Sie bestätigt weder Morris-Rangfolgen noch Zustandsgrenzen oder kausale
Wechselwirkungen. Dafür müssen nach der Exploration konkrete Kontraste und
Erfolgskriterien mit neuen, bisher unbenutzten Seeds vorab festgelegt werden.
Über mehrere Protokolle hinweg müssen solche Seedmengen gesondert verwaltet
werden; der Harness prüft deren Trennung innerhalb eines Protokolls.

`knowledge.json` speichert konkrete deskriptive Befunde mit Evidenzpfaden als
`unresolved`. Nur eine bestandene Abschlussprüfung setzt die eng begrenzte
Qualitätsgewinnhypothese auf `supported`. Eine fehlgeschlagene Bestätigung
bedeutet nicht automatisch Widerlegung. Die Speicherschicht speichert keine
frei erfundenen Bestätigungen aus explorativen Vergleichen.

Der erste Forschungscontroller ist regelbasiert: Er priorisiert konfigurierte
Studien, steuert die archivabhängige MAP-Elites-Suche und erzeugt
`next-experiments.json`. Die Vorschläge nutzen Morris-Rangfolgen, unterschiedliche
Zustandsklassen und besetzte Verhaltenszellen. Sie dienen als Eingang für das
nächste explizit konfigurierte Protokoll und werden nicht selbst ausgeführt.
Es gibt keinen Sprachmodell-Agenten oder selbstständig generierte neuronale
Aufgaben. S1/S2-Mutationsraten des bisherigen Selektionsbefehls bleiben fest.

Interferenz, neue Aufgaben, injizierte Störungen, Gedächtnisverlust bei
fortlaufender Plastizität und zusätzliche Zeitmuster-Metriken benötigen weitere
Szenarioadapter beziehungsweise echte Messendpunkte. Die vorhandene eingefrorene
Retentionsprobe wird nicht als Ersatz für diese Fähigkeiten ausgegeben.

## Archiv und Wiederaufnahme

| Pfad | Inhalt |
|---|---|
| `harness-manifest.json` | Protokoll, vorvalidierte Designs, Budgetentscheidungen, native/Python-Quellprüfsummen |
| `source.toml` | Erstes TOML-Original |
| `training/<id>/` | Unveränderte native Studien inklusive JSON/CSV/SQLite und Replaynachweisen |
| `evaluations/<id>.json` | Gates, Messwerte je Seed/Kontrolle und SHA-256 der Roh-Records |
| `reports/<study>.json` | Methodenbefund, Grenzen, Reihenfolge und Evidenzverweise |
| `maps/<study>.svg`, `.csv` | Gemessene zweidimensionale Zustandskarten |
| `frozen-finalist.json` | Festgelegter Kandidat vor Bestätigungszugriff |
| `validation/`, `validation-evaluations/` | Native Bestätigungsstudien und verifizierte Bewertungen |
| `final-result.json`, `research-summary.md` | Eng begrenzte Abschlussentscheidung und Übersicht |
| `knowledge.json`, `next-experiments.json` | Forschungsbefunde und regelbasierte Vorschläge |
| `research.sqlite` | Nach vollständigem Lauf atomar erzeugter Forschungskatalog |

JSON-Protokolle verwenden die vorhandenen SHA-256-Hüllen und unveränderlichen
Schreibprüfungen. Eine Betriebssystemsperre schützt den gemeinsamen Ausgabeordner.
Unterbrochene Läufe rekonstruieren ihre deterministischen Designs und setzen
fehlende native Jobs fort. Die MAP-Elites-Auswahl wird dabei aus denselben
verifizierten Explorationsergebnissen wiederhergestellt. Vollständige Studien
werden vor Wiederverwendung nochmals vom nativen Runner geprüft.
`research-report` verlangt einen abgeschlossenen Lauf und führt keine neuen
neuronalen Trials aus. Nach einem Abbruch sind bereits gespeicherte
Einzelstudien und Berichte lesbar; der Gesamtkatalog entsteht erst am Ende.

Beispiel einer Abfrage über Python `sqlite3` oder ein SQLite-Werkzeug:

```sql
SELECT id, status, claim, evidence FROM hypotheses;
SELECT study, method FROM reports;
SELECT id, json_extract(result, '$.evaluation.eligible') FROM candidates;
```

## Verifikation

Der tatsächlich ausgeführte kleine Beispiellauf vom **04.11.2026** umfasst
18 unterschiedliche Trainingskandidaten und alle fünf Analyseverfahren.
144 Trainingsjobs und 16 Bestätigungsjobs ergeben 160 Studienjobs bzw.
640 native Trainingsdurchläufe inklusive Endpunkten und vollständiger
Wiederholung. Das vorab geplante Maximum liegt bei 168 Studienjobs.
Finalist und Baseline erreichen auf den beiden Bestätigungsseeds jeweils
Qualität 3,0; die Differenz beträgt null und
`held_out_quality_improved = false`. Dieses kleine technische Protokoll
liefert keinen Verbesserungsnachweis. Die anschließende erneute Auswertung
verwendet ausschließlich gespeicherte Trials. Die lokalen Ergebnisse stehen
unter `results/m0_research_smoke/`, einschließlich `research-summary.md`,
`maps/states.svg` und `research.sqlite`.

```bash
python3 -W error::ResourceWarning -m unittest discover -s NERVA_Modell/research/tests -p 'test_*.py' -v
cargo test --offline --manifest-path NERVA_Modell/research/Cargo.toml
cargo clippy --offline --manifest-path NERVA_Modell/research/Cargo.toml --all-targets -- -D warnings
```

Die neuen Tests prüfen bekannte lineare Morris-Effekte, kontrollierte
Interaktionen, Seedunterschiede in Zustandskarten, MAP-Elites-Elternwahl und
Gates, Budgetreservierung, Eingabeprüfung vor Versuchsbeginn, Ausgabe-Locks,
getrennte Bestätigung, Unabhängigkeit der Exploration von Bestätigungsergebnissen,
Wiederaufnahme und manipulierte Berichte/Rohdaten. Der native End-to-End-Test
führt alle fünf Methoden auf echten M0-Versuchen aus.
