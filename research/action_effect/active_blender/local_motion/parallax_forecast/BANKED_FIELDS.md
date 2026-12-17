# Getrennte Feldantworten für gleichzeitig vorbereitete Aktionen

Bei vier archivierten Blender-Präfixen blieben die beiden
vorbereiteten Motorports in beiden nativen Feldausgaben unterscheidbar.
In **8/8 Portproben je Ausgabe** stimmte die vollständige frühe
Spikefolge der getrennten Population mit der Einzelvorbereitung aus
demselben gefrorenen Zustand überein. Jeweils die andere Population
blieb in der Einzelvorbereitung stumm. Nach vertauschtem Erwerb
wechselten alle acht Vorhersagen je Ausgabe exakt ihre Portzuordnung.
[Vorabplan](BANKED_FIELDS_PLAN.md) · [Native Einzelantworten](banked_fields_results.json.gz)

| Feldantwort | Getrennt, aktiv und identisch mit Einzelvorbereitung | Getrennt, exakter Tausch nach umgekehrtem Erwerb | Gepoolt, Signal auch am unvorbereiteten Port |
|---|---:|---:|---:|
| Gelernter Folgeversatz | 8/8 | 8/8 | 8/8 |
| Vorgängerbetrag mit gelerntem Zeichen | 8/8 | 8/8 | 8/8 |

Eingefrorener Erwerb erzeugte bei beiden Pfaden in allen vier Fällen
Stille. Der synthetische Test mit den Ports 1 und 3 prüfte zusätzlich
die Trennung bei entgegengesetzt erlernten Richtungen und bei
ausbleibender Bestätigung. Der physische Replay verwendet dieselben
vier früheren Bildpräfixe mit den Ports 0 und 1.

## Schaltung und Vergleich

In der bisherigen Motorvorschau endet die Zuordnung zum Port an der
gelernten Route. Die nachfolgenden gemeinsamen Träger können Impulse
mehrerer Ports am selben Ort zusammenfassen. Die optionale Ergänzung
reserviert eigene Träger und Feldpopulationen je Kandidat für beide
Ausgaben. Sie nutzt dieselben B-Anker, synaptischen Laufzeiten und
Routen. Die gepoolte Kontrolle hält dieselben Kreuzkontakte auch
aktiv und verliert damit die eindeutige Zuordnung. Beide Varianten
haben 401.908 Zellen, 1.608.044 Kontakte und 40 Felder. Für die
zusätzlichen Messpopulationen kommen gegenüber der bisherigen
balancierten Motorvorschau 230.528 Zellen und 842.944 Kontakte hinzu.

Alle gemeinsam vorbereiteten Motorantwortzeiten, Entscheidungen
und Ergebnisse des alten Motorpfadschnitts stimmten exakt mit den
archivierten Referenzen überein. Der Schnitt des bisherigen
Motorpfads ließ die neuen bankeigenen Felder bestehen. Ihre Werte
dienten allein der Beobachtung. Eine motorische Nutzung benötigt
einen eigenen Interventionsvergleich mit physischen Kontakten von
den neuen Feldern zum Motorweg.

Unter `--prospective-motor` aktiviert `bank_fields: "isolated"`
oder `"pooled"` die optionale Messung. `proposal.banked_fields`
enthält je Sitzungsport `amount` und `carry` mit `forecast`,
`early` und `routed_events`. `probe.prepare_port` erlaubt im
bankierten Modus die Einzelvorbereitung eines verfügbaren Ports.
Sie schreibt keinen Zustand fort. Ihre Aktionsantwort ist
`wait`. Eine reguläre `propose`-Anfrage erzeugt weiterhin beide
Vorbereitungen im bestehenden Motorvergleich.

## Reproduktion

Neun Unit-Tests, der Kaltstart-Test und 14 bytegleiche Vergleiche
der bisherigen Auftragsvarianten bestanden. Die unabhängige
Wiederholung reproduzierte alle Einzelantworten einschließlich
der komprimierten Datei bytegleich. Das native Release
aus Quellcommit `2d61a8041dff6f7b6efa80d037ac1fd8f3cd91b4`
und NERVA-Kern `6080dca17177925178b4e64656757a212420207e`
hat SHA-256 `80bfbdf2374426ff7ad987a6f654862d2f377595fd83d83079595c58abc66461`.
Das Ergebnisarchiv hat SHA-256
`e1e455914e5407c0456cc9890d95f1a902c069fbb4970d2064a7e82abeab6c27`.

Die archivierten [Referenzproben und Datenauswertung](https://github.com/SirGator/NERVA_Modell/tree/8522777a2c7ed3c8924c1171dc000057da878bc2/research/action_effect/active_blender/debian_viewport/parallax)
liegen unter `DATA_REPO`. Ab `parallax_forecast` mit dem genannten
Release-Binary unter `host` und einer freien Ergebnisdatei ausführen.

```bash
data="$DATA_REPO/research/action_effect/active_blender/debian_viewport/parallax"
PYTHONPATH="$DATA_REPO/research" python3 -B banked_fields_replay.py \
  --source "$data/step_transfer/results/observations.json.gz" \
  --confirmation "$data/step_confirmation/results/observations.json.gz" \
  --reference "$data/step_confirmation/results/prospective_balanced.json" \
  --binary "$host" \
  --binary-sha256 80bfbdf2374426ff7ad987a6f654862d2f377595fd83d83079595c58abc66461 \
  --output "$neue_ausgabe" --verify-against banked_fields_results.json.gz
```
