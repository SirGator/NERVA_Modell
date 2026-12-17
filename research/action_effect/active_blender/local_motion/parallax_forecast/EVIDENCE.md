# Lokale Bestätigung, Widerspruch und ausbleibende Meldung

Im nativen Kleingraphen erhöht genau eine passende Meldung das Gewicht. Eine
einzige konkurrierende Meldung senkt es. Ausbleibende oder widersprechende
Mehrfachmeldungen lassen es unverändert. Mehrere Spikes desselben Lehrers
zählten als eine Meldung. Eine genau an der Frist gemessene Lieferung erhielt
für das abgelaufene Fenster keine Lernwirkung. Die Bestätigungen trafen über
native synaptische Kontakte ein. [Vorabplan](EVIDENCE_PLAN.md)

In einer synthetischen Kohortenfolge folgten auf drei kurze Bewegungen drei
unveränderte Bilder. Jede der drei Lernregeln erhielt beim Abschluss der
jeweiligen lokalen Kandidatenfenster 6 passende, 18 eindeutig konkurrierende
und 96 ausbleibende Meldungen. Im intakten Drei-Zustands-Arm wurden daraus
6 positive und 18 negative Lernschritte. Die Nullmeldungen blieben neutral.
Der bisherige Lernvergleich verlangte 114 negative Schritte. Bei reiner
Bestätigung gab es 6 positive und keine negativen Schritte. Am Ende gaben
alle drei Arme 10 langsame und keine schnellen Feldspikes weiter.

Wenn auf die drei kurzen drei lange Schritte derselben Motorkopie folgten,
gaben alle drei Lernarme noch je 10 schnelle und langsame Spikes weiter. Alle
10 Träger waren in dieser Probe mehrfach geroutet. Die signierte Depression
von bestätigten Alternativen entfernte die frühere Vorhersage in diesem
kurzen Verlauf nicht vollständig. Die eingefrorene Kontrolle blieb stumm.
Damit prüft der synthetische Versuch die lokale Lernunterscheidung und zeigt
zugleich eine Grenze beim Umlernen kollektiver Routen.

## Aufruf und Messung

Der bestehende Vorhersageauftrag akzeptiert in der Kohortenarchitektur das
optionale Feld `evidence` mit den Werten `three_state`, `negative_on_absence`
und `confirm_only`. Für die eingefrorene Kontrolle kommt `control: "frozen"`
hinzu. Alle drei Varianten verwenden 166.892 Zellen, 515.652 Kontakte
und 40 Felder. Drei Kontakte pro Kandidatenzelle liefern mögliche lokale
Gegenmeldungen. Sie wirken auf die Lernregel über ihren nativen Empfang.
Die Membran erhält aus diesen drei Kontakten jeweils den Beitrag null.

`local_evidence` zählt in jedem Trace die tatsächlich abgeschlossenen
Kandidatenfenster. `confirmed`, `contradicted`, `silent` und `conflicting`
folgen der Identität ihrer Lehrer. `positive_update`, `negative_update` und
`neutral_update` zählen die Sollschritte. Das bestehende `weight_changes`
meldet die nach der nativen Gewichtsschranke tatsächlich ausgeführten
Änderungen. `cohort_audit.competitor_receipts` zählt die angekommenen
Gegenmeldungen auf den neuen Kontakten. Proben halten die Gewichte eingefroren.

Ohne `evidence` gilt das bisherige Format. Die Prüfungen vergleichen zwei
synthetische Eingaben bytegenau mit dem vorherigen Host. Die zusätzliche
`negative_on_absence`-Kontrolle reproduziert die bisherigen nativen Spuren
beider Eingaben bei gleichzeitiger Erfassung der zusätzlichen Messwerte.
Die Versuchsregel und der [bisherige Checkpoint-Pfad](CHECKPOINT.md) werden
in getrennten Aufträgen angewendet. Ein 58.697.595-Byte-Checkpoint des
bisherigen Hosts lieferte nach Wiederaufnahme im bisherigen und in diesem
Host bytegleiche Erwerbs- und Probespuren.

```bash
crate=research/action_effect/active_blender/local_motion/parallax_forecast/Cargo.toml
cargo test --offline --locked --release --manifest-path "$crate"
```
