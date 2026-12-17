# Lokale Vorhersage mit eindeutigem Widerspruch

Eine lokale Regel, die Gewichte nur bei einer eindeutig beobachteten konkurrierenden Wirkung abschwächt, unterschied in der bekannten Diagnosefamilie **16/16** Schrittweitenpaare vor Bild C. Sie hielt die vollständige Abdeckung der positiven Vergleichsregel und senkte den Anteil mehrfach weitergeleiteter Träger von **43,8 %** auf **34,6 %**. Die ursprünglich verwendete Regel erreichte **8/16** und **35,3 %**. Keine Variante erfüllte die Grenze von höchstens zehn Prozent Mehrfachweiterleitung. [Einzelantworten und lokale Lernereignisse](step_transfer/results/evidence.json)

| Lokale Regel | Richtige Schrittweitenpaare | Mehrfach genutzte Träger | Anteil |
| --- | ---: | ---: | ---: |
| Abschwächung bei fehlender Bestätigung | 8/16 | 2.084/5.902 | 35,3 % |
| Nur bestätigter Zuwachs | 16/16 | 2.901/6.630 | 43,8 % |
| Abschwächung nur bei eindeutigem Widerspruch | 16/16 | 2.205/6.375 | 34,6 % |
| Eindeutiger Widerspruch · eingefroren | 0/16 | keine aktiven Träger | — |
| Eindeutiger Widerspruch · Bestätigung unterbrochen | 0/16 | keine aktiven Träger | — |

Alle Arme besaßen **166.892 Zellen, 515.652 Kontakte und 40 Feldorte**. Davon sind 1.920 zusätzliche örtliche Kontakte für rivalisierende Beobachtungen reserviert. Sie lieferten in allen Armen dieselben lokalen Beobachtungen, ohne das Membranpotential zu verändern. Der anatomisch gematchte Arm mit Abschwächung bei fehlender Bestätigung reproduzierte auf allen 32 Primärproben exakt die frühere Ausgabe und deren Trägerzählungen.

Bei der Dreifallregel wurden im vorliegenden Erwerb **2.489** Bestätigungen, **7.467** eindeutige Widersprüche und **4.452** Fenster ohne beobachtende Rückmeldung verarbeitet. Die früher verwendete Regel löste in den letzten beiden Fällen jeweils Abschwächung aus. Die Dreifallregel bewahrte bei den 4.452 unbeobachteten Fällen das Gewicht. In diesem physischen Lauf beobachtete dieselbe örtliche Gruppe in einem Zeitfenster keine sich gegenseitig widersprechenden Bestätigungen. Synthetische Prüfungen decken diese Grenze separat ab.

Die Untersuchung verwendet die bereits ausgewertete optische Familie und wurde zweimal exakt wiederholt. In allen **32/32** Zustandskopien blieb die frühe Antwort beim Auslassen von Bild C exakt gleich. Gegenüber der ursprünglichen Regel stieg die absolute Zahl mehrfach genutzter Träger von 2.084 auf 2.205, obwohl ihr Anteil leicht sank. Die neue Regel verbessert die Abdeckung und reduziert gegenüber reinem Bestärken die Zahl konkurrierender Träger. Zur Bestätigung dient eine neu aufgenommene Familie mit unveränderten Gewichten aus demselben Erwerbsprotokoll. [Versuchsplan](STEP_EVIDENCE_PLAN.md) · [Nativer Graph und synthetische Grenzfälle](https://github.com/SirGator/NERVA_Modell/blob/570291513e9b354dc7df19330ee656d816db113c/research/action_effect/active_blender/local_motion/parallax_forecast/EVIDENCE.md) · [Lean-Modell der additiven lokalen Evidenz](https://github.com/SirGator/NERVA_Math/blob/7e8643ebfc4fe6aaa2f69366293db9cc4543872a/research/investigations/Baby1AbsentEvidence.md)

Im früheren Lauf ohne diese Dreifallregel hatten alle **2.084** mehrfach
weiterleitenden Träger im Erwerb getrennte positive Bestätigungen für beide
Zielversätze erhalten. Die Ereignisse verteilten sich auf **33** gemeinsame
Kombinationen aus lokalem Feld, früherem signiertem Versatz und Motorport.
Ein zusätzliches örtliches Merkmal zur vorhergehenden Bewegungsverteilung
verringert in der Beobachterrechnung die verbleibende Mehrdeutigkeit. Es
erhöht zugleich die Zahl der lokalen Kontexte ohne beobachtete Stütze.
[Beobachterprüfung der zusammenfallenden lokalen Kontexte](step_transfer/CONTEXT_ALIAS.md)
