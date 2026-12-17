# Das lokale Relais erhält die Tiefenordnung bei gleich großen Schritten

Auf den unabhängig aufgenommenen Blender-Formen sagte das Gewebe mit
lokaler Betragsweitergabe **8/8** Bewegungsrichtungen und **8/8** relative
Tiefenordnungen voraus. Es traf **4/4** vollständige Tiefentausche. Die
gleich große Scheinkontrolle traf ebenfalls alle Richtungen, aber nur
**4/8** Ordnungen und **0/4** vollständige Paare. Eingefroren und mit
unterbrochener Bestätigung beim Erwerb blieben die blinden Antworten
in beiden Schaltungen aus. [Vorabplan](CARRY_PLAN.md) · [Lokales Relais](results/native-carry.json.gz) · [Scheinkontrolle](results/native-sham.json.gz)

Beide Modi verwendeten **167.212 Zellen, 554.596 Kontakte und 40 Felder**
mit demselben lokalen Lernverfahren und denselben 96 Erwerbserfahrungen.
Der weiterhin gelernte Richtungsweg schaltet im Versuch ein lokales
Relais frei. Es behält den Betrag des vorherigen Versatzes an seiner
neuronalen Position bei. Der Host gibt A, B und den gewählten
Motoranschluss weiter. Er steuert weder die Magnitudenweiterleitung noch
die Tiefe. Die Schnittprobe am Vorgängerpfad entfernte im Test alle acht
blinden Antworten. Die Antworten nach Einlesen von C waren zwischen den
beiden Modi exakt gleich. In den Drehpaaren blieb die gesamte
Vorhersage beim Tiefentausch gleich. Bei Warten gab es keine
Vorhersageereignisse. Zwei vollständige Replays pro Modus ergaben
bytegleiche Ergebnisarchive.

Die benutzten Blender-Aufnahmen waren vom Erwerb getrennt und lagen
bereits für die vorherige Diagnose vor. Die Gewebepositionen änderten
sich während des Lernens nicht. Die relative Tiefenordnung ist eine
einzelne Eigenschaft der vorhergesagten Bewegung. Hier wurden gleich
große Schritte geprüft. Allmähliche Größenanpassung, verdeckte Formen,
vollständige Bildrekonstruktion und die Nutzung dieses Rangs bei einer
frei gewählten Kamerafolge bleiben offen.

Ein separater Vergleich mit **15** exakt gepaarten Fällen für Schrittweiten
0,20 und 0,30 zeigte die Grenze der festen Betragsübernahme. Das Relais
ordnete den größeren Schritt in **4/15** Fällen richtig ein, in den übrigen
elf Fällen entstand ein Gleichstand. Die gleich große Scheinkontrolle
erhielt die Schrittweitenordnung in **15/15** Fällen. Beide Varianten
lieferten in diesem Vergleich **30/30** richtige Richtungszeichen.
[Rust-Host und Wiederholung der Schrittweitenkontrolle](https://github.com/SirGator/NERVA_Modell/blob/fbb09df0c1179ee6fa6fed08df7608d9b4dd283c/research/action_effect/active_blender/local_motion/parallax_forecast/MAGNITUDE_CARRY.md) · [Lean-Modell für Betrag und Rang](https://github.com/SirGator/NERVA_Math/blob/62d6bbc7f7ba39b9687e7dbf91687b84d825c092/research/investigations/Baby1StepTransfer.md) · [Gemeinsamer nativer Lauf beider Pfade](DUAL.md)

## Wiederholung

Der Host ist derselbe für beide Ergebnisse. Ab `NERVA_Modell/research`
mit dem in [CARRY_PLAN.md](CARRY_PLAN.md) festgelegten Material ausführen.
Der verwendete Build hat SHA-256
`76c2475f40b7c248eec0db6a1dd4f4ec10d1040d7f5ede61678f7b97d9a5f791`.

```bash
lab=action_effect/active_blender/debian_viewport/parallax
for mode in carry sham; do
  python3 -B -m action_effect.active_blender.debian_viewport.parallax.shape_transfer.native \
    --source "$lab/step_transfer/results/observations.json.gz" \
    --capture "$lab/shape_transfer/results/observations.json.gz" \
    --binary "$host" --magnitude-relay "$mode" \
    --output "/pfad/zur/neuen/native-$mode.json.gz" \
    --verify-against "$lab/shape_transfer/results/native-$mode.json.gz"
done
```
