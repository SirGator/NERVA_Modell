# Vier Motoranschlüsse in der laufenden Blender-Anwendung

**Die aktive Aktionsspur verhinderte vier direkte Wiederholungen wirkungsloser Tasten gegenüber der unterbrochenen Variante.** Beide Varianten besuchten nur drei von 25 Positionen. Die Gleichverteilung erreichte zehn und erschloss 13 neue gerichtete Übergänge. Das [vorab festgelegte](PLAN.md) Kriterium für kurzfristige Anpassung wurde in diesem Start erreicht, das für Exploration verfehlt.

[Alle Schritte](results/steps.csv) · [Vier Sitzungen](results/sessions.csv) · [Auswertung](results/summary.json) · [Vollständige Motor- und Rezeptorsignale](results/observations.json.gz) · [Bildkontrolle](results/pixels.json.gz)

| Arm | Bewegung / 32 | Randanschlag | Direkt wiederholt | Positionen / 25 | Neue Wege | Links / rechts / unten / oben |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Aktiv | 22 | 10 | 0 | 3 | 2 | 0 / 0 / 22 / 10 |
| Hemmung unterbrochen | 19 | 13 | 4 | 3 | 2 | 0 / 0 / 23 / 9 |
| Eingefroren | 2 | 30 | 29 | 3 | 1 | 0 / 0 / 32 / 0 |
| Gleichverteilt | 26 | 6 | 0 | 10 | 13 | 6 / 8 / 13 / 5 |

Die neue physische Serie verwendete vier isolierte, netzlose Debian-Live-Gäste und die [Kamera im 5×5-Feld](../README.md). Jede Sitzung begann mit dem gleichen RGB-Bild. Die drei neuronalen Varianten erhielten vorher zweimal die ersten acht gemessenen Hin- und Rückwege aus der Mitte, mit vollständiger Abdeckung aller vier Motoranschlüsse. Diese 48 archivbasierten Erfahrungen sind keine neuen Tastendrücke. Die tonischen Impulse des ursprünglichen 8×8-Sensors wurden aus den erhaltenen Pilotbildern neu erzeugt. Die archivierten phasischen Antworten stimmten exakt mit der erneuten Berechnung überein. Alle acht bekannten gerichteten Übergänge wurden bei der Zählung neuer Wege auch in der Zufallskontrolle ausgeschlossen.

Danach bestimmte ausschließlich der [native Host](https://github.com/SirGator/NERVA_Modell/tree/22ce66c8746cb76a096de151c49dd7a8e4949448/research/action_effect/affordance_native_opponent) mit 11.178 Zellen und 1.208.516 Kontakten oder die separat festgelegte Zufallsauswahl die Tasten. Pro simulierten 64 ms erfolgte eine Entscheidung innerhalb von 43 ms. Im Labor dauerten die 32 zusammenhängenden freien Schritte pro neuronaler Variante 45,5 bis 50,8 Sekunden ohne Start und Einübung. Nur die signierten tonischen Impulse des vollständigen aktuellen Bildes erreichten den Host vor der Wahl. Nach der physischen Ausführung erhielt er den bestätigten Anschluss und die frischen Differenzimpulse. Keine Positions- oder Bewertungssignale gingen an das Modell.

## Zeitliche Konkurrenz der vier Ausgänge

**Bei allen 32 aktiven Wahlen erreichten beide horizontalen Ausgänge ein gültiges Quorum.** Links erreichte es stets bei 19.161 µs und Rechts bei 19.241 µs. Beide waren immer später als der Gewinner. In 22 Fällen gewann Unten bei 19.001 µs mit 160 bzw. 240 µs Vorsprung. In zehn Fällen gewann Oben bei 19.081 µs mit 80 bzw. 160 µs Vorsprung. Auch die frühen Zeiten blieben konstant. In der Anschlussreihenfolge Links, Rechts, Unten, Oben lagen die Vorbereitungen bei 15.161, 15.241, 15.001 und 15.081 µs, die Bereitschaft bei 15.831, 15.911, 15.671 und 15.751 µs. Die [nachträgliche Zeitdiagnose](test_live.py) prüft diese Werte direkt auf den unveränderten Ereignissen.

An der vierten freien Wahl liefen beide lernenden Varianten erstmals auseinander. Nach drei gleichen Eingaben lag dasselbe Bild vor. Beide Varianten erzeugten bei 421 µs ein Hemmsignal für Unten. Das angeschlossene Signal unterdrückte dessen Quorum. Oben gewann vor beiden horizontalen Kandidaten. Bei abgetrennter Leitung gewann erneut Unten. Die aktive Folge wiederholte danach denselben lokalen Wechsel aus einem unwirksamen Anschlag und zwei Rückbewegungen am unteren Rand.

Das früheste eindeutige Quorum entschied hier durchgängig zugunsten der vertikalen Achse. Beide horizontalen Kandidaten waren im Signal vorhanden. Eine allgemeine Unfähigkeit zu horizontalen Entscheidungen oder eine erlernte Bevorzugung der vertikalen Achse lässt sich aus dieser einen Initialisierung nicht herleiten. Ein geeigneter Folgeversuch variiert die zeitliche Reihenfolge der Motoranschlüsse bei fester Geometrie, Reizfolge und gleichem Kontaktbudget.

## Integrität

Alle 128 Gelegenheiten führten zu einem bestätigten Tastendruck mit Freigabe und passender Blender-Meldung, darunter 96 native Wahlen. Keine Wartefälle, Ausfälle oder Ersatzläufe. Die externe Kontrolle beider Bildachsen stimmte in allen 128 Fällen mit der Bewegung überein. Die 69 Bewegungen erzeugten Differenzimpulse, die 59 Anschläge blieben phasisch stumm. Fünf der Anschläge veränderten das Raster geringfügig. Bei 86 von 113 erneuten Beobachtungen einer Position wich das Bild gegenüber der ersten Aufnahme an dieser Stelle um höchstens eine Kanalstufe ab. Die vollständigen Impulse, die neuronalen Antworten und Gewichtsänderungen wurden exakt wiederholt. Die dauerhafte VM blieb unberührt.

## Prüfung und Wiederholung

Ab `NERVA_Modell/research` prüfen die ersten beiden Aufrufe die archivierten Daten ohne Gast. Die optionale vollständige Prüfung verwendet den separat gebauten [Motorhost](../../outcome_live/README.md), das ursprüngliche Blender-Medium, die privaten Bilder und die unveränderten Sensorprogramme. Persönliche Dateipfade oder RGB-Bilder sind im öffentlichen Archiv nicht enthalten.

```bash
m=action_effect.active_blender.debian_viewport.plane.live_choice
python3 -B -m unittest "$m.test_live"
python3 -B -m "$m.verify" verify
python3 -B -m "$m.verify" verify --binary "$binary"
root=../../Messungen/LR-0090-I-active-vision
python3 -B -m "$m.verify" verify --binary "$binary" --assets "$root/viewport-assets" \
    --private "$root/viewport-plane-choice" --pilot "$root/viewport-plane"
```

Eine frische Messung benötigt einen separaten Checkout ohne Ergebnisordner dieser Teilstudie und einen unbenutzten privaten Ablageort. Der Pilot bleibt erhalten.

```bash
lab="$root/viewport-plane-choice-repeat"
python3 -B -m "$m.capture" --private "$lab" --pilot "$root/viewport-plane" \
    --binary "$binary" --assets "$root/viewport-assets"
python3 -B -m "$m.verify" write --private "$lab" --pilot "$root/viewport-plane" \
    --binary "$binary" --assets "$root/viewport-assets"
```
