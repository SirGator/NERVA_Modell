# Der erste Randwechsel im selben neuronalen Zustand

In beiden lernenden Debian-Sitzungen blieb die erste Wahl zum Verlassen des neu erreichten Rands unverändert, wenn der motorische Hemmweg unterbrochen oder die vorausgegangene Sensorwirkung entfernt wurde. Schritt 21 löste in beiden Sitzungen dieselben Motorzeiten von **19.081 µs** für die wirksame Gegenrichtung und **35.001 µs** für die andere Richtung aus. Nur die wirksame Richtung erhielt vor der Wahl einen Spike auf der neuronalen Vorhersagefreigabe. Die Kausalprobe schränkt die Erklärung für diesen Wechsel auf den Zustand des bereits gelernten Graphen ein. Sie isoliert noch nicht den Effekt der Freigabeverbindung selbst. [Vorabplan](PLAN.md) · [Einzelantworten](results/probes.json.gz)

In **allen 32** freien Entscheidungszuständen der Lernarme änderte das Abschalten der motorischen Hemmkontakte keine Wahl. Die leere Vorgängerwirkung ergab dieselbe Bilanz. Beide Eingriffe änderten die Quorumszeit beim allerersten freien Schritt beider Arme. Wurde nur das Vorzeichen dieses Vorgängers vertauscht, gewann in beiden Fällen die Gegentaste. Beide Gegentasten hätten ebenfalls das Bild gewechselt und zur zuletzt verlassenen Ansicht geführt. Die vertauschte Spur löste an allen übrigen aufgezeichneten Lernzuständen und in den **32** eingefrorenen Zuständen dieselbe Wahl aus. [Zusammenfassung](results/summary.json)

Der intakte Diagnosezweig reproduzierte alle **64** archivierten Motorentscheide samt Vorhersagen. Die vier Kopien wurden jeweils vor derselben tatsächlich ausgeführten Aktion erzeugt. Die ursprüngliche Sitzung erhielt weiterhin ihre gemessene Rückmeldung. In der zweiten Ausführung stimmten alle **256** Antworten exakt überein. Die Diagnose berechnet die mögliche Bildfolge einer Gegentaste aus der fünfstufigen Anzeige. Die Gegentasten wurden dabei weder ausgeführt noch in weitere Entscheidungen fortgeschrieben. [Physischer Hauptversuch](../README.md)

Ab `NERVA_Modell/research` mit dem bereits für den Hauptversuch gebauten nativen Host:

```bash
python3 -B -m action_effect.active_blender.debian_choice.causal.replay verify --binary "$binary"
```
