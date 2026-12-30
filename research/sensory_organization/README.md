# Sensory · Hemisphären, Regionen und innere Verschaltung

[Vier Regionsfunktionen im Experiment](../REGIONEN_TEST.md) ·
[Welche Regionen und Gewebe braucht NERVA?](../REGIONEN_UND_GEWEBE.md) ·
[Kleinhirn und Zeitsteuerung](../KLEINHIRN_MATHEMATIK.md) ·
[Erreichbarkeit im Kern mit Lean-Beweisen](../sensory_model/region_paths.md)

[Ergebnisse vom Sensor bis zum regulären Modell](../sensory_model/forschung.md) ·
[Lerninterferenz in 672 visuellen Schaltungen](../sensory_model/visual_hemispheres.md)

Was trägt die Aufteilung eines NERVA-Netzes dazu bei, eine visuelle
Zuordnung zu lernen und während einer zweiten Übung zu behalten?
Die erste Messung bestimmt, welche Unterschiede den Graphen erreichen.
Das [lokal ausführbare Modell](../sensory_model/README.md) verbindet
Vorstufe, zeitliche Auswahl und Motorik. Es lässt sich trainieren,
speichern, erneut prüfen und weitertrainieren.

[Aufnahmen und bestehender Sensor](../sensory_field/README.md) ·
[Prüfer](inputs.py) · [Einzelwerte](results/inputs.json) ·
[Erste Lernversuche](development.md) · [Reihenfolge und Vorimpuls](priming.md) ·
[Innere Kontaktstärke](recruitment.md) · [Offene Suche](survey.md) ·
[Prüfplan](PLAN.md) · [Ergebnisse auf 48 Starts](confirmation.md) ·
[Zwei zusätzliche Regionen](regions.md) ·
[Plan für regionale Laufzeiten](TIMING_PLAN.md) · [Intervention auf 40 Starts](timing.md) ·
[Zwei Bilder in umgekehrter Folge](order.md) ·
[Vollständige Bildpaare](full_frames.md) · [Rückkehr einzelner Antworten](recovered.md) ·
[Wiederlernen in der Vorserie](relearning.md) · [Wiederlernen auf 48 Starts](savings.md) ·
[Verlust an inneren und motorischen Kontakten](interference.md) ·
[Schutz und Kosten für neues Lernen](guards.md) ·
[Abwechselnde Wiederholung](spacing.md) ·
[Reihenfolge auf 40 neuen Starts](order_confirmation.md) ·
[Visuelle Fragen zur ersten und zweiten Position](position.md) ·
[Abstände zwischen Frage und Bildern](lead_time.md) ·
[Handlung und Schweigen bei fehlenden Zeichen](selection.md) ·
[Wechsel beider Fragebilder auf 36 neuen Starts](conditioned.md) ·
[Visuelle Auswahl nach Einzelübungen](temporal.md) ·
[Wechsel von Fragebild, Cursor und Zeitpunkt](visual_limits.md) ·
[Gegenseitige Hemmung bei neuen Fragebildern](competition.md) ·
[Vorhersage bei leerer Zielposition](../sensory_model/regulation.md) ·
[Sensorische Gewöhnung an die Cursorbewegung](foreground.md) ·
[Von der Cursorbewegung zur Handlung](integrated.md) ·
[Rückverbindungen beim Üben und Abrufen](spread.md) ·
[Auswahl der Bildlage bei verschobenen Reizen](alignment.md) ·
[Folgen eigener Handlungen](forecast.md) ·
[Bündelung und Erregung auf 32 neuen Starts](effects.md) ·
[Wie aus Bewegungssignalen Bündel entstehen](formation.md) ·
[Zweite Handlung und Sperrzeit des Auslösers](motor_return.md) ·
[Gelernte Hemmung und motorische Rückkopplung](inhibition.md) ·
[Lokale Entwicklung](local_development.md) ·
[Gepaarte Kontaktgruppen](matched.md) · [Gewichtsänderungen auf einzelnen Wegen](pathways.md) ·
[Wirkung der Lernrichtung auf 40 Starts](path_confirmation.md) ·
[Auswahl durch lokale Zeitmessung](calibration.md) ·
[Lokale Zeitmessung auf 40 neuen Starts](local_time.md) ·
[Größenverhältnisse auf 32 Starts](asymmetry.md) · [Bildbezug nach lokaler Entwicklung](growth_confirmation.md) ·
[Architekturauftrag][arch] · [Gewebeauftrag][tissue]

## Welche Bildwechsel sind wirklich neu?

Die beiden vorhandenen Debian-Aufzeichnungen enthalten je sieben
Ansichten mit neun Buchstaben und Warten. Die archivierten Impulse
wurden durch den [visuellen Sensor](../examples/sensory_field.rs)
und seine [Elektroden](../examples/generalization/electrodes.rs)
erzeugt. Für alle 140 Fälle stimmen die aus den Impulsen unabhängig
berechneten Adressen mit dem Archiv überein. Alle 14 Wartefälle sind
stumm. In jeder Ansicht erreichen die neun Buchstaben neun verschiedene
Mengen von jeweils 24 der 128 Elektroden. Die 24 Impulse treffen
gleichzeitig ein.

Für die erste Folge verwenden wir `i` und `m`, für die zweite `c`
und `x`. Die Referenz sucht je Buchstabe die größte gemeinsame
Elektrodenmenge mit den drei Übungsansichten `base`, `zoom` und
`font`. Nur ein eindeutiger Höchstwert beim richtigen Zeichen zählt.
Diese Rechnung benötigt beim Aufbau der Vergleichsliste die
Zeichennamen. Sie dient ausschließlich der Prüfung des Eingangs.

| Referenzbilder | Prüfaufnahmen | Exakte Wiederholungen | Strikte Treffer auf neuen Mustern | Gleichstand auf neuen Mustern |
|---|---|---:|---:|---:|
| Ruhender Cursor | Ruhender Cursor | 4 | 12/12 | 0 |
| Bewegter Cursor | Bewegter Cursor | 4 | 10/12 | 1 |
| Ruhender Cursor | Bewegter Cursor | 0 | 4/16 | 0 |
| Bewegter Cursor | Ruhender Cursor | 0 | 3/16 | 9 |

Die Verschiebung des Fensters (`move`) liefert innerhalb jeder
Aufnahme für alle vier Zeichen dieselbe Elektrodenmenge wie `base`.
Ein dortiger Erfolg belegt keine Übertragung auf neue neuronale
Eingaben. In `zoom2`, `joint` und `bold` unterscheidet sich jedes
der zwölf Muster von jeder der zwölf Übungseingaben. Beim Wechsel
des Cursors bricht schon die Referenz ein. In `base` teilen sich
`i` und `m` bei ruhendem Cursor sieben, bei bewegtem Cursor 18
von 24 Elektroden. Der Wechsel wird deshalb gesondert ausgewiesen.

Die Aufnahmen sind aus früheren Untersuchungen bekannt. Neue
Initialisierungen liefern weitere unabhängige Netze. Wiederholungen
derselben Bilder liefern keine neuen unabhängigen Bilder. Diese
Untersuchung verwendet die Offline-Archive ohne Zugriff auf den
laufenden Desktop.

## Native Schaltung

Der [Rust-Versuch](../examples/sensory_organization/main.rs) benutzt
eine gemeinsame Ereigniswarteschlange und die vorhandene lokale
Paarplastizität `PairStdp`. Alle Varianten besitzen 640 Zellen und
11.520 Kontakte.

| Bereich | Zellen | Verschaltung |
|---|---:|---|
| Bildeingang | 128 | Jede Elektrode erreicht 30 verschiedene innere Zellen |
| Inneres Netz | 480 | Je acht Bildeingänge und zwölf innere Eingänge. Jede innere Zelle hat zwölf innere Ausgänge. |
| Vier motorische Gruppen | 32 | Pro Gruppe acht Zellen mit jeweils 60 Eingängen, darunter zwölf hemmende |

Der [Generator](../examples/sensory_organization/layout.rs) erlaubt
1, 2, 3, 4, 6, 8 oder 16 gleich große Teile. Ausgetauscht werden
Quellen innerer Kontakte. Je Ziel und Kontaktplatz bleibt das
Vorzeichen fest. 96 innere Zellen sind hemmend. Der Bildeingang
und die motorischen Gruppen behalten bei gleichem Start genau
dieselben Anschlüsse. Die motorischen Zellen besitzen keine
Rückleitung. Sie können daher die eingehenden Wege aus mehreren
Hemisphären zusammenführen, aber keine Reize zwischen ihnen
zurückgeben. Auch bei null Brücken kann ein Bild mehrere Teile
gleichzeitig anregen.

Bei 120, 240 oder 480 Zellen je Teil sind zusätzlich sechs Felder
möglich. Geprüft werden gerichtete Gruppen, Nachbarschichten, ein
Dreierzyklus mit zwei Feldern je Stufe, Randgruppen mit zwei
gemeinsamen inneren Feldern und Auffächerung mit Rückweg. Ein
Wechsel in nur einem Teil erhält die übrigen Teile und alle
Brücken. Die Schaltung legt keine Zuständigkeit für ein Zeichen fest.

Während der Übung folgt einem Bild eine äußere Anregung einer
motorischen Gruppe. In der Prüfung gibt es nur das Bild. Jede Probe
beginnt auf einer eigenen unveränderten Kopie mit ausgeschaltetem
Lernen. Der Bericht hält die Zeit des ersten Spikes jeder der 32
motorischen Zellen fest. Eine Null kennzeichnet das Ausbleiben eines
Spikes. Die Modellzeit folgt Fenstern von je 64 ms. Die Zeit des
letzten Ereignisses kann deutlich davor liegen. Ein kurzer
Funktionstest deckte diese Verwechslung auf. Seit der Korrektur
prüft der Versuch bei jedem Bild die Zahl der abgefeuerten
Elektroden, Mehrfachspikes und den Abschluss aller Ereignisse.

Diese Messung betrifft die neuronale Antwort auf einen Reiz.
Die motorischen Gruppen sind an keine reale Tastatur angeschlossen.

## Nachrechnen

Alle Aufrufe erfolgen aus `NERVA_Modell/research`.

~~~sh
python3 -B -m sensory_organization.inputs --check sensory_organization/results/inputs.json
python3 -B -m unittest sensory_organization.test_inputs
cargo test --locked --offline --release --example sensory_organization
cargo build --locked --offline --release --example sensory_organization
echo '{"seed":29001,"layout":{"parts":4,"bridges":3},"inspect":true}' | target/release/examples/sensory_organization
~~~

[arch]: https://github.com/SirGator/NERVA/blob/e222342894f480a58a395eafdf49954e16548f5a/docs/architecture-research-goal.md
[tissue]: https://github.com/SirGator/NERVA/blob/afe96311a7f57a947e7fbf5961f6738950b5bef2/docs/tissue-research-goal.md
