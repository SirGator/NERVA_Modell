# Stabiles Umlernen nach vollständigem Erwerb

Die [vorab festgelegte zweite Messung](PLAN.md) erfüllte das Kriterium. **12/12 neue Netzstarts** lernten beide ursprünglichen Zuordnungen, kehrten sie um und stellten sie nach erneutem Erfahrungswechsel wieder her. Der Lernzustand wurde durch die drei Phasen fortgeführt. Die native Bestätigung durch die Motorkopie arbeitete mit konstanten Schwellen und den ursprünglichen Gewichten der Motorleitungen. Die chronologische Kontrolle mit Bestätigung behielt in 12/12 Netzstarts beide ursprünglichen Zuordnungen über alle drei Prüfungen hinweg bei.

| Bedingung mit Wirkungswechsel | Bei 72 ursprünglich | Bei 96 umgekehrt | Bei 120 wiederhergestellt | Ganze Folge |
| --- | ---: | ---: | ---: | ---: |
| Ausgangsregel mit Paarlernen | 12/12 | 0/12 | 0/12 | 0/12 |
| Lokale Bestätigung | 12/12 | 12/12 | 12/12 | 12/12 |
| Bestätigung mit unterbrochenen Motorankünften | 0/12 | 0/12 | 0/12 | 0/12 |
| Eingefroren | 0/12 | 0/12 | 0/12 | 0/12 |

Alle Bedingungen erhielten pro Netzstart dieselben motorischen Abläufe und dieselbe Menge visueller Impulse. Vor der ersten Umkehr wurden die fortlaufenden Spuren zwischen den beiden Umweltfolgen exakt verglichen. Alle Warteproben waren vollständig stumm. Alle 96 Zustandsverläufe wurden in einem unabhängigen Programmdurchlauf exakt wiederholt.

Die Prüfung verwendet dieselbe Familie zuvor physisch aufgezeichneter Tastaturwirkungen wie die erste Auswertung. Der Wirkungswechsel fand im Replay statt. Die Dauer der ersten Phase wurde anhand des vorherigen Negativbefunds auf 72 Blöcke festgelegt. Die 24-Blöcke-Phasen testen die anschließende Anpassung an die bereits bekannten Wirkungen. Der Versuch prüft weder eine neue visuelle Familie noch die Retention unabhängiger Zuordnungen während des Wechsels.

[Auswertung und Rohspuren](results/summary.json) · [Manifest und Beobachtungen](results/observations.json.gz)

Aus `NERVA_Modell/research` ausführen.

```bash
CARGO_TARGET_DIR="$PWD/target" cargo build --offline --locked --release --manifest-path action_effect/debian_goal_choice/arrival/Cargo.toml
python3 -B -m action_effect.debian_goal_choice.arrival_extended.study replay
```
