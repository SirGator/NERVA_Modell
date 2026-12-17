# Nativer Abruf vorzeichenbehafteter Handlungseffekte

Der chronologisch trainierte Graph bestand die vorab festgelegte Auswertung der zwei unterscheidbaren Panels in **5/6** Netzstarts mit **23/24** exakten vorzeichenbehafteten Ausgabemengen. Der eingefrorene und zeitversetzte Erwerb erreichten jeweils **0/6** vollständige Vierersätze. Die reguläre Vorhersage begann bei 22.850 µs, die Ausgabe bei 23.100 µs vor dem Beginn realer sensorischer Effekte. Eine mangelhafte Isolation der tonischen Spur verhinderte den sechsten vollständigen Abruf.

## Auswahl und Auswertung

| Ausgangsbilder | Physische Tasten | Zuordnung in der Raumtabelle |
| --- | --- | --- |
| `2`, `3/1` | Runter, Eingabe | `2 → 3`, `2 → 2/1`, `3/1 → 3/2`, `3/1 → 3/1/1` |
| `1/1`, `2/1` | Runter, Eingabe | `1/1 → 1/2`, `1/1 → 1/1/1`, `2/1 → 2/2`, `2/1 → 2/1/1` |
| `3`, `1/2` | Hoch, Eingabe | `3 → 2`, `3 → 3/1`, `1/2 → 1/1`, `1/2 → 1/2/1` |

Die erste und zweite Zeile bilden die ursprüngliche Vorabregistrierung. Im zweiten Paar ergaben beide Tasten jeweils dieselben vorzeichenbehafteten Träger in den verglichenen Kontexten. Der chronologische Abruf reproduzierte alle zwölf Ausgabemengen dieses Paars. Die Trägermengen erlauben dort keine Unterscheidung der Kontexte. Deshalb verfehlte die ursprüngliche Reihe mit **3/6** vollständigen, unterscheidbaren Vierersätzen ihr Kriterium von mindestens 4/6. [Ursprüngliche Vorabregistrierung](PLAN.md) · [Rohdaten](results/observations.json.gz) · [Auswertung](results/summary.json)

Die dritte Zeile wurde vor Einsicht in native Treffer anhand des physikalischen Eingangscodes separat registriert. Sie erreichte in drei frischen Netzstarts **2/3** vollständige Vierersätze und **11/12** exakte Ausgabemengen. Zusammen mit den **3/3** vollständigen Vierersätzen des ursprünglichen unterscheidbaren Paars bestand sie die getrennte Prüfung. Die beiden Kontrollarme erzeugten zusammen in den qualifizierten Panels null exakte Ausgabesätze. [Registrierung des Ersatzpanels](QUALIFIED_PANEL.md) · [Rohdaten](results/qualified.json.gz) · [Gemeinsame Auswertung](results/qualified_summary.json)

Im Netzstart 95131 erzeugte der tonische Reiz für `1/2` bei 1.837 µs eine Ausgabe mit 159 Adressen, auch in Proben ohne Motor und mit unterbrochener Motorankunft. Bei Hoch waren in der normalen Probe alle 72 erwarteten Adressen zusammen mit weiteren 112 Adressen aktiv. Die vorzeitige Aktivität begann in den Koinzidenzzellen vor jeder aktuellen Motorkopie. Eine über die Episodengrenze verbleibende Aktivierung ist mit diesem Zeitverlauf vereinbar. Der gesamte Vierersatz zählt als Fehlschlag. In den anderen fünf unterscheidbaren Fällen blieben die Proben ohne einen der beiden notwendigen Eingänge stumm.

## Neuronaler Messpfad

Alle drei Arme verwenden 3.076 Zellen und 594.434 Kontakte pro Graph. Im dichten Kleinmodell sind alle 384 signierten Rezeptoradressen fest ihrer jeweiligen nativen Beobachtungs- und Ausgabezelle zugeordnet. Die Kontext- und Motorwirkung auf diese Zellen lernt der Graph durch lokale synaptische Paarung mit tatsächlich beobachteten sensorischen Impulsen. Kontext×Aktions-Koinzidenzen beginnen mit identischen gegenläufigen Kontakten. Beim Erwerb bestimmt eine verzögerte lokale Aktionskopie den Auswertungszeitpunkt. Die Probe endet vor dieser Auswertung und vor jeder Rückmeldung. Alle **108** sensorischen Referenzproben übermittelten den vollständigen binären Trägersatz ihrer jeweiligen vorzeichenbehafteten Eingabe. Die Mengen enthalten Adressen, deren Zellen mindestens einmal feuerten. [Prüfung der sensorischen Referenzen](reference_audit.py)

Die motorische Probe setzt eine bereits ausgeführte Aktion als native Kopie ein. Die einzelnen Vorhersagespikes sind gleichzeitig und geben Adressen samt Vorzeichen wieder. Der Versuch prüft weder die ursprünglichen Impulszeiten noch eine gleichzeitige Kodierung mehrerer Handlungskandidaten. Vor einer Rückwirkung auf die aktuelle Wahl wären getrennt prüfbare Kandidatensignale vor dem Motorquorum erforderlich. Zusätzlich braucht der Rückwegtest eine kurzlebige Spur der tatsächlichen vorherigen signierten Wirkung und einen Vergleich mit der Vorhersage. Die native Spur kann zunächst das Aktivitätsfenster pro Adresse integrieren. Ein Vergleich der ursprünglichen exakten Impulszeiten erfordert eine zusätzliche zeitliche Vorhersage.

## Reproduktion

Die Archive halten Quell-, Kern-, Aufnahme- und Binärprüfsummen, die gepaarten Starts, die sensorisch beobachteten Übergänge sowie native Raster fest. Die vorhandenen physischen Aufnahmen werden im Gewebe erneut eingespielt. Alle motorischen Erfahrungen im Versuch werden extern aus der vollständigen Tabelle vorgegeben. Die beiden neuen Aufnahmedarstellungen bleiben der späteren Validierung vorbehalten. Aus dem Verzeichnis `research`:

```bash
CARGO_TARGET_DIR="$PWD/target" cargo build --offline --locked --release --manifest-path action_effect/affordance_prediction/Cargo.toml
python3 -B -m action_effect.affordance_prediction.study verify
python3 -B -m action_effect.affordance_prediction.study replay
python3 -B -m action_effect.affordance_prediction.supplement verify
python3 -B -m action_effect.affordance_prediction.supplement replay
python3 -B -m action_effect.affordance_prediction.reference_audit
```
