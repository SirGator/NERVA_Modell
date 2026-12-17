# Kaltstart mit der lokalen Drei-Zustands-Regel

Das binäre Evidenzformat speichert die native Simulation mitsamt
den offenen lokalen Bestätigungsfenstern und ihren Auswertungszählern.
Die Messung prüft die Fortsetzung über Prozessgrenzen mit dem Dual-
Kohortenmodell. Eine Regelanpassung kann beim nächsten geeigneten
Kontaktpaket anfallen, obwohl ihre zugrunde liegende Bestätigung
bereits vor dem Kaltstart eingetroffen ist.
[Vorabplan](EVIDENCE_CHECKPOINT_PLAN.md) ·
[Prüfergebnis](evidence_checkpoint_results.json)

Der ununterbrochene Lauf über 96 reale Erwerbserfahrungen und
die Kaltfortsetzung nach Schritt 48 lieferten **identische
Erwerbsspuren und 36 identische Prüfantworten**. Die Prüfungen
umfassten die 18 realen Tripel der neuen Formen jeweils mit
und ohne C. Beide letzten Checkpoints waren über alle
73.054.771 Bytes identisch. Im ersten fortgesetzten Erwerbsfenster
traten 52 Gewichtsänderungen auf. Die gespeicherten
lokalen Beobachtungen enthielten 28 Bestätigungen, 84
Widersprüche und 48 ausbleibende Beobachtungen, die in dieser
Erwerbsepisode ausgewertet wurden.

| Format und Vergleich | FNV-Prüfsumme | SHA-256 des gespeicherten Zustands |
| --- | --- | --- |
| Version 2, Dual nach 48 Erlebnissen | `8babf39b8c612ce2` | `ab7b3c46212fbe4b4721f38e13e4393eeb9792186f059acb6e0840af327e888a` |
| Version 2, Dual nach 96 Erlebnissen | `36999ddafe179c6c` | `18ee86011f31afaba98b347b630dd05313e57bf5bfd74da0c5608c07fbbbf730` |
| Version 1, Pair-STDP nach 96 Erlebnissen | `1062a24319fd79ee` | `614d2d9c345b53cd5a8ae56e42c0c5798aa6e84c00c3f9d70abf594340562677` |

Auch der neu fortgesetzte Pair-STDP-Zustand stimmt bytegenau
mit dem vor der Änderung archivierten Zustand überein.
Neun gezielte Abweisungsprüfungen, neun Rust-Einzeltests und
der bestehende Kaltstarttest bestanden.

## Sicherung und Wiederaufnahme

Der Evidenz-Checkpoint trägt die Formatsignatur der Version 2.
Er hält zusammen mit Gewebe und lokalem Regelzustand fest,
welche Evidenzregel und welcher Relaismodus laufen. Der
historische Pair-STDP-Checkpoint behält Version 1 und seine
frühere binäre Struktur. Beide Formate prüfen Länge,
Prüfsumme, erwartete Episodenfolge und die Anatomie der Vorlage.
Der Leser validiert auch Kontaktrollen, Zeitlagen offener
Beobachtungen, erlaubte Bestätigungsmasken und plausible
Zählerstände der Evidenzregel. Erst nach der Grenzprüfung
kann der gespeicherte Zustand weiterlernen.

Der Host erfasst den jeweiligen Zustand nach dem Erwerb und
vor der gefrorenen Prüfphase. Prüferlebnisse fließen darum
nicht in den gespeicherten Zustand ein. Ein existierendes
Ziel bleibt erhalten. Die großformatigen Checkpoints
bleiben im privaten Messverzeichnis.

Das Eingabeobjekt des Dual-Hosts verwendet
`"architecture": "cohort"`, `"evidence": "three_state"` und
`"magnitude_relay": "dual"`. Der erste Aufruf erhält
`--checkpoint-out`. Der Fortsetzungsaufruf erhält zusätzlich
`--resume`, `--expect-completed` und optional
`--expect-hash` aus der gespeicherten Antwort. Die folgenden
`training`-Einträge setzen die Sequenz fort. Im
vorliegenden Nachweis werden die wesentlichen Referenzdaten
als feste Eingaben zur Wiederholung geprüft.

## Wiederholung

Baue den Host mit `cargo build --release --offline --locked`.
Setze `RESEARCH` auf das Forschungsunterverzeichnis mit
den beiden veröffentlichten physischen Archiven und
`OLD_MIDDLE` und `OLD_FINAL` auf die privaten Artefakte des
[ursprünglichen Kaltstartversuchs](https://github.com/SirGator/NERVA_Modell/blob/main/research/action_effect/active_blender/debian_viewport/parallax/FORECAST_RESTART.md).
Der Wiederholungsbefehl schreibt seine Modelle in
ein neues privates Verzeichnis.

```bash
PYTHONPATH="$RESEARCH" python3 -B evidence_checkpoint_replay.py \
  --source "$RESEARCH/action_effect/active_blender/debian_viewport/parallax/step_transfer/results/observations.json.gz" \
  --shapes "$RESEARCH/action_effect/active_blender/debian_viewport/parallax/shape_transfer/results/observations.json.gz" \
  --binary "$CHECKPOINT_HOST" \
  --binary-sha256 928d83780d1237c540665c0af616c12f362c92972f0e897e14f28861612ed13d \
  --old-middle "$OLD_MIDDLE" --old-final "$OLD_FINAL" \
  --private "$PRIVATE" --output "$PRIVATE/evidence-replay.json" \
  --verify-against evidence_checkpoint_results.json
```
