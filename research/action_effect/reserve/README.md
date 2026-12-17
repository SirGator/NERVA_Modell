# Kontextabhängiger Abruf · Schwellenreserve

Die unabhängig bestätigte Schwelle **0,84** erhöhte den
vollständigen Kontextabruf von **3/24 auf 15/24**.
Die Änderung galt ausschließlich für die Effektzellen in
eingefrorenen Abrufkopien. Die während des Erwerbs
gebildeten Gewichte und sämtliche übrigen Signalwege
blieben im gepaarten Vergleich unverändert.

## Unabhängige Bestätigung

Der [Bestätigungsplan](CONFIRM.md) legte 0,84 vor der
neuen Messung fest. Sechs neue Netzstarts wurden mit
vier neuen Reizbelegungen gekreuzt.

| Abrufschwelle | Vollständige lernende Sitzungen | Richtige Einzelproben | Stille Einzelproben |
| --- | ---: | ---: | ---: |
| 1,00 | 3/24 | 60/96 | 36/96 |
| 0,84 | **15/24** | **85/96** | **11/96** |

Zwölf gepaarte Sitzungen erfüllten das Kriterium
zusätzlich. Keine zuvor vollständige Sitzung ging
verloren. Der gepaarte Gewinn betrug **50 Prozentpunkte**
mit einem gekreuzt resampelten 95-%-Intervall von
25 bis 75 Prozentpunkten. Vor dem Erwerb und bei
eingefrorenen Gewichten blieben jeweils 0/24
erfolgreich. Neue Fehlabrufe und Spikes in
isolierten Proben traten nicht auf. Bei getrennter
Exposition mit physisch umgekehrter Zuordnung
lieferten dieselben 15 von 24 Paaren die jeweils
korrekten gegenläufigen Antworten.

Das Ergebnis erfüllt das vorab festgelegte
Bestätigungskriterium. Es zeigt nutzbare Reserve
bereits erworbener Zusammenhänge in dieser
Miniwelt. Die Schwellenabsenkung ist eine
fest eingestellte Abrufintervention. Ob eine
lokale Regel die passende Schwelle selbst
erreichen kann, bleibt offen.

[Bestätigungsdaten](confirm/observations.json.gz) ·
[Sitzungspaare](confirm/pairs.csv) ·
[Ergebnistabelle](confirm/summary.csv) ·
[Entscheidung](confirm/decision.json)

## Explorative Auswahl

Im [Vorabplan](PLAN.md) wurde die Schwelle der Effektzellen erst in
eingefrorenen Kopien der Ausgangszustände variiert. Der tatsächliche
Lernverlauf und die 208 Zellen sowie 5.648 Kontakte waren je Fall
gleich. Bei der Abrufprobe schaltete die Motoraktivität die Lampe
physisch. Ihre sensorische Rückmeldung wurde zurückgehalten. Für
jeden Fork waren Ausführung, Aktionskopie und Relais-Spikes exakt
gleich. Nur der Schwellenwert der Effektzellen durfte abweichen.

| Schwelle | Vollständige lernende Sitzungen | Richtige Einzelproben | Stille Einzelproben |
| --- | ---: | ---: | ---: |
| 1,00 | 3/12 | 35/48 | 13/48 |
| 0,92 | 5/12 | 38/48 | 10/48 |
| 0,84 | 7/12 | 42/48 | 6/48 |

Bei der vorab ausgewählten Schwelle **0,92** fehlte eine
vollständige Sitzung für das Erfolgskriterium. Neue Fehlzuordnungen
traten in keiner Variante auf. Die eingefrorenen Netze und sämtliche
isolierten Proben blieben stumm. Nach getrenntem Erwerb mit
umgekehrter physischer Zuordnung ergaben sich dieselben Zählungen
für die jeweils umgekehrten Wirkungen.

Die beobachtete zusätzliche Selektivität bei **0,84** zeigt, dass
ein Teil der bisher stummen Fälle bei den erlernten Gewichten
ausreichende Abrufreserve gewinnen kann. Dieser Schwellenwert war
eine diagnostische Nebenvariante. Ihre Reproduzierbarkeit wurde
anschließend auf der oben ausgewerteten unabhängigen Stichprobe
geprüft.
Der Versuch umfasst zwei technisch ausgelöste Aktionen in der
Miniwelt, vier Netzstarts und drei Reizfamilien.
[Proben und Prüfsummen](results/observations.json.gz) ·
[Tabelle](results/summary.csv) · [Entscheidung](results/decision.json)

## Wiederholung

Aus `NERVA_Modell/research` ausführen.

```bash
cargo build --locked --offline --release --example action_effect -j 2
OPENBLAS_NUM_THREADS=1 python3 -B -m action_effect.reserve.study verify
OPENBLAS_NUM_THREADS=1 python3 -B -m action_effect.reserve.study replay
OPENBLAS_NUM_THREADS=1 python3 -B -m action_effect.reserve.study verify --confirm
OPENBLAS_NUM_THREADS=1 python3 -B -m action_effect.reserve.study replay --confirm
OPENBLAS_NUM_THREADS=1 python3 -B -m action_effect.study replay
```
