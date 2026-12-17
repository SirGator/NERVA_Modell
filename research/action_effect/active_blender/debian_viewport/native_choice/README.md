# Native Kamerawahl in der laufenden Blender-Anwendung

**Der technische Versuch gelang. Der geforderte Verhaltensvorteil
blieb aus.** Das lernende Gewebe bewegte die Kamera 13-mal bei
32 freien Entscheidungen. Die eingefrorene Kontrolle schaffte
vier Bewegungen, die gleichverteilte Zufallswahl 24. Beide aktiven
Netze lösten beide Pfeiltasten aus. Die eingefrorenen Netze
blieben nach jeweils zwei Schritten am Rand.

| Start | Bedingung | Links / Rechts | Bewegungen / 16 | Positionen | Neue Übergänge | Randanschläge |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 95701 | aktiv | 3 / 13 | 7 | 3 | 2 | 9 |
| 95701 | eingefroren | 0 / 16 | 2 | 3 | 1 | 14 |
| 95701 | Zufall | 4 / 12 | 10 | 4 | 4 | 6 |
| 95702 | aktiv | 14 / 2 | 6 | 3 | 2 | 10 |
| 95702 | eingefroren | 16 / 0 | 2 | 3 | 1 | 14 |
| 95702 | Zufall | 6 / 10 | 14 | 4 | 4 | 2 |

Die Tabelle zählt verschiedene Kamerastufen einschließlich der
Mitte und verschiedene gerichtete Übergänge außerhalb des
Vorlaufs. Kein Netz wartete. Die vorab verlangte größere Abdeckung
gegenüber beiden Kontrollen wurde in keinem Start erreicht.
Die beiden Starts teilen dieselbe Szene und unterscheiden sich
auch in der Richtung der Übungsbewegung. Der Vergleich mit dem
früheren GTK-Versuch ist rein beschreibend. Bilddarstellung und
Startwerte änderten sich gemeinsam.
[Sitzungen](results/sessions.csv) · [Schritte](results/steps.csv) ·
[Kriterien](results/summary.json)

## Versuchsaufbau

Blender 4.5.3 lief im jeweiligen Debian-Live-Gast. Der
[modale Operator](../viewport.py) koppelte Links und Rechts an
seitliche Schritte der Kamera von 0,25 Szeneneinheiten. Damit
stehen fünf feste Positionen zur Verfügung. Am jeweiligen Ende
bestätigt die Anwendung die Taste, obwohl die Kamera stehen
bleibt. Das Experiment prüft diese beiden Bedienwege. Allgemeine
Werkzeugwahl und selbstständige Bedienung der Blender-Oberfläche
bleiben offen.

Der [Ablauf](PLAN.md) übernimmt die Motorwahl des
[GTK-Versuchs](../../debian_choice/README.md). Jede Sitzung erhält
einen eigenen netzlosen Gast mit zwei schreibgeschützten Medien.
Die beiden Netze eines Starts verwenden dieselbe Architektur aus
6.543 Zellen und 604.430 Kontakten. Im aktiven Netz bleibt die
Plastizität eingeschaltet, im zweiten ist sie ab Beginn deaktiviert.
Eine externe Kontrolle zieht ihre Pfeiltasten gleichverteilt.

Der Vorlauf mit 16 bestätigten Tasten pendelt zwischen Mitte und
rechtem Nachbarbild für 95701 bzw. linkem Nachbarbild für 95702.
Alle drei Bedingungen erhalten denselben Vorlauf pro Start. Ab der
nächsten Entscheidung bestimmt nur der jeweilige Arm die Richtung.
Bei den 16 folgenden Gelegenheiten bleiben Netz und Blender-Szene
ohne Rücksetzung erhalten. Es gibt keine automatische Randumkehr.

Die vollständigen RGB-Werte des Bildschirms einschließlich der
Anwendungsoberfläche gehen durch den bisherigen Sensor mit 8×8
rezeptiven Feldern. Nur die tonischen Impulse gehen an `propose`.
Vor der Ausführung prüft der Host, dass die aktive Ansicht weiter
sichtbar und unverändert ist. Er sendet die gewählte Taste über
QEMU, prüft Druck, Loslassen und Blenders modale Quittung und liest
den stabilen Bildschirm neu aus. Ein zusätzlicher Bereitschaftsdialog
prüft auf ausstehende Nachrichten. Der bestätigte Motoranschluss
und die aus den beiden vollständigen Bildern ermittelten signierten
Differenzimpulse gehen an `feedback`.

Die Kamerastufe und die nachträglich gemessenen Farbverschiebungen
dienen ausschließlich der Kontrolle. Auch bei einer unveränderten
Kameraposition wird die tatsächliche Bilddifferenz verarbeitet.
Die Darstellungsabweichungen werden weder entfernt noch durch ein
früher gespeichertes Bild ersetzt.

## Prüfung der vollständigen Schleife

Blender bestätigte alle 192 Tastendrücke, darunter 96 im Vorlauf,
64 freie neuronale Vorschläge und 32 freie Zufallsentscheidungen.
Alle sechs Gäste beendeten ihre Folge ohne Abbruch. Innerhalb
jedes Starts stimmten die vollständigen RGB-Prüfsummen und
Rezeptorimpulse der Vorläufe zwischen allen drei Armen überein.
Die beiden aktiven Netze änderten ihre Gewichte im Vorlauf und
während der freien Auswahl. In beiden eingefrorenen Netzen blieben
sie unverändert. Bei der unabhängigen Wiederholung aus den privaten
Bildarchiven und dem nativen Programm stimmten alle Sensorantworten,
Vorschläge und Quittungen exakt mit den protokollierten Daten überein.

Die nachträgliche optische Prüfung ergab bei allen 137 Kameraschritten
einschließlich Vorlauf die erwartete Verschiebung beider Farbkörper.
Beim näheren Körper betrug sie 49,83 bis 50,52 Pixel, beim ferneren
26,90 bis 27,79 Pixel. Für jede Bewegung lieferte der Sensor
Differenzimpulse. Bei allen 55 quittierten Randanschlägen blieben
die Körper stehen und die Differenzantwort stumm. Zwei dieser
Anschläge veränderten jeweils einen Pixel um eine Kanalstufe.

Verglichen mit der ersten Anzeige derselben Kameraposition im
jeweiligen Gast wichen 107 von 178 erneuten Anzeigen einschließlich
Randanschlägen ab. Betroffen waren höchstens zehn Pixel mit höchstens
einer Kanalstufe. Auch eine unveränderte Position kann somit mehrere
RGB-Prüfsummen besitzen. Die Zahl der Kamerastufen ist für diesen
Versuch die aussagekräftigere Abdeckungsgröße.

## Reproduktion

Die [Messdaten](results/observations.json.gz) enthalten die
vollständigen Impulsfolgen, Motorentscheidungen und Tastaturquittungen.
Die [externe Bildprüfung](results/pixels.json) umfasst alle Schritte.
Vollbilder, Gastprotokolle und Anwendungsmedien bleiben im privaten Labor.

Ab `NERVA_Modell/research` prüfen die folgenden Befehle neun Tests und
die öffentlichen Tabellen ohne laufenden Gast. Für die zusätzliche
native Wiederholung den [Motorhost](https://github.com/SirGator/NERVA_Modell/tree/bf030fbbcb9d91f125b99e190829f0f50b05f0cc/research/action_effect/affordance_native_opponent)
in einem separaten Checkout `OPPONENT_REPO` bauen.

```bash
m=action_effect.active_blender.debian_viewport.native_choice
python3 -B -m unittest "$m.test_choice"
python3 -B -m "$m.verify" verify
host="$OPPONENT_REPO/research"
cargo build --offline --locked --release --target-dir "$host/target" \
    --manifest-path "$host/action_effect/affordance_native_opponent/Cargo.toml"
binary="$host/target/release/nerva-affordance-opponent"
python3 -B -m "$m.verify" verify --binary "$binary"
```

Die vollständige unabhängige Prüfung erfordert den ursprünglichen
Binärstand, die unveränderten [Blender-Medien](../README.md) und die
privaten Bildarchive. Die Bilder werden erneut über den nativen
Rezeptorpfad eingelesen. Anschließend werden alle vier neuronalen
Sitzungen erneut ausgeführt und mit den gespeicherten
Zeitpunkten, Impulsen und synaptischen Änderungszahlen verglichen.

```bash
root=../../Messungen/LR-0090-I-active-vision
python3 -B -m "$m.verify" verify --binary "$binary" \
    --assets "$root/viewport-assets" --private "$root/viewport-native-choice"
```

Für eine neue Serie eine separate Arbeitskopie ohne den bisherigen
Ergebnisordner dieser Teilstudie sowie einen frischen privaten
Zielpfad verwenden. Die Prüfsummen der beiden Anwendungsdateien,
des ext4-Mediums, der Programme und des Live-ISO müssen zum
ursprünglichen Versuchsstand passen. Neu erzeugte Medien benötigen
eine eigene Versuchsreihe mit den entsprechenden Prüfwerten.

```bash
lab="$root/viewport-native-repeat"
python3 -B -m "$m.capture" --private "$lab" --assets "$root/viewport-assets" --binary "$binary"
python3 -B -m "$m.verify" write --private "$lab" --assets "$root/viewport-assets" --binary "$binary"
```
