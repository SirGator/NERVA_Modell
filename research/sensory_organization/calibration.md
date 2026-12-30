# Lassen sich empfindliche Kontakte aus Spikezeiten finden?

Im [Richtungsversuch](path_confirmation.md) half es, die Gewichte
früher Quellen an späten Zielen während der Übung festzuhalten.
Die frühere Auswahl beruhte auf der konstruierten Zeiteinteilung des
Gewebes. **Bereits die Antworten auf Zufallsbilder reichen in dieser
Vorserie, um fast dieselben Verbindungen zu finden.**

[Lokale Regeln](calibration.py) · [Vergleiche](calibration_search.py) ·
[Signale und Netzantworten](results/calibration.json.gz) ·
[Messwerte](results/calibration-estimates.json.gz) ·
[Unabhängige Kontrolle](audit_local_time.py) · [Bestätigungsplan](CALIBRATION_PLAN.md)

## Kalibrierung ohne Zielsignal

Vor der ersten Übung werden 48 zufällige Mengen aus je 24 der
128 Elektroden auf eingefrorenen Kopien des Anfangsnetzes angeregt.
Die Auswahl sieht je lokalem Kontakt nur die ersten Spikes von Quelle
und Ziel. Sie kann ein Gewicht auf dem Anfangswert lassen. Der
Kontakt leitet seine Impulse in jedem Fall weiter. Für die beiden
Zusatzregionen kommen zusammen 1.440 lokale Kontakte infrage.

Die **Medianregel** vergleicht die typischen Zeiten der beiden Zellen.
Sie hält das Gewicht fest, wenn der Median der Zielzeit 360 bis 960 µs
nach dem der Quelle liegt. Dabei zählen nur aktive Durchgänge je Zelle.
Die **Paarregel** verlangt mindestens einmal denselben Abstand im
selben Durchgang. Die Zufallskontrollen ziehen für jede Zielzelle
und jedes Quellvorzeichen dieselbe Anzahl von Kontakten neu.
Sie dürfen die ursprüngliche Auswahl teilweise treffen.

## Sechs Starts zur Entwicklung

Für beide zeitlichen Orientierungen war die mittlere Zahl früher
Quellen an späten Zielen zusammen über die zwei Zusatzregionen 358.
Die letzte Spalte misst nach beiden Lernblöcken auf neuen Ansichten
den Anteil der Bilder mit korrekter Reaktion bei beiden gegensätzlichen
Handlungszuordnungen. Alle vier Belegungen und beide Reihenfolgen
der Lernblöcke sind enthalten.

| Festgehaltene Gewichte | Anzahl je Netz | Davon früh → spät | Richtige Wechsel |
|---|---:|---:|---:|
| Keine zusätzliche Einschränkung | 0 | 0 | 30,03 % |
| Bekannte Zeiteinteilung | 358 | 358 | 40,97 % |
| Medianregel | 352,17 | 351,92 | 40,97 % |
| Zufall zur Medianregel | 352,17 | 235,33 | 33,51 % |
| Paarregel | 281,83 | 274,75 | 41,84 % |
| Zufall zur Paarregel | 281,83 | 182,50 | 36,28 % |
| Paarregel auf den ersten zwölf Mustern | 132 | 130 | 32,99 % |
| Paarregel mit versetzten Mustern | 254,33 | 250,42 | 37,15 % |
| Beliebiger gemeinsamer Durchgang | 1.011,75 | 275,92 | 41,67 % |
| Paarregel in Gegenrichtung | 251,08 | 0 | 30,03 % |
| Alle lokalen Kontakte | 1.440 | 358 | 40,62 % |

Die Medianregel verfehlt im Mittel nur 6,08 der gesuchten Kontakte und
erfasst 0,25 zusätzliche. Ob die verbleibende Lernfähigkeit gegenüber
dem Festhalten aller lokalen Gewichte nützlich ist, bleibt offen.
Die Laufzeitunterschiede selbst und das Kriterium für die Lernfreigabe
sind vorgegeben. Die Wahl der einzelnen Kontakte ergibt sich aus
der Aktivität. Das ist eine begrenzte Form lokaler Anpassung.

## Nachvollziehen

Die Vorserie legt die aus den Aufnahmen abgeleitete Kontaktliste
von außen fest. Der Abgleich mit der [nativen Regel][native] auf
denselben 192 Simulationen der Median- und Paarregel ergab identische
Kontaktplätze, Übungsdaten und Antworten. Der [Bestätigungsplan](CALIBRATION_PLAN.md)
sieht die native Ermittlung vor der ersten Übung auf neuen Starts vor.

Aus `research` mit [Version bc67eaa][pilot] für eine neue Vorserie.
Für die archivierten 1.152 Simulationen aus 12 Bedingungen × 6 Starts
× 2 Orientierungen × 2 Reihenfolgen × 4 Belegungen wurden 251 s
Laufzeit und 724 CPU-Sekunden ohne die separate Kalibrierung gemessen.

~~~sh
p=sensory_organization/results
python3 -B -m sensory_organization.calibration_search "$p/calibration.json.gz" \
  --estimates "$p/calibration-estimates.json.gz"
python3 -B -m sensory_organization.audit_local_time "$p/calibration.json.gz" \
  "$p/calibration-estimates.json.gz" --pilot
# Mit dem nativen Programm aus Version 7a63c7c
python3 -B -m sensory_organization.audit_calibration "$p/calibration.json.gz" \
  --binary target/release/examples/sensory_organization --jobs 4
~~~

[pilot]: https://github.com/SirGator/NERVA_Modell/tree/bc67eaa1416ee45ca902b214cfc39278e902fc31/research/examples/sensory_organization
[native]: https://github.com/SirGator/NERVA_Modell/blob/7a63c7cc30e6fb4a4d87dcc5f814ae4d33114b27/research/examples/sensory_organization/calibration.rs
