# Erwerb am Livebild und Zielwahl im selben Debian-Gast

Das Kriterium des [Vorabplans](PLAN.md) wurde erfüllt. Zwei frische Offline-Gäste lieferten **192** physisch ausgeführte Erwerbserfahrungen. Nach jeder quittierten Handlung gingen die aus dem eben aufgenommenen vollständigen RGB-Paar gebildeten Rezeptorimpulse in dieselben fortbestehenden nativen Prozesse. Nach dem Erwerb führten die beiden laufenden Gäste **120** aus den Kontrollarmen abgeleitete Zielentscheidungen aus. Der Lernarm erreichte **16/16** gewünschte Tastenbilder gegenüber **9/16** bei zufälliger Wahl. Alle acht Warteziele blieben ohne Taste.

| Bedingung | Richtiges Tastenziel vor Erwerb | Richtiges Tastenziel physisch danach | Wartebild physisch danach |
| --- | ---: | ---: | ---: |
| Chronologischer Erwerb am Livebild | 0/16 | 16/16 | 8/8 |
| Eingefroren | 0/16 | 0/16 | 8/8 |
| Verzögerte Motorspur stumm | 0/16 | 0/16 | 8/8 |
| Ausbalanciert gemischte Motorzuordnung | 0/16 | 0/16 | 8/8 |
| Zufall zwischen A und B | — | 9/16 | 0/8 |

Die A- und B-Ausgaben waren in den verworfenen Proben nach 8 und 16 Blöcken noch nicht korrekt. Nach Block **24** stimmten erstmals alle 16 Tastenziele. Die anschließende physische Ausführung nach Block 32 ergab die vollständigen Zielbilder. Bei Lernen mit vertauschten Motorkanälen, eingefrorenen Gewichten oder stummer Motorspur entstanden in den Probe-Forks keine richtigen Tastenziele. Die motorische Regel für die Prüfung benutzt ein eindeutiges natives Quorum. Motorquoren und ausgegebene Handlung werden gemeinsam geprüft. Die reale Lernfolge wird von außen als kontrollierte Exploration angeregt. Das Modell bestimmt die folgende Zielhandlung aus den dabei erworbenen Kontakten.

Die geschlossene Sitzung verarbeitet den gemessenen Ausgang bei jeder Handlung. Die tatsächlichen A/B-Folgen benötigten je drei Pulse an denselben Adressen. Die identischen optischen Ausgangsbedingungen wurden über die vorhandene Löschkachel hergestellt. Das erneute Ausführen einer Probe durchläuft dieselben vorgegebenen visuellen Ziele. Diese Daten stützen Live-Erwerb und Handlungseinsatz innerhalb einer Sitzung. Selbstangeregte Exploration, langfristige Konsolidierung und stabile Änderung bestehender Zuordnungen erfordern weitere Prüfungen.

[Entwicklungsverlauf](results/development.csv) · [Physischer Vergleich](results/summary.csv) · [Beobachtungen und Prüfsummen](results/observations.json.gz) · [Streaming-Protokoll](../online_native/README.md)

Aus `NERVA_Modell/research` ausführen. Die veröffentlichten Puls- und Antwortarchive genügen für die native Wiederholung. Mit dem privaten Messordner werden zusätzlich die Pulse aus den echten RGB-Bildern neu gebildet und die Wirkungshashes geprüft.

```bash
CARGO_TARGET_DIR="$PWD/target" cargo build --offline --locked --release --manifest-path action_effect/debian_goal_choice/online_native/Cargo.toml
python3 -B -m action_effect.debian_goal_choice.online.live verify
python3 -B -m action_effect.debian_goal_choice.online.live replay --private ../../Messungen/LR-0090-I-debian-goal-online
```

## Fortsetzung nach einem Prozessneustart

Die gespeicherten Live-Erfahrungen beider Szenen wurden mit demselben vorab gewählten Netzstart nachgespielt. Nach 48 Erfahrungen pro Szene speicherte der native Host das Gewebe samt Gerätebindung und Erfahrungssequenz und beendete den Prozess. Ein neuer Prozess prüfte den Checkpoint und setzte die Sitzung fort. **Alle 96 weiteren Erfahrungstraces und 36 Zielproben** stimmten mit dem durchgehenden Referenzlauf überein. Das prüft den Neustart des nativen Prozesses anhand der aufgezeichneten Live-Daten. Die Debian-Gäste liefen beim ursprünglichen Erwerbsversuch durchgehend.

Aus `NERVA_Modell/research` ausführen. [Checkpoint-Protokoll](../checkpoint_native/README.md) · [Prüfsummen und Vergleichszahlen](results/restart.json)

```bash
CARGO_TARGET_DIR="$PWD/target" cargo build --offline --locked --release --manifest-path action_effect/debian_goal_choice/checkpoint_native/Cargo.toml
python3 -B -m action_effect.debian_goal_choice.online.restart
```
