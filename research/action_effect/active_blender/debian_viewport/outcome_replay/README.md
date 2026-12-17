# Lokale Anpassung nach einem wirkungslosen Tastendruck

In **allen 18** lernenden Verläufen verschwand die unmittelbare Wiederholung einer wirkungslosen Taste. Mit unterbrochenem neuen Motorweg traten insgesamt **158** solcher Wiederholungen auf. Die Regel war in allen sechs Netzstarts der Ausgangsszene und beider neuen Erscheinungsformen wirksam. Im Modellreplay blieb der vorab festgelegte Erkundungsvorteil aus. Jeder intakte Lauf besuchte drei Positionen. Die Zufallskontrollen besuchten fünf Positionen und durchliefen alle acht möglichen gerichteten Bewegungen. [Vorabplan und Rust-Mechanismus](https://github.com/SirGator/NERVA_Modell/blob/22ce66c8746cb76a096de151c49dd7a8e4949448/research/action_effect/affordance_native_opponent/OUTCOME_PLASTICITY_PLAN.md) · [Alle Prüfverläufe](results/policy.json.gz)

| Bedingung | Bewegungen je 288 Entscheidungen in Ausgangsszene / heller Szene / gespiegelter Szene | Direkt wiederholte wirkungslose Tasten über alle Szenen | Positionen je Start |
| --- | ---: | ---: | --- |
| Intakt | 192 / 192 / 192 | 0 | 3 |
| Neuer Motorweg unterbrochen | 168 / 170 / 172 | 158 | 3 |
| Eingefroren | 12 / 12 / 12 | 810 | 3 |
| Sensorbestätigung zum neuen Lernpfad unterbrochen | 288 / 288 / 288 | 0 | 2 |
| Zufall | 244 / 244 / 244 | 51 | 5 |

Der Sensorwegschnitt zeigt die Bedeutung des lokalen Beobachtungskontakts. Jede ausgeführte Taste galt in diesem Lernpfad als unbestätigt. Dadurch wechselten die Netze selbst im erfolgreichen Bereich zwischen denselben zwei Positionen. Ihre hohe Bewegungszahl ging mit weniger erkundeten Positionen einher.

## Native Kausalprobe

Alle sechs Netzstarts erfüllten die gepaarte Kausalprüfung für beide Tasten. Nach einem quittierten Tastendruck ohne Sensorantwort stieg das lokale Gewicht für den betroffenen Weg über dessen Schwelle. Beim nächsten Lesen feuerte die nachgelagerte Bremszelle bei 421 µs. Der gezielte Schnitt ihrer ausgehenden Kontakte stellte das Quorum dieses Motorwegs wieder her. Vorbereitung, sensorische Vorgängerspur und vorhandene Vorhersagespikes stimmten in den Zustandskopien überein. Nach einer tatsächlich beobachteten Bewegung war die zusätzliche Bremse stumm. Ihr Gewicht kehrte beim bestätigten Effekt auf den Ausgangswert zurück. Die eingefrorene Variante behielt ihre Gewichte. Alle nativen Kontrollarme verwendeten **6.550 Zellen und 604.834 Kontakte**.

Im selben Modell kann der vorhergehende Anschlag erst nach der tatsächlichen Rückmeldung lernwirksam werden. Das Lean-Modell zeigt, warum zwei Umwelten bis zum ersten Anschlag dieselben sichtbaren Zustände und vorausgegangenen Aktionen liefern können, obwohl dieselbe nächste Taste unterschiedliche Folgen hat. Der Rückschluss aus einem quittierten Stillstand setzt einen erkennbaren möglichen Schritt und eine für die beobachtete Gelegenheit unveränderte Wirkung voraus. [Lean-Modell der verborgenen Grenze](https://github.com/SirGator/NERVA_Math/blob/0a0db50e2b71ee781ac91f3f04e4c5e5a0d8ad96/research/investigations/Baby1CameraEndpoint.md)

## Herkunft und Reichweite

Der Host erhielt pro Bewegung 35 bis 54 kalibrierte phasische Impulse aus bereits aufgenommenen realen Bildpaaren. Die äußere Wiedergabe wählte pro Motorentscheidung den quittierten Übergang der aktuellen Kamerastufe. Der Graph erhielt nur tonische und phasische Impulse und die zurückgemeldete Motorkopie. Alle Arme lernten oder beobachteten im Vorlauf dieselben 16 Übergänge aus der Ausgangsszene. Beim Wechsel der Darstellung begann die freie Phase ohne Zielerfahrungen. Die lernenden Arme sammelten anschließend weitere Erfahrungen aus den zurückgespielten Bildern. Der Vergleich prüft sechs Netzstarts mit derselben Aufnahmeserie je Szene. Eine getrennte Messung erfasst tatsächliche Tastendrücke und frische Blender-Anzeigen während der freien Auswahl.

## Reproduktion

Das Modell-Archiv enthält 90 Läufe, 4.320 einzelne freie Entscheidungen und 24 gepaarte Kausalproben. Ein erneuter Lauf reproduzierte alle Daten exakt. Er benötigte mit zehn parallel bearbeiteten Läufen knapp drei Minuten. Erfasst sind die bestätigten Übergänge, Quoren, Gewichte und Prüfsummen vollständiger Vorschläge und Rückmeldungen. Das [Corpus der Ausgangsszene](results/pilot.json.gz) liefert echte 8×8-Rezeptor- und Differenzimpulse aus zwei früheren Blender-Gästen. Die [Aufnahmen der zwei anderen Erscheinungsformen](../transfer/README.md) werden mit separaten Prüfsummen verwendet. Rohbilder beider Serien bleiben im privaten Labor.

Die folgenden Befehle gelten ab dem `research`-Verzeichnis. Das [optionale Rust-Programm](https://github.com/SirGator/NERVA_Modell/tree/22ce66c8746cb76a096de151c49dd7a8e4949448/research/action_effect/affordance_native_opponent) liegt in einem separaten Checkout mit dem NERVA-Kern als Geschwisterrepository.

```bash
task=action_effect.active_blender.debian_viewport.outcome_replay
python3 -B -m "$task.study" public
host="$OUTCOME_REPO/research/action_effect/affordance_native_opponent"
cargo test --offline --locked --release --manifest-path "$host/Cargo.toml"
cargo build --offline --locked --release --target-dir "$host/target" --manifest-path "$host/Cargo.toml"
python3 -B -m "$task.study" verify --binary "$host/target/release/nerva-affordance-opponent" \
  --transfer action_effect/active_blender/debian_viewport/transfer/results/observations.json.gz
```
