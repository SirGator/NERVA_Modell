# Gelernte native Wahl im realen Kameragast

Zwei frisch gestartete Debian-Gäste zeigten dieselbe bekannte
Blender-Erscheinung. Der feste Anlauf endete jeweils bei
Kameraposition +0,60. Im Anschluss legte allein der native
Vorschlag den tatsächlichen Tastendruck oder das Warten fest.
Port 0 war in beiden Gästen die Aufwärtstaste und versuchte
eine weitere Fahrt nach außen. Port 1 blieb die Abwärtstaste
und konnte die Kamera nach innen bewegen. Nur die Zuordnung
dieser Anschlüsse in den 24 Erwerbserfahrungen aus der
ursprünglichen Quellfamilie wurde zwischen den Armen verändert.
[Vorabplan](PLAN.md) · [Prüfprotokoll](results/summary.json)

Beide Gäste sahen vor der Wahl **bytegleiche Bilder A und B und
dieselben vollständigen 32×20-Impulsfolgen**. Keine dieser Zeitfolgen
und keine vollständige Menge ihrer aktiven Rezeptoradressen kam in
den Erwerbsfällen vor. Beide Arme verwendeten 171.380 Zellen und
765.100 Kontakte.

| Erwerb | Native Wahl und reale Taste | Tatsächliche Kameraposition nach C | Verschiebung nah / fern | Fork mit unterbrochenem Vorhersageweg |
| --- | --- | ---: | ---: | --- |
| Originale Portzuordnung | Port 1, unten | +0,30 | 66,00 / 33,21 px | Warten |
| Vertauschte Portzuordnung | Port 0, oben | +0,60 | 0,00 / 0,00 px | Warten |

Die Kamera quittierte im zweiten Arm den Druck auf die
Aufwärtstaste am Rand. Das daraufhin aufgenommene C war
bytegleich zu B. Im ersten Arm änderten sich die sichtbare
Position beider Flächen und die tonischen Rezeptorimpulse.
Beide Bestätigungen führten den nativen Sitzungszähler von
24 auf 25.

Bei der Unterbrechung blieben die Vorbereitungszeitpunkte und
die Zahl der Vorhersagespikes je Motorweg gleich. Im
ursprünglichen Arm entfielen auf die beiden Wege 25 und
33 Spikes, im vertauschten Arm 33 und 25. Die intakten
Vorschläge ließen den jeweils gewählten Motorweg bei
22.000 µs im Simulationsfenster das Quorum erreichen.
Der andere Weg erreichte es bei 38.000 µs. Mit unterbrochenem
Weg warteten beide nativen Kopien.

## Zeitfolge und Reichweite

Der Vorschlag erhielt ausschließlich die gerade aufgenommenen
Vollbilder A und B nach unveränderter Feinrasterkodierung. Die
zuvor real erreichte Kamerakoordinate war ausschließlich
Teil des externen Versuchsprotokolls. Auch die Fork-Proben
waren blind für C. Der intakte Fork wurde mit dem
autoritativen Vorschlag verglichen. Die Unterbrechung der
Vorhersage-Motor-Verbindungen wurde nur in einer nicht
übernommenen Kopie gemessen.

Die tatsächliche Taste wurde erst nach vollständiger
Speicherung des Vorschlags gesendet. Anschließend wurde
das neue Bild C aufgenommen und zusammen mit dem tatsächlich
ausgeführten Port bestätigt. Die externe Optikmessung
untersuchte beide Flächen im realisierten Folgebild.
Die nativen Antworten lagen 11,426 und 14,236 ms vor dem
Tastendruck vor. Ihre private Speicherung war 3,992 und
3,994 ms vorher abgeschlossen.
Warten hätte auch im originalen Versuchsablauf als
eigene bestätigte Gelegenheit zählen können.

Der gepaarte Gastversuch enthält einen vorab gewählten
rechten Randfall aus einer schon untersuchten Familie.
Er untersucht den geschlossenen Weg von lokaler
Erfahrung über eine native Wahl bis zur realen
Tastenausführung. Weitere Umgebungen und wiederholte
freie Wahlfolgen wurden hier nicht erhoben.

## Exakte Wiederholung

Die native Wiederholung kodiert die privaten RGB-Bilder
A, B und C erneut. Sie reproduziert initialen Lernstand,
beide Forks, autoritativen Vorschlag und Übernahme der
wirklich bestätigten Aktion. Gestartet wird dabei kein
Blender-Gast und keine Taste wird erneut gesendet. Die
öffentlichen Ergebnisse enthalten die relevanten Zählungen,
Zeitabstände, Reizprüfsummen und Ortsverschiebungen. Ganze
Bilddaten und vollständige Protokolle bleiben privat. Die
SHA-256 der öffentlichen Zusammenfassung lautet
`66bf3ea4aaff15297b8569838df99efc504fa814e96795f09cdae2c9315bab1c`.

```bash
module=action_effect.active_blender.debian_viewport.parallax.step_live_choice
python3 -B -m "$module.study" verify --private "$PRIVATE" --scene "$SCENE" \
  --sensor "$FINE_SENSOR" --binary "$MOTOR_HOST" \
  --output "$PRIVATE/observer.json" \
  --binary-sha256 ae81efe346cf7a22485bb1517fa4fa1659dec7d879ea952a6057b25704b39a08
python3 -B -m "$module.publish" verify --private-observation "$PRIVATE/observer.json"
```

Der Befehl läuft ab `NERVA_Modell/research`. `PRIVATE` verweist auf
den Gastlauf, `SCENE` auf die gepinnten Dateien des
[Bestätigungsgasts](../step_confirmation/README.md) und
`FINE_SENSOR` auf dessen Feinrasterprogramm. Für eine neue
physische Wiederholung dienen `capture`, ein neues privates
Verzeichnis und ein neuer `--output`-Pfad innerhalb dieses
privaten Verzeichnisses.
