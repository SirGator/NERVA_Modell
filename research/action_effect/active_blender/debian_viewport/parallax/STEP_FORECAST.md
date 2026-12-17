# Erlernte Schrittweite bei identischer visueller Vorgeschichte

Das native Gewebe unterschied vor Bild C in **8/16** gepaarten Fällen die beiden nächsten Schrittweiten. Alle acht Paare mit Rechtsbewegung gelangen. In allen acht Linkspaaren blieb bei der kürzeren Fahrt eine der beiden lokalen Flächenantworten aus. Die Zielvorgabe von mindestens sechs richtigen Paaren je Tiefenanordnung wurde mit jeweils vier verfehlt. [Vorabplan](STEP_FORECAST_PLAN.md) · [Blinde Einzelmessungen](step_transfer/results/learning.json)

## Kontrollen

Die zurückgehaltenen Szenen wurden in zwei neuen isolierten Debian-Gästen aufgezeichnet. Zu jeder gepaarten Probe sah das Gewebe dasselbe A und B und erhielt eine von zwei Motorkopien derselben Richtung. Die Kopien stammten aus real quittierten Tasten für **0,20** beziehungsweise **0,30** Einheiten seitlicher Bewegung. Vorhersage und Auswertung lagen vor der Einspeisung von C. Die Erwerbserfahrungen stammten aus einer getrennt erfassten Bildfamilie. Alle ursprünglichen Kontaktpositionen, Laufzeiten und Zellbudgets waren innerhalb der Kohortenarme gleich. [Physischer Schrittweitenvergleich](step_transfer/README.md) · [Nativer Graph und synthetische Kontrolle](https://github.com/SirGator/NERVA_Modell/blob/764744e52fde46b2bcd6879ffdc5384f8b5a0061/research/action_effect/active_blender/local_motion/parallax_forecast/COHORT.md)

| Erwerbs- oder Vergleichsbedingung | Vor C größere Schrittweite korrekt erkannt | Gleichstand |
| --- | ---: | ---: |
| Lokale Erfahrungen | 8/16 | 0/16 |
| Nachbarfelder im Bestätigungsweg vertauscht | 3/16 | 0/16 |
| Eingefroren | 0/16 | 0/16 |
| Lokale Bestätigung im Erwerb unterbrochen | 0/16 | 0/16 |
| Unveränderte Fortsetzung des vorigen Versatzes | 0/16 | 16/16 |

Nach Eintreffen von C unterschieden die tatsächlichen Feldantworten in jedem Erwerbsarm **16/16** Paare. Das Auslassen von C ließ in **32/32** Zustandskopien alle frühen Vorhersageereignisse und Feldspikes der intakten Kohorten gleich. Jeder der drei einzeln unterbrochenen Wege zu Vorgänger, Anker oder Kopie beseitigte die frühe Vorhersage in **32/32** Proben. Die spätere echte sensorische Antwort blieb bei den drei Schnitten exakt erhalten.

Bei der aktuellen Architektur lernt jede örtliche Gruppe gemeinsam weiterleitende Kontakte. Nach dem Erwerb erreichten **2.084 von 5.902** aktive Träger mehr als einen Folgeversatz im selben Feld. Diese **35,3 %** verfehlen die vorab gesetzte Grenze von höchstens zehn Prozent. Das Vertauschen der Nachbarfelder senkte die Zahl richtiger Paare und replizierte den verfügbaren sensorischen Eingang. Es lieferte weiterhin **946 von 4.042** mehrfach weitergeleitete Träger. Die Messung belegt einen Lernanteil an der frühen Vorhersage der Schrittweite und beziffert die verbleibenden Probleme bei örtlicher Abdeckung und Selektivität. [Prüfung der örtlichen Kontaktbestätigung und Übertragung](step_transfer/results/cohort_audit.json)

Bei der kurzen Linksfahrt blieb das örtliche Frühfeld auch beim systematischen vertikalen Verschieben des Eingangsrasters stumm. Ein nachträglich verschobenes Beobachtungsfenster erfasste Bewegung aus dem bereits aktiven Nachbarfeld. Die Rekonstruktion ordnete dort **50** Vorhersagen einem Ursprung auf der linken Fläche zu, **27** davon trafen den späteren nativen Versatz exakt. Am fehlenden Feldort lag die rekonstruierte stärkste Gewichtung bei rund **0,0436** unter der Schwelle **0,050**. Die betroffene kleine Linksfahrt erhielt in **6/24** Erwerbsfenstern eine langsame Bestätigung im erwarteten Vorzeichen und in **18/24** dort keine bestätigende Feldantwort. [Örtliche Rekonstruktion](step_transfer/SITE_AUDIT.md) · [Synthetische Ortsgegenprobe](STEP_POSITION_DIAGNOSIS.md)

Ein diagnostischer Wiederholungslauf auf demselben Material schaltete die Abschwächung bei fehlender Bestätigung aus. Er stellte alle acht fehlenden örtlichen Antworten wieder her und unterschied die Schrittweite in **16/16** Paaren. Gleichzeitig stieg die Mehrfachweiterleitung auf **43,8 %**. [Ablation der lokalen Abschwächung](STEP_CONFIRM_ONLY.md)

## Wiederholung

Alle Kohortenarme verwendeten **166.892 Zellen, 513.732 Kontakte und 40 Feldorte**. Mehrere Aufnahmen teilen physische Schritte. Die Prüfung umfasst eine zurückgehaltene Bildfamilie mit zwei Tiefenanordnungen und ein deterministisch initialisiertes Netzwerk. Die drei Rust-Tests prüfen den synthetischen Erwerb, den Wechsel der vorhergesagten Größe, Eingangsschnitte und die adressgebundene Referenz. Die komplette physische Wiederholung reproduzierte alle nativen Antworten.

Ein getrennter Prozessneustart nach **48** der **96** Erwerbsepisoden reproduzierte die restlichen Lernspuren, alle **32** Primärproben und den exakten finalen Zustand des ununterbrochenen Laufs. [Kalter Neustart auf den Blender-Aufnahmen](FORECAST_RESTART.md)

In einer frisch gestarteten Blender-VM sagte der wiederhergestellte Graph den größeren Versatz in beiden live ausgeführten Vergleichspaaren bereits vor dem zweiten Tastendruck voraus. A und B waren je Paar bytegleich. Die vier Antworten waren **14,338 bis 17,972 ms** vor der protokollierten Tastenauslösung vollständig. Die Bewegungsauswahl folgte im zeitlichen Kontrollversuch derselben vorab geplanten Reihenfolge. [Live-Vergleich und unabhängige Wiederholung](step_live/README.md)

Im fortgesetzten Wiederholungsversuch lernte derselbe gespeicherte Graph die vertauschten Auswirkungen seiner Rechtsanschlüsse in **7/7** streng gematchten Vergleichspaaren um. Die unbeeinflussten Linksanschlüsse behielten ihre bisherige Wirkungserwartung in **8/8** Paaren der getrennt aufgenommenen Familie. [Selektives Umlernen aus physisch aufgenommenen Wirkungen](STEP_RELEARNING.md)

Den verlinkten Host im Verzeichnis `research/action_effect/active_blender/local_motion/parallax_forecast` mit `cargo build --release --locked` bauen. Ab `research` im Hauptzweig gilt der folgende Reproduktionsbefehl.

```bash
lab=action_effect/active_blender/debian_viewport/parallax/step_transfer/results
m=action_effect.active_blender.debian_viewport.parallax
binary=/pfad/zum/nerva-active-blender-parallax-forecast
python3 -B -m "$m.step_forecast" --archive "$lab/observations.json.gz" \
  --sha256 b1440113927f1415bd127d84e9c075fc0fb2d5b7312c2179ee3fb5cb5b0b348f \
  --learn-binary "$binary" \
  --binary-sha256 23b54ff5ed47f6495d660c18fc84ef4d9fdbab944b3e7614289bff0099cc8a95 \
  --output /pfad/zur/neuen/step-learning.json --verify-against "$lab/learning.json"
python3 -B -m "$m.step_cohort_audit" --archive "$lab/observations.json.gz" \
  --binary "$binary" --reference "$lab/learning.json" \
  --output /pfad/zur/neuen/cohort-audit.json --verify-against "$lab/cohort_audit.json"
```
