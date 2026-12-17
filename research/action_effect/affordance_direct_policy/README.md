# LR-0090-I · Direkte Merkmalskontakte in der geschlossenen Erkundung

Die Beschränkung auf direkte Merkmalskontakte ließ das lernende Gewebe bei verschobenem Bildinhalt häufiger eine sichtbare Wirkung auslösen. In der anschließenden Erkundung führten jedoch fast alle dieser Wirkungen zurück zur vorherigen Ansicht. Der Versuch verfehlte sein vorab festgelegtes Kriterium.

Acht neue Netzstarts erfuhren je Arm zuerst dieselben 168 physisch gemessenen Originalübergänge. Danach bestimmte die native Tastenwahl ohne Rücksetzung den nächsten Übergang. Jeder Durchlauf umfasste 80 Entscheidungen. Zustände und Rezeptorpulse stammen aus der im Debian-Gast vermessenen Umwelt und wurden gemäß den tatsächlich gewählten Tasten abgespielt. Die beiden Gewebeführungen haben dasselbe anatomische Budget von **43.913** Zellen und **155.552** Kontakten. In der direkten Variante sind die Kontakte aus Laufzeitkombinationen zu den lokalen Motorbremszellen gesperrt.

| Darstellung und Auswahl | Sichtbare Wirkungen / 640 | Rückkehr zur vorherigen sichtbaren Ansicht | Ansichten, je Netzstart separat gezählt |
| --- | ---: | ---: | ---: |
| Original · vollständige lokale Regel | 396 | 367 | 15 |
| Original · direkte lokale Regel | 395 | 365 | 15 |
| Original · eingefroren | 365 | 127 | 99 |
| Original · gleichverteilte Wahl | 377 | 144 | 99 |
| Versatz · vollständige lokale Regel | 243 | 236 | 15 |
| Versatz · direkte lokale Regel | 379 | 371 | 16 |
| Versatz · eingefroren | 365 | 127 | 99 |
| Versatz · gleichverteilte Wahl | 377 | 144 | 99 |

Die direkte Regel erzeugte mit Versatz **136** zusätzliche sichtbare Wirkungen gegenüber dem vollständigen Eingang. In **0/8** Starts besuchte sie mehr Ansichten als alle drei Referenzen. Bei gleicher extern vorgegebener Erwerbsfolge schränkte die motorische Anpassung die spätere Auswahl auf wiederholte Wege ein. In beiden lernenden Armen gab es in der verschobenen Darstellung keine Gelegenheit mit einer ungehemmten Taste zu einer bis dahin ungesehenen Ansicht. Die Zahl der besuchten Ansichten blieb selbst in den Originaldurchläufen stark reduziert. Die Kontrollen ohne Lernen besuchten weiterhin mehr Ansichten. Die Daten betreffen bekannte Darstellungen und neue Netzstarts. Eine physische Live-Bestätigung oder ein Dauerversuch mit der vorliegenden Variante wäre nach dem festgelegten Kriterium verfrüht. [Vorabplan](PLAN.md) · [Daten je Netzstart](results/summary.json) · [Entscheidungs- und Quittungssignaturen](results/observations.json.gz)

Die [externe Topologierechnung](TOPOLOGY.md) zeigt zusätzlich, dass eine feste Priorität unter wirksamen Tasten selbst mit perfekter Rückwegerkennung höchstens 12 der 21 Ansichten pro Start erreicht. Ein adaptiver Vergleich muss deshalb Rückwege und die Wahl unter alternativen wirksamen Bewegungen getrennt messen.

Der vollständige zweite Durchlauf reproduzierte alle 48 nativen Verläufe und 16 Zufallsverläufe exakt. Je nativer Verlauf gingen 168 kontrollierte Erfahrungen und 80 selbst gewählte Entscheidungen in den Vergleich ein.

## Wiederaufnahme eines nativen Prozesses

Der [vierkanalige Checkpoint-Host](https://github.com/SirGator/NERVA_Modell/blob/ea2097052e1f926607548b9befd16613c1d9be23/research/action_effect/debian_goal_choice/adaptive_motor/INDEXED_CHECKPOINT.md) wurde in drei Armen nach Gelegenheit **200** beendet und kalt wieder aufgenommen. In allen **144** danach selbst gewählten Gelegenheiten stimmten native Vorschläge und Rückmeldungen exakt mit den durchgehenden Läufen überein. Jeder gespeicherte Zustand enthielt noch 32 eingeplante Ereignisse. Dieser Versuch spielt tatsächlich vermessene Debian-Übergänge aus dem Archiv ab. [Prüfreceipts](results/restart.json)

In einem zusätzlich gestarteten isolierten Debian-Gast endete der neuronale Prozess nach Entscheidung **16**, während der Gast und ein gleich initialisierter Referenzprozess weiterliefen. Nach der Wiederaufnahme gaben beide Prozesse dieselben **16/16** Tasten aus. Der Gast quittierte jeden Tastendruck, und **11/16** änderten sichtbar den Bildschirm. Die nativen Rückmeldungen und die gespeicherten Zustände am Unterbrechungspunkt sowie am Ende waren identisch. Ein neuer Host reproduzierte sämtliche **32** Entscheidungen und Rückmeldungen einschließlich der gespeicherten Zustände aus den erfassten Eingängen. Die Impulse wurden aus den privaten RGB-Dateien erneut berechnet und stimmten ebenfalls exakt überein. Diese einzelne Gastsitzung prüft die technische Fortsetzung. [Physischer Live-Lauf und erfasste Impulse](results/live_restart.json.gz)

```bash
python3 -B -m action_effect.affordance_direct_policy.restart --binary /pfad/zum/nerva-contextual-motor /tmp/affordance-restart-repeat.json
python3 -B -m action_effect.affordance_direct_policy.live_restart --replay --binary /pfad/zum/nerva-contextual-motor action_effect/affordance_direct_policy/results/live_restart.json.gz
```

Mit `--private /pfad/zu/den/gespeicherten-live-aufnahmen` berechnet die Wiederholung zusätzlich die Rezeptorimpulse aus dem zugehörigen lokalen `frames`-Verzeichnis. Die öffentlichen Messdaten enthalten weder Rohbilder noch Checkpointdateien.

## Reproduktion

Den [optionalen Diagnosehost](https://github.com/SirGator/NERVA_Modell/commit/7c5e673370b9b5d50e68a4f567cec446d1e28e34) mit dem NERVA-Kern als Geschwisterrepository separat bauen. Im `research`-Verzeichnis des Checkouts mit diesem Bericht anschließend die archivierte Auswertung und native Wiederholung aufrufen.

```bash
python3 -B -m action_effect.affordance_direct_policy.study verify
python3 -B -m action_effect.affordance_direct_policy.study replay --binary /pfad/zum/nerva-contextual-motor
```
