# Gegenprobe der örtlichen Übertragungsgrenze

Im blinden Schrittweitenversuch fiel bei der kurzen Linksfahrt die Antwort
für die linke Fläche in acht von acht Fällen aus. Die Flächenmitte liegt in
der Erwerbsfamilie in dieser Bildhälfte bei etwa 415 Pixeln Höhe, in der
Prüffamilie bei etwa 297 Pixeln. Prüfe deshalb, ob sich die Abdeckung mit
festen gelernten Gewichten ändert, wenn der sensorische Eingang um einen bis
drei Rasterorte nach oben oder unten verlegt wird. Drei Rasterorte
entsprechen 120 Pixeln und damit ungefähr dem beobachteten Versatz.

Der Eingriff verschiebt das gesamte 32×20-Impulsraster in allen drei Bildern
zyklisch um dieselbe Zahl von Zeilen. Zeiten, Kanalwerte und horizontale
Abstände bleiben gleich. Die Kreislaufkante liegt außerhalb der beiden
ausgewerteten Flächen. Diese Gegenprobe arbeitet mit synthetisch verlegten
Impulsen aus den vorhandenen Bildfolgen. Die Kameraaufnahmen und Gewichte
bleiben die des bisherigen Versuchs. Sie prüft eine mögliche Ortsbindung,
keine neue physische Validierung und keinen neuen Parameterwert.

Vergleiche bei unveränderter zweiter Motorkopie das örtliche Frühsignal für
beide Flächen, getrennt für kurze Links- und kurze Rechtsfahrten. Nutze in der
Auswertung den gleich verschobenen Aperturmittelpunkt des Bildes B. Die
unverschobene Kontrollmessung muss die veröffentlichte blinde Auswertung
exakt wiedergeben. Berichte im selben Fenster die tatsächliche spätere
sensorische Antwort nach C, damit der Eingriff den Eingang und den
Vorhersageweg getrennt prüfen kann.

Eine zusätzliche Auswertung verlegt nur das Beobachtungsfenster auf der
unveränderten nativen Antwort. Die Gegenrichtung dieser Kontrolle hält das
ursprüngliche Fenster bei verlegtem Reiz fest. Beide zählen außerdem separat
an den physischen Rasterorten (420, 260) und (420, 420), die vorher für den
fehlenden beziehungsweise benachbarten Signalweg identifiziert wurden.

## Beobachtung

Für die kurze Linksfahrt blieb das frühe Feld bei (420, 260) in allen acht
Fällen und bei allen sieben Rasterversätzen stumm. Der Nachbar bei (420, 420)
erzeugte unverschoben **116** frühe Spikes mit dem erwarteten Vorzeichen.
Ein um 40 Pixel verschobenes Beobachtungsfenster erfasste diese **116**
Spikes bereits bei unverändertem Eingang. Die Verschiebung des Reizes um
dieselbe Strecke führte im verschobenen Fenster zu **187** Spikes. Im
ursprünglichen Fenster erschien weiterhin kein frühes Signal für die linke
Fläche. Die tatsächliche spätere Antwort lag unter allen Verschiebungen an
beiden Flächen in **8/8** Fällen vor. Die Verschiebung veränderte damit die
Stärke im Nachbarfeld und die gemessene Zuordnung, während die ursprünglich
fehlende Verbindung am getesteten Ort stumm blieb. [Einzelwerte](step_transfer/results/vertical_probe.json)

Die beiden nativen Ausführungen ergaben dieselbe vollständige Antwortfolge.
Der feste diagnostische Analysecode speichert zusätzliche Auswertefenster,
ohne die Reize oder neuronale Regeln des ursprünglichen Schritttests zu ändern.

```bash
lab=action_effect/active_blender/debian_viewport/parallax/step_transfer/results
python3 -B -m action_effect.active_blender.debian_viewport.parallax.step_vertical_probe \
  --archive "$lab/observations.json.gz" --reference "$lab/learning.json" \
  --binary /pfad/zum/nerva-active-blender-parallax-forecast \
  --output /pfad/zur/neuen/vertical-probe.json --verify-against "$lab/vertical_probe.json"
```
