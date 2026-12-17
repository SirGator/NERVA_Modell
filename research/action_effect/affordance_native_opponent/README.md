# Native Motorwahl mit Vorhersage des Rückwegs

Im vorab festgelegten Leseraum-Test wählten **3/3 lernende Netzstarts** in beiden gekreuzten Vorgeschichten die produktive Fortsetzung, gegenüber **0/3 eingefrorenen Starts**. Ausgangsbild, Gewichte und Motoranschlüsse der beiden Proben waren gleich. Variiert wurde die authentische Spur von `1→2` oder `3→2`. Der lernende Graph rief für Hoch und Runter jeweils exakt 72 beziehungsweise 96 vorzeichenbehaftete Adressen ab. [Vorabplan](PLAN.md) · [Native Raster und Aktionsquittungen](results/observations.json.gz) · [Entscheidung](results/summary.json)

| Vorheriger Weg im Netzstart 95211 | Vorhersage des Rückwegs | Früher Motorimpuls mit Relaisschnitt | Motorimpuls bei aktiver Hemmung | Gewählte Fortsetzung bei aktiver Hemmung |
| --- | --- | ---: | ---: | --- |
| `1→2` mit Runter | Hoch nach `1` | 19.001 µs | 35.001 µs | Runter nach `3` bei 19.081 µs |
| `3→2` mit Hoch | Runter nach `3` | 19.081 µs | 35.081 µs | Hoch nach `1` bei 19.001 µs |

Die Vorhersagespikes traten bei 15.571 oder 15.651 µs auf. Die native Hemmzelle des Rückwegs feuerte danach bei 16.271 oder 16.351 µs. Pro Richtung verschob sich nur der Motorimpuls des Rückwegs um **16.000 µs**. Der Rückweg blieb über die spätere Anregung verfügbar. Bei abgeschnittener Bremse blieb dieselbe Vorhersage aktiv. Ohne quittierte vorherige Aktionskopie aktivierte die sensorische Spur keine Spurenzelle. Der normale Strom aus `propose` und `feedback` wurde im selben Test mit echtem archiviertem Folgeeffekt durchlaufen.

## Lokale Zeitfenster und Gültigkeit

Der technische Zweianschlussgraph hat **6.539 Zellen und 603.656 Kontakte** in allen Vergleichsarmen. Jeder Kandidat hat eigene Vorhersage-, Vergleichs- und Motorzellen. Die signierten Rezeptoradressen und ihre Gegenadressen sind einheitlich verdrahtet. Die Gewichte zwischen tonischer Koinzidenz und den kandidatspezifischen vorzeichenbehafteten Empfängern entstehen unter der lokalen Regel. Die Motorphase liest ausschließlich native Zeitpunkte aus. Ihr anfänglicher zeitlicher Vorrang pro Anschluss wird einmal aus dem Netzseed gezogen.

Der verzögerte tonische Spike und die Motorkopie der Vorbereitung bleiben einzeln unter der Schwelle der Koinzidenzzelle. Die früheste tonische Ankunft im nächsten Fenster liegt über zwölf Zeitkonstanten nach den vorherigen Eingängen. Vorhersagen passieren eine weitere native Koinzidenz zum Zeitpunkt der Vorbereitung. Die spätere Lernabschlussaktivität passiert dieses zweite Fenster nicht. Dadurch bleiben Tonus, Vorbereitung und der durch tatsächliche Ausführung und Wirkung qualifizierte Erwerb zeitlich getrennt. Das ursprüngliche Problem einer vorzeitigen tonischen Ausgabe wird an seiner Quelle adressiert. Die Proben ohne tonischen Eingang waren stumm, und die gemessenen Vorhersagen lagen nach der Vorbereitung und vor dem ersten Motorimpuls.

Die Ergebnisse betreffen eine gezielt erlernte Zwei-Aktions-Situation und archivierte tatsächliche Bildänderungen. Bei vier Aktionsanschlüssen kann ein dritter Kandidat mit früherem Motorimpuls die Wahl bestimmen. Der seitliche Eingriff verlangsamt den vorhergesagten Rückweg. Auswahl unter mehreren übrigen Handlungen, robuste Nutzung in unabhängigen physischen Aufnahmen und anhaltende Exploration erfordern eigene Vergleiche.

## Host-Protokoll

Die [optionale frühe Vorhersagezulassung](FORECAST_VOTE.md) nutzt denselben Host und ergänzt ein lokales Bereitschaftssignal vor dem Motorimpuls.

Der Host verarbeitet eine JSON-Zeile pro Anfrage. Sensorpakete sind sortierte eindeutige Paare aus Mikrosekunden und signierter Adresse zwischen 0 und 383. Die angegebenen motorischen Indizes sind außerhalb des Gewebes an tatsächliche Tasten gebunden.

| Anfrage | Inhalt |
| --- | --- |
| `init` | `seed`, `learning`, `relay`, optional `ports` von zwei bis vier |
| `experience` | `tonic`, bestätigter `motor`, `pulses` für kontrollierten Erwerb |
| `propose` | `tonic`, nutzt den aktiven Zustand und die letzte tatsächliche Wirkung |
| `feedback` | `motor` für quittierten Vorschlag oder `"wait"`, tatsächliche `pulses` |
| `probe` | `tonic`, optional `trace` mit vorherigem `trace_motor` und optional `relay` |

Eine `probe` verwirft den Diagnosezweig einschließlich seiner lokalen Zustände. Ohne überschriebenen Vorgänger nutzt er die letzte quittierte Aktion. Eine explizite Spureingabe erreicht die nativen Spurenzellen über denselben Weg. `relay: false` schaltet in der Probe ausschließlich die Verbindung vom opponenten Knoten zur Motorzelle ab.

## Reproduktion

Aus `research`:

```bash
CARGO_TARGET_DIR="$PWD/target" cargo test --offline --locked --release --manifest-path action_effect/affordance_native_opponent/Cargo.toml
CARGO_TARGET_DIR="$PWD/target" cargo build --offline --locked --release --manifest-path action_effect/affordance_native_opponent/Cargo.toml
python3 -B -m action_effect.affordance_native_opponent.study verify
python3 -B -m action_effect.affordance_native_opponent.study replay
```
