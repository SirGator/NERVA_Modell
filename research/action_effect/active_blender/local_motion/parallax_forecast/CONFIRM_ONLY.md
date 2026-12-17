# Kohortenlernen mit ausschließlich bestätigter Verstärkung

In `cohort_confirm_only` sinkt der Depressionsbetrag der lokalen
Ankunftsbestätigung auf null. Die bisherige positive Potenzierung
(0,030), die Aktivierungsschwelle (0,05), das Bestätigungsfenster
(20.000 µs) und sämtliche Verbindungen bleiben gleich. Die Modellauswahl
erfolgt im JSON-Auftrag über `"architecture": "cohort_confirm_only"`.
Der [Versuchsplan](CONFIRM_ONLY_PLAN.md) wurde vor Codeänderung und
Messung eingecheckt.

## Synthetischer Eingriff

Auf zwei bestätigte Kurzschritt-Erfahrungen, getrennt durch zwei
unbestätigte Erfahrungen mit identischem Eingang und Motorport, folgte
ein weiteres Eintreffen ohne Bestätigung. Die frühen langsamen Feldspikes
traten nur bei abgeschalteter Depression auf. Sie blieben beim Ausschluss
des letzten Bilds C identisch. Eingefrorene Gewichte und eine Folge ganz
ohne Bestätigung lieferten keine frühen Feldspikes. Der Vergleich prüft
den Einfluss der unbestätigten Gelegenheiten im vorhandenen lokalen
Lernfenster. Alle vier Rust-Tests bestanden.

## Physische Wiederholung

Die Auswertung verwendet die 96 Erwerbserfahrungen und 32 Prüftripel des
[veröffentlichten Schrittlängenversuchs](https://github.com/SirGator/NERVA_Modell/tree/2c5891f/research/action_effect/active_blender/debian_viewport/parallax/step_transfer).
Die drei Vergleichsarme liefen auf dem gleichen Budget von 166.892
Neuronen, 513.732 Kontakten und 40 modellierten Regionskennungen. Pro
Prüftripel gab es eine gefrorene Kopie mit C und eine ohne C. Ein aktiver
Träger bezeichnet hier eine örtliche, vorhersagende Versatzphase. Eine
Mehrfachroute entsteht, wenn derselbe Träger im selben Feld mehrere
Zielversätze auslöst. Die Öffnungen für den Vergleich der beiden
Feldspikes werden ausschließlich in der externen Auswertung verwendet.

| Lokale Lernregel | Kurze Linksfahrten mit beiden aktiven Feldern | Richtige Schrittweitenordnung | Träger mit Mehrfachroute |
| --- | ---: | ---: | ---: |
| Bisherige Bestätigungsregel | 0/8 | 8/16 | 2.084/5.902 (35,3 %) |
| Depression null | 8/8 | 16/16 | 2.901/6.630 (43,8 %) |
| Depression null, eingefroren | 0/8 | 0/16 | 0/0 |

Die bisherige Regel ordnete pro Tiefenanordnung vier von acht Paaren
richtig und traf alle acht Rechtsfahrten. Bei Depression null traf das
Netz jeweils acht von acht Fällen pro Tiefenanordnung und Richtung.
Der Ausschluss von C ließ in allen 96 geprüften eingefrorenen Forks
die frühen Vorhersagen und Feldspikes identisch. Alle 12 synthetischen
JSON-Aufrufe der früheren Modi erzeugten dieselben Ausgabe-Bytes. Auch
der vollständige native Referenzlauf mit 96 Erwerbsfällen und 64 Proben
lieferte vor und nach der Änderung dieselben Daten.

Der Eingriff erklärt einen messbaren Anteil der fehlenden kurzen
Linksfahrten in dieser Familie. Zugleich steigt der Anteil der Träger
mit mehreren Vorhersageversätzen um 8,45 Prozentpunkte. Eine richtige
Paarordnung lässt deshalb hier mehrere konkurrierende native Routen zu.
Die Aufnahmen waren bereits Gegenstand der vorausgehenden Diagnose.
Die Ergebnisse bleiben explorativ und lassen die Robustheit gegenüber
neuen Folgen mit konkurrierenden Beobachtungen offen.

## Wiederholung

Rust 1.100.1, x86_64-unknown-linux-gnu. Baue den Rust-Host aus der
Basis `764744e52fde46b2bcd6879ffdc5384f8b5a0061` und dem Commit dieser
Variante mit `cargo build --release --offline --locked` im Verzeichnis
dieser Datei. Die relative Cargo-Abhängigkeit verweist auf das
benachbarte NERVA-Repository bei `6080dca17177925178b4e64656757a212420207e`.
Sichere die beiden Builds getrennt. Setze `LEGACY` und `ABLATION` auf
die absoluten Pfade der gepinnten ausführbaren Dateien und
`STEP_RESEARCH` auf das Forschungsunterverzeichnis des
Schrittlängen-Checkouts. Der Python-Lauf prüft die SHA-256-Werte beider
Binärdateien und des physischen Archivs vor und nach der Messung.

```bash
PYTHONPATH="$STEP_RESEARCH" python confirm_only.py \
  --archive "$STEP_RESEARCH/action_effect/active_blender/debian_viewport/parallax/step_transfer/results/observations.json.gz" \
  --legacy "$LEGACY" \
  --binary "$ABLATION" \
  --verify-against confirm_only_results.json.gz
```

Der [Ergebnisdatensatz](confirm_only_results.json.gz) speichert die
externen Merkmale pro Prüftripel, Paarurteile, SHA-256-Werte der nativen Spuren
inklusive der Erwerbsphase und die 12 Bytevergleiche der unveränderten
JSON-Arme. `--output` schreibt den kanonischen Befund an einen neuen Pfad.
