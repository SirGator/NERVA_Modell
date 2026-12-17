# Bewegungskontext aus örtlicher Aktivität

Die lokale Aufteilung verringerte Mehrfachrouten im wiederverwendeten
Blender-Archiv. Das gemeinsame Erfolgskriterium wurde verfehlt. Der intakte
Kontextarm trennte die Schrittgrößen in 14 von 16 gepaarten Bildfolgen und
leitete 905 von 5.427 Trägern mehrfach weiter. Die entsprechende Quote von
16,7 % lag über den vorab verlangten 10 %. Die örtlich zusammengefasste,
gleich große Kontrolle trennte 15 von 16 Folgen, hatte aber 29,1 %
Mehrfachrouten. [Vorabplan](PRIOR_CONTEXT_PLAN.md), [Messwerte und Prüfsummen](prior_context_results.json.gz)

| Bedingung | Strikte Größenordnung / 16 | Kurze Schritte mit beiden Bildfeldern / 16 | Lange Schritte mit beiden Bildfeldern / 16 | Mehrfach geroutet |
| --- | ---: | ---: | ---: | ---: |
| Lokale getrennte Kontexte | 14 | 14 | 14 | 905 / 5.427 (16,7 %) |
| Lokaler Vergleich mit zusammengefasstem Zugriff | 15 | 15 | 15 | 1.686 / 5.795 (29,1 %) |
| Vergleich aus dem Nachbarfeld | 8 | 9 | 10 | 793 / 4.023 (19,7 %) |
| Frühere Drei-Zustands-Regel | 16 | 16 | 16 | 2.205 / 6.375 (34,6 %) |

Die drei neuen Arme haben jeweils 182.892 Zellen, 673.620 Kontakte und 40
Ortsfelder. Das frühere Modell verwendet ein anderes Budget und dient als
deskriptive Referenz. Die Auswertung nutzt in allen neuen Armen dieselben
96 Erwerbsepisoden und dieselben 32 physischen Folgen für 16 Paarentscheidungen.
Je Paar sind die ersten beiden Reizfolgen für den kurzen und langen Schritt
exakt gleich. Die beiden Tiefenanordnungen lieferten im intakten Kontextarm
je sieben von acht korrekten Paarentscheidungen. Die späten Bildantworten
blieben in allen Kontrollen gleich. Dieselben 32 Frühantworten entstanden
auch ohne Zustellung des dritten Bildes.

In den 32 Folgen erhielten 478 Feldgelegenheiten örtliche verankerte
Aktivität. Davon meldeten 258 einen langsamen und 80 einen schnellen
Überschuss, während 140 stumm blieben. Die Vergleichszellen selbst erhielten
in den drei Varianten dieselben Signale. Im intakten Arm fehlte bei zwei
Paaren jeweils ein Bildfeld sowohl beim kurzen als auch beim langen Schritt.
Die Zusammenfassung der Lernpfade blieb bei einem dieser Paare stumm und
erhielt das andere. Der geringere Anteil mehrfacher Routen geht daher mit
weniger räumlich nutzbaren Antworten einher. Der Datensatz wurde in der
vorigen Reihe bereits ausgewertet. [Frühere Varianten und Bildarchiv](https://github.com/SirGator/NERVA_Modell/tree/8c890c2d92f223b6a9ee6acb90418ff1f1907d2e/research/action_effect/active_blender/debian_viewport/parallax/step_transfer/results)

## Native Prüfung und Reproduktion

Im synthetischen Test erhält ein gemeinsamer Träger dieselbe Motorkopie.
Bei vier langsamen und acht schnellen lokalen Ankünften wird er nach `+1`
geroutet. Bei acht langsamen und vier schnellen wird er nach `+2` geroutet.
Vier Ankünfte je Gruppe reichen für keine Freigabe. Der Arm mit zusammengefassten
Lernpfaden liefert für den gemeinsamen Träger in beiden Fällen dieselbe
Prognose. Die intakten Prüfungen behalten alle eindeutigen Feldphasen bei
null Mehrfachrouten. Acht historische Aufträge reproduzierten ohne
Kontextoption dieselbe native Ausgabe bytegenau.

Die drei Kontextarme erweitern den JSON-Auftrag `architecture: "cohort"`
mit `evidence: "three_state"` um `context: "local"`, `"collapsed"` oder
`"permuted"`. `context_audit` meldet pro Feld die tatsächlich angekommenen
langsamen und schnellen Träger und die native Entscheidung. `null` umfasst
gleiche oder hinreichend nahe Aktivität und vollständige Stille. Die
[Auswertung](prior_context.py) hält den physischen Archiv- und Binärhash fest.
Das Argument `--verify-against` erlaubt die unabhängige exakte Wiederholung.

Im Verzeichnis `local_motion/parallax_forecast` der Rust-Quellen, mit der
oben verlinkten Datenquelle als `DATA_REPO`:

```bash
data="$DATA_REPO/research/action_effect/active_blender/debian_viewport/parallax/step_transfer/results"
PYTHONPATH="$DATA_REPO/research" python3 -B prior_context.py \
  --archive "$data/observations.json.gz" --reference "$data/evidence.json" \
  --binary "$host" --output "$neue_ausgabe" --verify-against prior_context_results.json.gz
```
