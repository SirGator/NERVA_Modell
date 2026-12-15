# LR-0078 · Lokale Eingänge bei der Geburt

Explorativer Folgeversuch zu [LR-0077](../aesm_paths/BIRTH.md), vor dem
ersten Lauf geplant. Für ein Neuron mit Schwelle 1, Zeitkonstante 4 ms
und mindestens 6 ms Pause zwischen Entladungen desselben Senders erwartet
LR-0077 bei einem Kontakt von 0,4 Stille. Mehrere unabhängige Sender
können nahe beieinander feuern. Reichen lokale Kontakte zur ersten
Entladung und später zum Einfluss auf ältere Zellen?

## Aufbau und Eingriffe

Zwei getrennte Serien. Netzstarts 78101–78106 mit Quellen 78301–78303
und 78201–78206 mit Quellen 78401–78403, jeweils vollständig gekreuzt.
Ein Quellen-Seed wählt mit Python random.sample 32 Eingänge aus 128.
Gleiche Startgraphen und Reizadressen über alle Arme. Aufbau und 50
fortgesetzte Lernfenster à 32 ms wie im [Geburtsversuch](../examples/aesm_birth.rs).
16 Präsentationen, zwei Leerfenster, 16 in Gegenrichtung, acht Leerfenster,
acht gleichzeitige Präsentationen. Erste Reihenfolge nach Parität des
Netzseeds. Jeweils 16 + 16 Impulse der Stärke 1,6 im Abstand 2 ms oder
gleichzeitig. Gemeinsamer Hintergrund 0,2 bei 4,2 ms nur an Gründern in
Präsentationsfenstern. Keine externe Anregung neuer Zellen. STDP bis 1,5,
Leitungs-, Kontakt- und Ortsänderungen wie in LR-0077.

Übliche Entwicklung nach vier aufeinanderfolgenden Lernfenstern mit
mindestens vier Zustellungen und mindestens einer Entladung. Lebenslang
höchstens ein Kind pro Gründer. Ein Kontakt vom Elternteil bleibt der
erste, auch bei hemmenden Gründern. Zusatzkontakte stammen von den zwei
nächsten verschiedenen erregenden Gründern im jeweiligen Radius um das
Kind. Entfernungen nach dem Bewegungsschritt, Gleichstand nach ID.
Bei fehlenden Kandidaten keine Geburt. Alle Startkontakte mit 1 ms
Laufzeit. Kosten vorab vollständig aus dem Gründerkonto, 16 pro Kind
plus 8 und aufgerundete Länge je Kontakt. Anfangs- und Höchstbetrag
96, Nachschub 48 je Fenster, zusätzlich ausgewählte Arme mit 64 und 29
wie in LR-0077. Ruhende Kinder ohne weitere Kontakte können nach 32
Lernfenstern ohne Spike entfernt werden. Positive Zustellungen allein
verlängern diese Frist bei der neuen Option nicht.

| Arm | Eingänge | Auswahl zusätzlicher Sender | Budget |
|---|---|---|---|
| weak | 1 × 0,4 | entfällt | 96/48 |
| strong | 1 × 1,4 | positive Kontrolle | 96/48 |
| same | 1 × 1,2 | gleiche nominelle Summe wie drei schwache | 96/48 |
| active | 3 × 0,4 | Radius 0,9 und Spike im Geburtsfenster | 96/48 |
| near | 3 × 0,4 | Radius 0,9 ohne Aktivitätsfilter | 96/48 |
| narrow | 3 × 0,4 | Radius 0,45 und Spike | 96/48 |
| static | wie active | spätere Kontaktbildung und Pruning aus | 96/48 |
| weak64 | wie weak | entfällt | 64/29 |
| active64 | wie active | Radius 0,9 und Spike | 64/29 |

Am Ende jeweils XY und YX ohne Hintergrund auf getrennten Kopien ohne
weiteres Lernen. Intakt, unter Unterbrechung aller überlebenden
Geburtskontakte und unter Unterbrechung aller Ausgänge neuer Zellen.
Laufende Impulse bleiben wirksam und werden gezählt. Zusätzlich für
jeden Ausgang in ID-Reihenfolge ein Kontrollkontakt eines Gründers zum
selben Ziel, gleiche Polarität, ohne Zurücklegen. Unter den Kandidaten
minimale Differenz der Anzahl aktiver Fenster in den letzten acht
Lernfenstern, danach Distanz-, Gewichts-, Laufzeitdifferenz und ID.
Zusammengehörige Gruppen auf getrennten Kopien unterbrechen. Abweichungen
der Paarung berichten. Eingriffe verändern keine nachfolgende Entwicklung.

## Auswertung

Hauptvergleich active gegen weak. Erstens Zahl im Lernlauf mindestens
einmal feuernder Kinder pro Sitzung, einschließlich später entfernter
Kinder. Zweitens Zahl geänderter binärer Antworten der ursprünglichen
96 Nicht-Eingabezellen nach Unterbrechung sämtlicher Kind-Ausgänge,
symmetrische Mengendifferenz, über beide Proben summiert. Null Fälle
und Null Geburten verbleiben in der Auswertung. Positive Differenz mit
unterer Grenze größer null in beiden Serien für die jeweilige Diagnose.
Gepaarter gekreuzter Perzentil-Bootstrap über sechs Netzstarts und drei
Quellen je Serie, 4000 Ziehungen, Seed 7819, 95 %. Kleine Stichprobe
und mehrere Vergleiche begrenzen die Aussage. Die übrigen Vergleiche
sind deskriptiv. Ergänzend Änderungen der ersten Spikezeit, intakte
Antworten, Ausgangskontakte, Überleben, Kosten und Kontrollläsionen.
Zellfälle, Kanten und Reizrichtungen sind keine unabhängigen Stichproben.
Eine veränderte Antwort kann auch Störung oder Verstärkung bedeuten.
Dieser Versuch prüft weder Nutzen noch Erwerb einer neuen Fähigkeit.
