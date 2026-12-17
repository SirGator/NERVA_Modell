# Neue Formen bestätigen den Engpass der blinden Tiefenvorhersage

Das unveränderte native Gewebe sagte vor der nächsten Aufnahme bei
**8/8** Kamerafahrten die richtige Bewegungsrichtung voraus. Die
relative Feldordnung für nahe und ferne Formen stimmte dabei in **4/8**
Fällen. In **0/4** Tiefenpaaren wechselte sie korrekt auf die jeweils
nähere Form. Das vorab bestimmte Richtungsziel wurde erreicht, das
Tiefenziel verfehlt. [Vorabplan](NATIVE_PLAN.md) · [Native Einzelantworten](results/native.json.gz)

| Messung | Richtige Richtung | Richtung und Tiefenordnung | Vollständig richtige Tiefenpaare |
| --- | ---: | ---: | ---: |
| Gelernt, vor C | 8/8 | 4/8 | 0/4 |
| Eingefroren, vor C | 0/8 | 0/8 | 0/4 |
| Bestätigungsweg beim Erwerb getrennt, vor C | 0/8 | 0/8 | 0/4 |
| Gelernt, Vorgängerpfad im Test getrennt, vor C | 0/8 | 0/8 | 0/4 |
| Tatsächliches C eingelesen, alle drei Erwerbsarme | 8/8 | 8/8 | 4/4 |

Beide Bildpräfixe eines Tiefenpaares enthielten bytegleiches B und die
gleiche Aktionskopie. Der Sitz der Messfenster war identisch. Nur A konnte
die Tiefe vor weiterer Bewegung verraten. Die früheren Feldantworten
änderten sich mit A, doch in jeder Familie behielt blind dieselbe
Bildseite den höheren schnellen Anteil. Ein fester Rang je Familie und
Aktion könnte unter diesen Bedingungen ebenfalls vier Einzeltreffer
erreichen. Bei reiner Drehung stimmten die nativen Vorhersagen für alle
drei Aktionen über beide Tiefenzustände exakt überein. In allen sechs
Warteproben blieb die blinde Vorhersage stumm.

Alle Arme hatten **166.892 Zellen, 515.652 Kontakte und 40 Felder**.
Der unveränderte Erwerb lief über 96 Quellerfahrungen. Kein Rohbild, kein
vollständiger Rezeptorcode und keine vollständige Rezeptoradressmenge
überschnitt sich zwischen Erwerb und Prüfung. Die frühe Aktivität war
jeweils bitgleich mit oder ohne später eingelesenes C. Es gab zwei neue
Form- und Farbfamilien, einen festen Netzaufbau und keine Anpassung am
Prüfmaterial. Die Paarergebnisse belegen einen Unterschied zwischen
gelernter Vorhersage der Bewegungsrichtung und der ausbleibenden
Übertragung der relativen Tiefenordnung bis in den Vorhersagecode.
[Physische Aufnahmen und Kontrolle mit reiner Drehung](README.md) · [Mathematische Grenze bei identischem Bild](https://github.com/SirGator/NERVA_Math/blob/d7cddec57496aee0b900ae3df8052734abcd104d/research/lean/Research/Perception/MonocularParallax.lean#L63-L92)

## Wiederholung

Ab `NERVA_Modell/research` mit dem bereits eingesetzten
[Drei-Zustands-Host](https://github.com/SirGator/NERVA_Modell/blob/570291513e9b354dc7df19330ee656d816db113c/research/action_effect/active_blender/local_motion/parallax_forecast/EVIDENCE.md) ausführen.
Zwei Hostläufe reproduzierten das komprimierte Ergebnis bytegleich.

```bash
lab=action_effect/active_blender/debian_viewport/parallax
python3 -B -m action_effect.active_blender.debian_viewport.parallax.shape_transfer.native \
  --source "$lab/step_transfer/results/observations.json.gz" \
  --capture "$lab/shape_transfer/results/observations.json.gz" \
  --binary "$host" --output "$neue_ausgabe" \
  --verify-against "$lab/shape_transfer/results/native.json.gz"
```
