# LR-0090-G · Lokale Umbelegung interregionaler Kontakte

Die räumlich lokale Regel konnte Kontakte anhand
wiederholter neuronaler Aktivität umbelegen. Der
beobachtete Zugewinn an lokaler zeitlicher Evidenz
ließ die Zuordnung neuer visueller Proben in diesem
Pilot gleich.

[Vorabplan](PLAN.md) · [Daten](results/observations.json.gz) ·
[Sitzungen](results/sessions.csv) · [Übersicht](results/summary.csv)

Zwei benachbarte Relais wählen gemeinsam einen
reziproken Tausch von zwei präsynaptischen Quellen.
Die Entscheidung verwendet echte native Quell- und
Zielspikes, einen festen Laufzeitkorridor und einen
räumlich begrenzten Satz geeigneter Quellen.
Der neue Graph wird an einer abgeschlossenen
Episodengrenze als vollständiger Tausch übernommen.
Jeder einzelne Eingangs- und Ausgangsgrad blieb in
allen drei Armen erhalten. Alle Varianten hatten
216 Zellen, 1.920 aktive Kontakte sowie dieselben
Kontaktstärken und Verzögerungen. Die wirksame
Dämpfung darf sich mit dem räumlichen Abstand der
neu verbundenen Quellen ändern.

| Arm | Tauschpaare | Netto geänderte Slots | Lokaler Evidenzgewinn | Zeitliche Zuordnung | Zuordnung nach Trägern |
| --- | ---: | ---: | ---: | ---: | ---: |
| Adaptiv | 38 | 75 | +203 | 22/32 | 19/32 |
| Fest | 0 | 0 | 0 | 22/32 | 19/32 |
| Zufällig, nach Block und Zielpaar gematcht | 38 | 72 | +8 | 22/32 | 18/32 |

Die Evidenzzahl summiert beobachtete
Pre-Post-Koinzidenzen der neuen Kontakte gegenüber
den abgelösten Kontakten im jeweils vorausgehenden
Block. Sie ist zugleich Auswahlkriterium der adaptiven
Regel. Die unabhängige Auswertung verwendet neue
Darstellungen derselben vier visuellen Zustände.
In allen Varianten blieben fünf der 32 Prüfproben
stumm. Für die zeitbasierte Zuordnung gab es
gegenüber dem festen Arm weder einen neu gewonnenen
noch einen verlorenen Treffer. Die vorab geforderte
Verbesserung wurde daher verfehlt.

Die zwei Ausgangsgraphen wurden mit vier
Reizbelegungen gekreuzt. Das Beispiel zeigt
strukturelle Anpassung der vorhandenen regionalen
Verbindungen bei festen Kontaktressourcen.
Die örtliche Paarung und die regionale Projektion
sind in diesem Experiment vorgegeben. Geprüft wurde
die Entwicklung der einzelnen Kontakte darin.
Native Kontextauswahl und Debian-Motorik gehören
zu anderen Versuchen.

## Reproduktion

Aus `NERVA_Modell/research` ausführen.

```bash
export OPENBLAS_NUM_THREADS=1
cargo test --locked --offline --example regional_development -j 3
cargo build --locked --offline --release --example regional_development -j 3
python3 -B -m regional_development.study verify
python3 -B -m regional_development.study replay
```

Der [Rust-Host](../examples/regional_development.rs)
führt die Tauschregel über die nativen
`Simulation`-Kontaktoperationen aus. Die Probe-Forks verwenden eine feste
Verdrahtung. Das Archiv enthält die Kontaktpläne vor
und nach Exposition, die beobachteten Probe-Spikes
und die Eingangs- und Ausgangsprüfsummen. Der
Replayvergleich umfasst alle 24 nativen Verläufe.
