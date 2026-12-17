# Übertragung auf zwei neue Blender-Szenen unter Debian

**40 von 40 Tasten wurden in Blender quittiert.** Die unveränderte lokale Bewegungsschaltung erkannte die Richtung bei allen 32 Kameraschritten. An den acht Randanschlägen und in 40 Wartefenstern blieben ihre Richtungssignale aus. Beide Rezeptorauflösungen wurden nachträglich an denselben gespeicherten Vollbildern gemessen. Die Tastenfolge stand vorher fest. Der Versuch prüft, welche Information für ein späteres neuronales Modell tatsächlich verfügbar ist.

[Vorabplan](PLAN.md) · [Beobachtungen und Impulse](results/observations.json.gz) · [Einzelschritte](results/steps.csv) · [Auswertung](results/summary.json)

## Neue physische Eingaben

Vier frische, netzlose Debian-Gäste öffneten Blender 4.5.3 mit der [bekannten Kamera](../viewport.py). Jede der beiden Szenen wurde zweimal von der Mittelstellung aus durchlaufen, einmal zuerst nach links, einmal zuerst nach rechts. Die eigentliche Blender-Anwendung zeichnete die Ansicht unter Debian. Pro Gast wurden beide Tasten aus allen fünf Stellungen je einmal ausgeführt, jeweils mit einer Wartebeobachtung unmittelbar davor. Die beiden schreibgeschützten Medien, die Anwendungseinstellungen und die Schrittweite blieben über alle Gäste gleich. Der dauerhafte Desktop war an der Erfassung unbeteiligt.

| Beobachtung | Helle Welt und neue Objektfarben | Gespiegelte, versetzte und verkleinerte Körper |
| --- | ---: | ---: |
| Eingaben mit Druck, Freigabe und passender Blender-Meldung | 20/20 | 20/20 |
| Beobachtete Änderungen der Kamerastellung | 16/20 | 16/20 |
| Randanschläge mit geändertem RGB-Bild | 2/4 | 0/4 |
| Wartefenster mit geändertem RGB-Bild | 0/20 | 0/20 |
| Mittlerer Betrag der Bildverschiebung Cyan / Bernstein | 50,02 / 27,40 px | 50,30 / 27,35 px |
| Verschiedene vollständige RGB-Bilder | 8 | 5 |
| Unterschiedliche tonische Adressmengen bei 8×8 und 32×20 | je 5 | je 5 |
| Tonische Pulse pro Vollbild bei 8×8 | 305–314 | 275–284 |
| Tonische Pulse pro Vollbild bei 32×20 | 1.795–1.804 | 1.558–1.574 |
| Kalibrierte phasische Pulse bei einer Bewegung | 39–54 | 35–48 |

Bei den beiden Randabweichungen änderte sich je ein Pixel um eine Kanalstufe. Bei 12 von 32 Beobachtungen einer bereits besuchten Stellung in der hellen Szene wichen gegenüber dem ersten Bild dieser Stellung höchstens zwei Pixel um eine Stufe ab. In der gespiegelten Szene blieben alle 32 Wiederbeobachtungen bytegleich. Die vollständigen Bilder wurden unverändert durch beide Sensorpfade verarbeitet.

Bei allen **30 wiederholt beobachteten Paaren aus Szene, Stellung und Eingabe** stimmten die tonischen Vorher- und Nachherimpulse beider Auflösungen und die beiden phasischen Antworten über die Besuche hinweg exakt überein. Das umfasst zehn Paare pro Szene mit einer echten Taste und fünf mit Warten. Sowohl die frühere als auch die kalibrierte phasische Auslese registrierten alle 32 Bewegungen ohne Fehlalarm. Die Untersuchung trennt deshalb die beiden Empfindlichkeiten hier nicht.

## Sensorkontrollen

Die lokale Bewegungsschaltung erhielt ausschließlich zwei zeitlich geordnete 32×20-Pulslisten pro Übergang. Der externe Beobachter verglich die neuronale Richtungsanzeige mit der Kamerameldung und prüfte zusätzlich die Verschiebung beider farbigen Körper. Er verwendete denselben festen Ausleseschwellwert wie beim [ersten Versuch in Blender](../README.md). Geschnittene oder verspätete Zuleitungen lieferten keine richtige Richtung. Die räumliche Vertauschung des zweiten Bildes erzeugte auch bei stillstehender Kamera Evidenz.

| Schaltung | Richtige Richtung bei Bewegung | Keine Evidenz bei gleicher Kamerastellung |
| --- | ---: | ---: |
| Unverändert | 32/32 | 48/48 |
| Spalten im Folgebild permutiert | 0/32 | 0/48 |
| Frühe Zuleitung getrennt | 0/32 | 48/48 |
| Späte Zuleitung getrennt | 0/32 | 48/48 |
| Zweite Zuleitung verspätet | 0/32 | 48/48 |

Alle vier Gäste beendeten ihre vorgesehene Folge. Es gab keinen Ersatzlauf und keinen Ausschluss. Vier Starts über zwei Szenen wiederholen dieselbe begrenzte Kamerageometrie. Die 80 Beobachtungen sind abhängig. Zu den Grenzen gehören die unveränderte Tastenbelegung, die festen Randstellungen und die gleichzeitige Änderung mehrerer sichtbarer Eigenschaften. Der Befund erlaubt keine Aussage über selbst gewählte Handlungen, Erinnerung oder gelernte Generalisierung.

## Öffentliche Prüfung

Ab `NERVA_Modell/research` sind die ersten drei Prüfungen ohne private Aufnahmen oder Gast ausführbar. Das Archiv enthält 13 verschiedene Bildprüfsummen und 32 unterschiedliche geordnete Bildpaare. Die 80 Einträge unter `sessions[].rows` bleiben der Nenner. `reports` hält Tastendruck und Freigabe fest, `event` die unabhängige Bestätigung aus Blender. `before` und `after` adressieren `stimuli` für 32×20 und `coarse` für 8×8. `phasic` ordnet dem geordneten Hashpaar `pair` die kalibrierten Pakete `pulse` und die früheren Pakete `old` zu. Je Paket stehen zuerst die Mikrosekunden und dann die signierte Kanaladresse. Kamera- und Bildmetadaten bleiben externe Messwerte.

```bash
m=action_effect.active_blender.debian_viewport.transfer
python3 -B -m "$m.export" verify
python3 -B -m "$m.analyze" verify
python3 -B -m unittest "$m.test_transfer"
```

Der [native Bewegungspfad](https://github.com/SirGator/NERVA_Modell/blob/a6329d6ed529c9a3bb043ab861df6fe0f39bdba1/research/action_effect/active_blender/local_motion/native/README.md) kann zusätzlich aus den archivierten 32×20-Paketen wiederholt werden. Mit den privaten Rohdaten prüft der zweite Aufruf außerdem RGB-Prüfsummen, beide Rezeptorauflösungen, phasische Antworten und externe Bildmessungen. Die Referenzprüfung verlangt die ursprünglichen Binärprüfsummen. Eine weitere Erfassung gehört in ein neues Verzeichnis.

```bash
python3 -B -m "$m.export" verify --motion "$MOTION_BINARY"
python3 -B -m "$m.export" verify --motion "$MOTION_BINARY" --private "$PRIVATE" \
  --assets "$ASSETS" --sensor "$SENSOR_BINARY"
```

## Neue Erfassung

`ASSETS` enthält die ursprünglichen drei [Startdateien](../README.md) und bleibt unverändert. `PRIVATE` ist ein frischer privater Pfad außerhalb von Git. `BLENDER` verweist auf Blender 4.5.3. Beide Sensorprogramme für 8×8 müssen wie im [Kameraversuch mit nativer Wahl](../native_choice/README.md) verfügbar sein. `SENSOR_BINARY` bezeichnet den 32×20-Build. `MOTION_BINARY` bezeichnet den unveränderten Bewegungsdetektor. Neue Kameradateien können eigene Dateiprüfsummen erhalten.

```bash
umask 077
task=action_effect/active_blender/debian_viewport/transfer
mkdir "$PRIVATE" && mkdir "$PRIVATE/scenes"
BLENDER_USER_CONFIG="$(realpath "$PRIVATE/scenes")" "$BLENDER" --background --factory-startup \
  --disable-autoexec --python-exit-code 1 --python "$task/prepare.py" -- "$PRIVATE/scenes"
python3 -B -m "$m.capture" --private "$PRIVATE" --assets "$ASSETS"
python3 -B -m "$m.export" record --archive "$PRIVATE/observations.json.gz" --private "$PRIVATE" \
  --assets "$ASSETS" --sensor "$SENSOR_BINARY" --motion "$MOTION_BINARY"
```
