# Bestätigung lokaler Abrufregulation

Der lokale Regler mit η = 0,004 erreichte die [vorab festgelegten Kriterien](CONFIRM.md) auf sechs neuen Netzstarts mit je vier Reizbelegungen. 12/24 Sitzungen erfüllten das Kriterium für alle vier Kontext-Handlungs-Paare und die isolierten Gegenproben. Bei deaktiviertem Regler waren es 5/24. Acht Paare gewannen, eines verlor. Der Nettoeffekt betrug +29,2 Prozentpunkte mit einem über Netzstarts und Reizfamilien gekreuzten 95%-Bootstrap-Intervall von −4,2 bis +62,5 Prozentpunkten. Der Punktschätzer erfüllt damit die vorab definierte Mindestverbesserung. Das Intervall lässt für den unmittelbaren Abruf auch einen Nulleffekt zu.

| Bedingung | Vor Exposition | Nach Exposition | Nach 2 s Ruhe |
| --- | ---: | ---: | ---: |
| Regler deaktiviert | 5/24 | 5/24 | 5/24 |
| Feste Schwelle 0,84 | 15/24 | 14/24 | 14/24 |
| Lokaler Regler | 5/24 | 12/24 | 13/24 |
| Synchroner Schwellenmittelwert | 5/24 | 5/24 | 6/24 |
| Eingefrorener Erwerb, lokaler Regler | 0/24 | 0/24 | 0/24 |

Bei exakt gematchter mittlerer Schwellenschwankung gewann der lokale Arm unmittelbar nach Exposition 7/24 Paare und verlor keines. Das Intervall für den Zugewinn lag bei 0,0 bis +58,3 Prozentpunkten. Nach 2 s Ruhe betrug derselbe geschätzte Zugewinn +29,2 Prozentpunkte mit einem Intervall von +4,2 bis +54,3. Dies stützt einen Beitrag der zellspezifischen Verteilung in diesem Aufbau. Der Vergleich variiert gleichzeitig die Streuung der Schwellen und ihre Zuordnung zu einzelnen Zellen. Er isoliert diese Beiträge nicht. Gegenüber der festen Schwelle 0,84 verlor der lokale Regler unmittelbar nach Exposition zwei Paare und gewann keines.

Der lokale Regler verursachte keine neue falsche Auswahl und keinen isolierten Ausgabespike. Nach der Ruhe blieb jede der zwölf erfolgreichen lokalen Sitzungen erfolgreich, eine weitere kam hinzu. Der Regler lief während der Ruhe anhand abklingender lokaler Spuren weiter. Der mittlere Schwellenwert der lernenden lokalen Netze betrug 0,942 nach Exposition und 0,936 nach Ruhe. Bei eingefrorenem Erwerb erreichte jede Effektzelle die Schwellenuntergrenze, während die Probeantworten ausblieben. Die Resultate gelten für den Abruf zuvor synaptisch erworbener Zuordnungen in der LR-H-Miniwelt und einen Ruhehorizont von 2 s. Die Versuche messen weder Neuerwerb durch Schwellenanpassung allein noch Auswahl einer unbeauftragten Handlung im Debian-Desktop.

[Primärentscheidung](results/decision.json) · [Gepaarte Kontraste](results/contrasts.csv) · [Sitzungsdaten](results/pairs.csv) · [Zusammenfassung](results/summary.csv) · [Beobachtungsarchiv](results/observations.json.gz)

Die exakte Wiederholung reproduzierte alle 48 nativen Erwerbsverläufe und ihre Vergleichsarme. Die drei Rust-Tests prüfen die Schwellengrenzen, die Umkehr der physischen Zuordnung und den Erhalt des Kontaktbudgets.

Im Verzeichnis `research`:

```sh
CARGO_TARGET_DIR="$PWD/target" cargo build --offline --locked --release --manifest-path action_effect/adaptive_reserve/confirmation/Cargo.toml
PYTHONPATH=. python3 action_effect/adaptive_reserve/confirmation/study.py verify
PYTHONPATH=. python3 action_effect/adaptive_reserve/confirmation/study.py replay
```
