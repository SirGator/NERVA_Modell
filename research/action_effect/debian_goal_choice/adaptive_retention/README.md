# Erhalt einer abwesenden Handlungsmöglichkeit

Das [vorab festgelegte Kriterium](PLAN.md) wurde erfüllt. **6/6** neue Netzstarts erwarben zunächst die kontextabhängige Auswahl und wählten nach 384 Gelegenheiten in der anderen Ausgangslage weiterhin die wirksame Taste für den abwesenden Kontext. Das gelang im Muster- und im Licht-Hintergrund jeweils in allen sechs Netzstarts. Die Abfragen liefen auf verworfenen Zustandskopien. Eingefroren waren vor dem langen Abschnitt 0/6 und am Ende desselben Abschnitts 5/6 entsprechende Einzelwahlen wirksam. Das Erhaltkriterium prüft deshalb den vorherigen Erwerb und den Abruf nach Abwesenheit im selben Netzstart.

| Phase | Lokal lernend | Eingefroren | Uniform A/B |
| --- | ---: | ---: | ---: |
| Erwerb in zwei wechselnden Kontexten | 519/576 | 290/576 | 281/576 |
| Weitere Erfahrungen im selben Kontext | 2.302/2.304 | 1.083/2.304 | 1.094/2.304 |
| Rückkehr der zeitweise abwesenden Eingangslage | 960/960 | 435/960 | 487/960 |

Die sechs Läufe je Variante umfassten je **60,16 simulierte Sekunden**. Die abwesende Ausgangslage blieb je Netzstart **36,096 simulierte Sekunden** ohne Agenteninteraktion. Alle Varianten hatten dieselben Kontextgelegenheiten. Die Nativeingaben stammen aus den früher aufgenommenen echten Gastfolgen. Jedes Modell erhielt pro Gelegenheit ausschließlich die Wirkung seiner eigenen tatsächlich im Archiv belegten Tastenwahl. Im letzten Abschnitt enthielt der lokale Lernarm keine Warteentscheidungen. Die Zahlen über einzelne Slots beschreiben wiederholte Beobachtungen in sechs Zustandsverläufen. Alle 18 Läufe waren im unabhängigen Durchgang exakt reproduzierbar.

Geprüft ist der Erhalt innerhalb derselben Funktionsfamilie bei fortgesetzter Plastizität und bekannter sensorischer Repräsentation. Der Aufbau prüft keine stundenlange oder mehrtägige Entwicklung und verwendet keine während dieser Minute laufenden Live-Gäste.

[Auswertung nach Phase und Netzstart](results/summary.json) · [Erfahrungs- und Probehashes](results/observations.json.gz)

Aus `NERVA_Modell/research` ausführen.

```bash
CARGO_TARGET_DIR="$PWD/target" cargo build --offline --locked --release --manifest-path action_effect/debian_goal_choice/adaptive_motor/Cargo.toml
python3 -B -m action_effect.debian_goal_choice.adaptive_retention.study replay
```
