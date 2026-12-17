# Kalter Neustart des nativen Vorhersagegewebes

Der native Forecast-Host setzte den Erwerb nach einem Prozessneustart mit
identischen Ausgaben fort. Nach **48 von 96** Episoden aus physischen
Blender-Aufnahmen wurde sein Zustand gespeichert. Ein neuer Prozess lernte
die verbleibenden **48** Episoden weiter. Alle Lernspuren, **32** blinden
Prüfantworten und der vollständige Endzustand stimmten mit einem
ununterbrochenen Lauf überein. Schon in der ersten fortgesetzten Episode
traten **69** synaptische Gewichtsänderungen auf.

Der optionale Host speichert den Zustand an abgeschlossenen Episodengrenzen
mit leerem Ereignisplan. Der archivierte Zustand enthält die noch offenen
lokalen Bestätigungen und den nativen Zeitstand. Beim Lesen prüft der Host
Version, Prüfsumme, erwartete Episodenzahl, Aktivierungsmodus und feste
Graphkonfiguration. Der Endcheckpoint umfasst **59.746.716 Byte**.
Der Versuchsaufbau verwendet das aufgezeichnete Bildmaterial. Für einen
Neustart der laufenden Debian-Interaktion muss der äußere Kamera- und
Aufnahmestand zusätzlich wieder zur gespeicherten Episode passen.
[Native Speicherung und Prüfungen](https://github.com/SirGator/NERVA_Modell/blob/eb966f6c1f1a9bde581af10491d3979df7e1a107/research/action_effect/active_blender/local_motion/parallax_forecast/CHECKPOINT.md) · [Prüfsummen und einzelne Messwerte](step_transfer/results/restart.json)

Den verlinkten Host im Verzeichnis `research/action_effect/active_blender/local_motion/parallax_forecast`
mit `cargo build --release --locked` erstellen. Der folgende Aufruf benötigt
einen neuen privaten Ausgabeordner. Die Checkpoints verbleiben außerhalb des
Repositorys. Die öffentliche Zusammenfassung enthält ihre Prüfsummen.

```bash
lab=action_effect/active_blender/debian_viewport/parallax/step_transfer/results
python3 -B -m action_effect.active_blender.debian_viewport.parallax.forecast_restart \
  --archive "$lab/observations.json.gz" --reference "$lab/cohort_audit.json" \
  --binary /pfad/zum/nerva-active-blender-parallax-forecast \
  --binary-sha256 b846c25c35a49475d0fc5afa3625fab89e1d21656a169357c748afa2deb90a8d \
  --work /pfad/zum/neuen/privaten/neustart-lauf
```
