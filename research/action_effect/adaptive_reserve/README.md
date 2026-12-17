# Lokale Anpassung der Abrufschwelle

Im [vorab festgelegten Pilotversuch](PLAN.md) erfüllte der lokale Regler mit η = 0,004 in 10/12 Fällen das strenge Abrufkriterium. Bei fester Schwelle 1,00 waren es 3/12. Sieben gepaarte Fälle gewannen und keiner verlor. Das nach Netzstart und Reizfamilie gekreuzte Bootstrap-Intervall für den Zugewinn lag bei +25,0 bis +91,7 Prozentpunkten. Die lokalen Schwellen konnten steigen oder fallen und lagen im Mittel bei 0,969. Nur 21/384 Effektzellen lagen am unteren Anschlag.

| Bedingung | Vor weiterer Exposition | Nach 64 Handlungen ohne sensorische Rückmeldung | Nach weiteren 2 s Ruhe |
| --- | ---: | ---: | ---: |
| Feste Schwelle 1,00 | 3/12 | 3/12 | 3/12 |
| Feste Schwelle 0,84 | 11/12 | 10/12 | 10/12 |
| Lokaler Regler, η = 0,004 | 3/12 | 10/12 | 10/12 |
| Lokaler Regler, eingefrorener Erwerb | 0/12 | 0/12 | 0/12 |

Der Regler erzeugte keine neue falsche Antwort und keinen isolierten Ausgabespike. Er veränderte nur Schwellen der 32 Effektzellen einer vorgegebenen Miniwelt. Der Versuch prüft den Abruf bereits erworbener Assoziationen. Während der kurzen Ruhephase wurden Schwellen anhand abklingender lokaler Spuren weiterhin nachgeführt.

[Primärentscheidung](results/decision.json) · [Bedingungen](results/summary.csv) · [Gepaarte Fälle](results/pairs.csv)

Im Verzeichnis `research`:

```sh
CARGO_TARGET_DIR="$PWD/target" cargo build --offline --locked --release --manifest-path action_effect/adaptive_reserve/Cargo.toml
PYTHONPATH=. python3 action_effect/adaptive_reserve/study.py verify
PYTHONPATH=. python3 action_effect/adaptive_reserve/study.py replay
```

Die exakte Wiederholung reproduzierte 24 native Erwerbsverläufe und ihre Vergleichsarme. Der [unabhängige Bestätigungsversuch](confirmation/README.md) ergänzt eine Kontrolle mit synchroner Schwellenanpassung.
