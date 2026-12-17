# Gelernte Vorhersagen beim ersten Anschlusstest zur Motorwahl

Die neue optionale Verschaltung erzeugte aus den erlernten Quittungen bei
beiden vorbereiteten Anschlüssen eine motorisch wirksame frühe Antwort. In
den vier Prüfpräfixen der getrennt aufgenommenen Blender-Familie erreichten
beide Anschlüsse ihr frühes Quorum gleichzeitig bei **22.000 µs**. Der Motor
wartete damit in **4/4** Fällen, sowohl mit der ursprünglichen als auch mit
der vertauschten Erwerbsbindung. Das vorab geforderte Umschalten einer
Auswahl zwischen den beiden Erwerbsbindungen gelang in **0/4** Fällen.
[Vorabplan](PROSPECTIVE_CHOICE_PLAN.md) · [Native Einzelantworten](step_confirmation/results/prospective_choice.json)

| Prüfkontext | Wirksamer Port | Vorhersagespikes P0 / P1, ursprüngliche Bindung | Vorhersagespikes P0 / P1, vertauschte Bindung |
| --- | ---: | ---: | ---: |
| Nah links, rechter Anschlag | 1 | 25 / 33 | 33 / 25 |
| Nah links, linker Anschlag | 0 | 29 / 25 | 25 / 29 |
| Nah rechts, rechter Anschlag | 1 | 26 / 33 | 33 / 26 |
| Nah rechts, linker Anschlag | 0 | 28 / 28 | 28 / 28 |

Der gezielte Schnitt zwischen Vorhersage und motorischem Bereitschaftsweg
ließ die vorbereitenden Signale und die Vorhersagespikes der beiden
Anschlüsse unverändert. Er entfernte in jedem gelernten Prüfzustand beide
frühen Quoren. Beide Anschlüsse erreichten danach die gemeinsamen
Ersatzquoren bei **38.000 µs**. Auch hier führte der Gleichstand zu Warten.
Mit von Anfang an eingefrorenen Gewichten und ohne sensorische Bestätigung
im Erwerb blieben die Vorhersagespikes aus. Beide Kontrollen warteten in
**4/4** Proben. Je Bedingung waren **168.820 Zellen, 754.860 Kontakte und
40 Feldorte** vorhanden. Zwei vollständige Replays ergaben exakt dieselben
Antworten einschließlich der quorumbasierten Wartequittung.

Die vertauschte Erwerbsbindung vertauschte die Zahl der vorhergesagten
lokalen Versatzereignisse exakt. Der einfache frühe Weiterweg machte
sowohl einen schwächeren als auch einen stärkeren Vorhersagepfad sofort
motorisch bereit. Damit ist der Verlust vor der Handlungswahl an dieser
Stelle kausal eingegrenzt. Der nächste Eingriff prüft eine gleichzeitige
örtliche Erregungs- und Hemmungskonkurrenz bei identischem Erwerb.
[Versuch mit lokaler Vorhersagekonkurrenz](PROSPECTIVE_COMPARISON_PLAN.md) · [Nativer Graph und Prüfungen](https://github.com/SirGator/NERVA_Modell/blob/59d5fdd69290734857cc3d3d1027b8ba4c2c52d7/research/action_effect/active_blender/local_motion/parallax_forecast/PROSPECTIVE.md)

## Wiederholung

Den verlinkten Host mit `cargo build --release --locked` erstellen. Die
Auswertung läuft ab `NERVA_Modell/research`.

```bash
lab=action_effect/active_blender/debian_viewport/parallax
python3 -B -m action_effect.active_blender.debian_viewport.parallax.prospective_choice \
  --source "$lab/step_transfer/results/observations.json.gz" \
  --confirmation "$lab/step_confirmation/results/observations.json.gz" \
  --binary /pfad/zum/nerva-active-blender-parallax-forecast \
  --binary-sha256 04233c5c35362c558295142eed2cc7bd9dd1ac1221a5080b6408efce4a1dd3a9 \
  --output /pfad/zur/neuen/prospective_choice.json \
  --verify-against "$lab/step_confirmation/results/prospective_choice.json"
```
