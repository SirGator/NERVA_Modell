# Gelernte sensorische Erwartung erreicht die Motorbahn

Im synthetischen Test verschob dieselbe native Schaltung ihre frühe
Motorantwort auf den jeweils anders erlernten Port. Beide Ports erhielten
dieselben Bildzustände und zur selben Zeit ihre Vorbereitung. Nur einer
erhielt im Erwerb eine tatsächliche sensorische Bewegung. Vertauschte
Zuordnungen änderten die Wahl von Port 0 auf Port 1. Die Unterbrechung
allein des Vorhersagewegs behielt die Vorhersagespikes bei und ließ beide
Motorantworten auf 38 ms fallen. Die eingefrorene Kontrolle wartete ebenso.
[Vorabplan](PROSPECTIVE_PLAN.md)

Im bereits verwendeten physischen Kameraarchiv erreichten die unterschiedlichen
Fördermengen beider Ports dagegen stets dieselbe frühe Motorzeit von 22 ms.
Beide lernenden Zuordnungen warteten bei allen vier Endpunktreizen. Das
reproduziert die erwartete Folge der festen 50-µs-Abstimmung. Die Prognosen
selbst wechselten beim Vertauschen der Erwerbszuordnung exakt zwischen den
Ports. Die folgenden Werte zählen lokale früh vorhergesagte Versatzpfade.
[Ergebnisse der Wiedergabe](prospective_results.json.gz)

| Endpunkt der Quellaufnahme | Physisch wirksamer Port | Gelernte Zuordnung, Port 0 / 1 | Vertauschte Zuordnung, Port 0 / 1 |
| --- | ---: | ---: | ---: |
| Nah links, rechter Anschlag | 1 | 29 / 45 | 45 / 29 |
| Nah links, linker Anschlag | 0 | 32 / 25 | 25 / 32 |
| Nah rechts, rechter Anschlag | 1 | 29 / 39 | 39 / 29 |
| Nah rechts, linker Anschlag | 0 | 37 / 35 | 35 / 37 |

Alle Kontrollschnitte erhielten die jeweiligen Prognosespikes und die
gleichzeitige Vorbereitung beider Ports. Sie beseitigten die frühe
Abstimmung in allen Fällen. Die eingefrorene Bedingung blieb in allen vier
Fällen ohne Prognosespikes und wartete. Die drei ausgewerteten
Quittungen des abgespielten ersten Reizes waren jeweils Warten. Jeder Arm
verwendete 168.820 Zellen, 754.860 Kontakte und 40 Felder. Weil der
festgelegte frühe Relaisweg jede vorhandene Portvorhersage mit gleicher
Latenz weitergibt, zeigt der Aufbau einen kausalen Einfluss auf die
Motorantwortzeit. Die gewünschte eindeutige motorische Auswahl fehlt
bei diesen physischen Eingaben.

## Native Sitzungen und Wiederholung

`--prospective-motor` akzeptiert JSON pro Zeile. `init` erwartet `ports`,
`training` und optional `control`. `probe` und `propose` erhalten nur `a`
und `b`. Der Kontrollschalter `cut` ist ausschließlich bei `probe` zulässig.
Die vorgeschlagene Aktion folgt den nativen Motorantwortzeiten. `feedback`
erwartet `motor` und `c` und akzeptiert den ausstehenden Port oder `wait`.
Es schreibt die quittierte Erfahrung auf der autoritativen Sitzung fort.
Die nächste verwendete Vorgeschichte beginnt mit dem vorherigen `b` und
dem tatsächlich quittierten `c`.

Ohne den neuen Kommandozeilenmodus bleibt die bisherige Ein- und Ausgabe
erhalten. Acht synthetische Vergleichsaufträge reproduzierten die Ausgabe
des älteren Hosts bytegleich. Die unabhängige Wiederholung der Quellmessung
reproduzierte sämtliche Antwortdaten der drei Arme und das komprimierte
Ergebnisarchiv bytegenau.

Im Verzeichnis `local_motion/parallax_forecast`, mit derjenigen
[Datenauswertung](https://github.com/SirGator/NERVA_Modell/tree/280f9a8bada6a4db49f7a772bba40ff4f6f5cb16/research/action_effect/active_blender/debian_viewport/parallax)
als `DATA_REPO`:

```bash
data="$DATA_REPO/research/action_effect/active_blender/debian_viewport/parallax/step_transfer/results"
PYTHONPATH="$DATA_REPO/research" python3 -B prospective_replay.py \
  --archive "$data/observations.json.gz" --binary "$host" \
  --output "$neue_ausgabe" --verify-against prospective_results.json.gz
```
