# Sichtbarer Sättigungseffekt scheitert an der Differenzschwelle

Alle **16 sichtbaren Gegentasteneffekte** aus dem
[gekreuzten Debian-Korpus](../saturation/README.md) lagen bereits als
vorzeichenbehaftete Werte in der gepoolten 8×8-Differenz vor. Bei Faktor 8
lagen ihre stärksten Werte zwischen 0,00800198 und 0,00800592.
Die ursprüngliche erste Impulsschwelle lag bei 0,013. Sämtliche
ursprünglichen Differenzraster für Faktor 1 und 8 wurden exakt
reproduziert. Die wiederholten Ausgangsbilder und alle unveränderten
Folgen ergaben auch vor der Schwelle eine Null-Differenz.

[Vorabplan](PLAN.md) · [Entscheidung](results/decision.json) · [Bedingungen](results/summary.csv) · [Einzelwerte](results/trials.csv) · [Vorzeichenbehaftete Tupel](results/observations.json.gz)

| Empfang im für die Schwellenkalibrierung gehaltenen Licht-Hintergrund | Echte Effekte erkannt | Falsche Effektpulse | Pulse pro realem Effekt |
| --- | ---: | ---: | ---: |
| 8×8, ursprüngliche Schwelle, Gain 8 | 0/8 | 0/24 | 0 |
| 8×8, aus Nullkontrollen kalibrierte Schwelle, Gain 8 | 8/8 | 0/24 | 6 |
| 32×20, ursprüngliche Schwelle, Gain 8 | 8/8 | 0/24 | 5 |

Die niedrigere Schwelle von 0,00003137 stammt ausschließlich aus der
vorab festgelegten unteren Intensitätsschranke und den unveränderten
Muster-Kontrollen. Die beiden sichtbaren Effekte behielten bei 8×8 ihre
verschiedenen Vorzeichen und erzeugten jeweils drei aktive
Rezeptoradressen. Die 32×20-Variante verwendet vollständige 40×40-Felder
und zehnmal so viele Rezeptororte wie die Referenz. Auch dort gab es je
drei aktive Rezeptoradressen und keine geänderten ROI- oder Maskenregeln.
Die Richtungen der realen Änderung unterschieden sich in beiden
Varianten bereits am Rezeptor.

Die externe Ganzbildprüfung zählte für die beiden Richtungen 332 bzw.
374 geänderte Pixel. Die Summe der absoluten ganzzahligen
RGB-Kanaländerungen betrug 45.094 bzw. 45.244. Der unveränderte Fall, der
Warteaufruf und die reine Beobachtung blieben auch bei diesem Audit
exakt null. Das zusätzliche RGB-Fehlermaß gelangte nicht in einen
neuronalen Treiber.

Der Licht-Hintergrund blieb bei Festlegung der niedrigeren Schwelle
unbenutzt. Er stammt aus demselben Gast wie die Kalibrierung und enthält
dieselben zwei kleinen Textänderungen. Die Ergebnisse prüfen daher
sensorische Zustellung in diesem engen physischen Aufbau. Fehlalarme bei
Bildrauschen, Cursorbewegung und weiteren Hintergründen sowie eine
nutzbare nachgeschaltete native Effektantwort bleiben offen.

Im Verzeichnis `research`:

```sh
CARGO_TARGET_DIR="$PWD/target" cargo test --offline --locked --manifest-path action_effect/debian_goal_choice/saturation_detail/Cargo.toml
CARGO_TARGET_DIR="$PWD/target" cargo build --offline --locked --release --manifest-path action_effect/debian_goal_choice/saturation_detail/Cargo.toml
PYTHONPATH=. python3 -m action_effect.debian_goal_choice.saturation_detail.study verify
PYTHONPATH=. python3 -m action_effect.debian_goal_choice.saturation_detail.study replay --private PFAD
```

Die exakte Wiederholung reproduzierte die vorzeichenbehafteten
Tupel, die historischen und veränderten Impulsfolgen und sämtliche
Pixelzählungen aus den privaten RGB-Dateien. Die alte Sensorbinary und
die laufenden Versuchs-Hosts wurden nicht neu gebaut.
