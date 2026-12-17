# Frühe Motorwahl mit erworbener Wirkungsvorhersage

Die optionale Vorhersagezulassung bestand die registrierte Vieranschlussprüfung in **6/6** gekreuzten Vorgeschichten. Der direkte Frühweg erreichte **4/6**, eingefrorenes Lernen **0/6**. Beide gelernten Varianten riefen alle erwarteten signierten Wirkungsmengen in **12/12** Proben ab und verzögerten jeweils ausschließlich den Rückweg. Der Unterschied lag in den konkurrierenden Anschlüssen ohne vorhergesagte Wirkung. Solche Anschlüsse erhielten mit direktem Frühweg in **12/12** Proben einen frühen Motorimpuls und mit Vorhersagezulassung in **0/12**. Ihre spätere native Anregung erreichte weiterhin in allen zwölf Proben das Quorum. [Vorabplan](FORECAST_VOTE_PLAN.md) · [Native Raster](results/forecast_vote.json.gz) · [Auswertung](results/forecast_vote_summary.json)

| Vieranschlussbedingung | Vollständige Paare mit selektiver Verzögerung | Wirksame Entscheidungen | Exakte Wahl des zweiten Nachbarn |
| --- | ---: | ---: | ---: |
| Direkter Frühweg | 4/6 | 8/12 | 4/12 |
| Frühe Vorhersagezulassung | 6/6 | 12/12 | 6/12 |
| Vorhersagezulassung bei eingefrorenen Gewichten | 0/6 | 8/12 | 2/12 |

Beim Schnitt der opponenten Motorverbindung gingen in der gelernten Vorhersagevariante vier der zwölf Entscheidungen auf dem Rückweg zurück. Die übrigen acht wechselten weiterhin sichtbar zu einer anderen Ansicht. Die primäre Prüfung zählt bei mehreren möglichen Fortsetzungen eine tatsächlich wirksame Wahl abseits des Rückwegs. Die Probe auf exakte Wahl des jeweils zweiten Nachbarn bleibt separat.

Mit `init.early_vote_requires_forecast: true` nutzt der Motoranschluss einen nativen Bereitschaftsspike nach seiner eigenen Wirkungsvorhersage. Erst die Koinzidenz aus Bereitschaft und Vorbereitung löst die frühe Anregung aus. Ein Anschlag ohne Vorhersage bleibt über die bisherige späte Anregung bei Vorbereitung plus 20.000 µs zugänglich. Der Standardwert `false` verwendet den direkten Frühweg. Jede Vieranschlussschaltung hat **11.165 Zellen und 1.208.092 Kontakte**. Zwischen den Bedingungen werden vorhandene Verbindungen aktiviert oder deaktiviert. Alle übrigen Leitungen, einschließlich der Rückweghemmung und der späten Anregung, bleiben gleich. `ready_us` enthält den Zeitpunkt des nativen Bereitschaftsspikes je Anschluss.

Mit dem voreingestellten direkten Frühweg reproduzierte der erweiterte Host sämtliche nativen Antworten aus den sechs archivierten Zweianschlussverläufen. Die Initialisierung weist die zusätzlichen Zellen und Kontakte aus, und die Proben enthalten zusätzlich `ready_us`.

Die beiden zuvor nicht in der umfassenden Twin-Matrix verwendeten Nachbarpaare wurden mit drei weiteren Netzstarts im ursprünglichen Leseraum geprüft. Der Befund betrifft die Auswahl an den beiden erlernten Ausgangsbildern. Die Zunahme unterschiedlicher entdeckter Ansichten im Dauerbetrieb und die Übertragung auf andere Darstellungen brauchen eigenständige Messungen.

```bash
CARGO_TARGET_DIR="$PWD/target" cargo build --offline --locked --release --manifest-path action_effect/affordance_native_opponent/Cargo.toml
python3 -B -m action_effect.affordance_native_opponent.forecast_vote verify
python3 -B -m action_effect.affordance_native_opponent.forecast_vote replay
```
