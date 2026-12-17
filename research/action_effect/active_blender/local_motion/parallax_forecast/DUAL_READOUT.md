# Gelernter Folgebetrag und lokaler Betragstransport im selben Gewebe

In einem gemeinsamen Gewebe blieben beide frühzeitigen
Bewegungsantworten exakt erhalten. Die vollständigen primären
und parallelen Spuren entsprachen bei allen 42 Prüfbedingungen
den jeweiligen getrennt ausgeführten Referenzen. Das galt sowohl
mit verdecktem C als auch bei späterer Eingabe von C. Auch während
aller 96 Erwerbsepisoden stimmten die relativen Spikezeiten,
lokalen Bestätigungen und Gewichtsänderungsprotokolle überein.
[Native Spuren und Einzelwerte](dual_readout_results.json.gz)

| Ausgabepopulation | Gleichhub Rückkehr, Zeichen und Nah-Fern-Rang | Gleichhub Fortsetzung, Zeichen und Nah-Fern-Rang | Ungleichhub, größere Folge richtig eingeordnet |
|---|---:|---:|---:|
| Gelernter Folgeversatz | 1/6 | 1/6 | 15/15 |
| Weitergeleiteter Vorgängerbetrag | 5/6 | 5/6 | 4/15 |

Die Zeichen der gleich großen Bewegungen stimmten in beiden
Ausgaben in allen zwölf Proben. Der zweite Weg lieferte unter
wechselnden Schrittlängen die vorab bekannte Einschränkung des
festen Betragstransports. Die primäre Ausgabe behielt ihren Vorteil
in diesen Fällen im selben Netz. Bei eingefrorenem Erwerb und
unterbrochener Bestätigung blieben beide Ausgaben früh stumm. Die
anatomische Scheinkontrolle lieferte nur die primäre Ausgabe mit
identischer Wellenform.

## Aufbau und Reichweite

`magnitude_relay: "dual"` behält den bisherigen lokalen Weg vom
gelernten Folgeversatz zum primären schnellen und langsamen Feld.
Die zusätzliche Population verwendet denselben lokalen B-Anker und
das gelernte Vorzeichen derselben Routen. Innerhalb des zugehörigen
Felds empfängt sie alle passenden Vorzeichenereignisse und
transportiert den Betrag der vorherigen Korrespondenz. Beide Wege
haben getrennte Träger und Feldzellen an denselben Ortskoordinaten.
Das zweite Relais liefert denselben Zeitversatz von 100 µs bis zur
Trägerschwelle und dieselben räumlichen Phasen wie das einzelne Carry.
[Vorabplan](DUAL_READOUT_PLAN.md)

Der Modus `dual_sham` enthält dieselben Zellen und Kontakte. Die
Kontakte von den Richtungsrelais zur zusätzlichen Population sind
dort deaktiviert. Der Beobachter erhält `forecast` und `early` aus
dem primären Feld und unter `parallel` dieselben Informationen aus
dem zweiten Feld. Beide Ausgaben stammen aus nativen Spikeereignissen.
Der Anfrage- und Lernpfad verwendet diese Auslesung nicht.
Alle vier Dual-Arme verwenden 205.676 Zellen, 631.204 Kontakte
und 40 Felder. Gegenüber den einzelnen Betragsvarianten kommen für
den gleichzeitigen Betrieb 38.464 Zellen und 76.608 Kontakte hinzu.

Der Versuch umfasst zwei bereits ausgewertete optische Bedingungen.
Der gemeinsame Trainingsteil verarbeitet dieselben 96
Erwerbsepisoden mit zeitgebundenen lokalen Bestätigungen.
Die sechs Innenraumpaare prüfen gleich große Rückkehr
und Fortsetzung. Die 15 exakten Größenpaare prüfen unterschiedliche
Hübe am selben Bildpräfix. Der Vergleich untersucht gleichzeitige
Verfügbarkeit beider Signaltypen. Eine flexible Wahl zwischen diesen
Wegen und ihr Einfluss auf eigenständige Handlungen sind Folgefragen.

## Reproduktion

Der Vergleich verwendet den veröffentlichten Vorläufer als
unabhängig ausführbare Referenz. Sein SHA-256 lautet
`76c2475f40b7c248eec0db6a1dd4f4ec10d1040d7f5ede61678f7b97d9a5f791`.
Das Dual-Release-Binary ausgehend von Quellcommit
`7c8c0e15cfa3dab72793e7281ba93a72f3db0734`, mit NERVA-Kern
`6080dca17177925178b4e64656757a212420207e`, hat SHA-256
`5c66ce2179874a23b9e89267448903fb469dd8e850a6112275219874d48e0062`.
Das Ergebnisarchiv hat SHA-256
`84dff44d51a427b7ccbc06c51f09dcb868f8af4545eecf577188d9a250b0520d`.
Die unabhängige Wiederholung erzeugte eine bytegleiche Datei.
Acht Unit-Tests, der Kaltstart-Test und zwölf bytegleiche
Vergleiche der bisherigen Auftragsvarianten bestanden. Die
bisherigen Anfragen umfassen Batch-Aufträge, beide
Einzelwegvarianten und die vier Motor-Auslesen.

Die öffentlich versionierte [Datenauswertung](https://github.com/SirGator/NERVA_Modell/tree/579c95fb85d801a963b9c462c5174cde5864166c/research/action_effect/active_blender/debian_viewport/parallax)
steht unter `DATA_REPO` zur Verfügung. Ab dem Verzeichnis
`parallax_forecast` mit dem genannten Binärprogramm unter `host`
und dem separaten Vorläufer-Binary unter `standalone` ausführen.

```bash
data="$DATA_REPO/research/action_effect/active_blender/debian_viewport/parallax"
PYTHONPATH="$DATA_REPO/research" python3 -B dual_readout_replay.py \
  --source "$data/step_transfer/results/observations.json.gz" \
  --confirmation "$data/step_confirmation/results/observations.json.gz" \
  --reference "$standalone" --binary "$host" \
  --binary-sha256 5c66ce2179874a23b9e89267448903fb469dd8e850a6112275219874d48e0062 \
  --output "$neue_ausgabe" --verify-against dual_readout_results.json.gz
```
