# Wie schnell laufen zwei Fortsetzungen auseinander?

Aus demselben gespeicherten Paar von Gast und Modell bei Fensterstand
62.853 entstanden zwei verschiedene Verläufe. Im abgebrochenen Original
und in der erneuten Fortsetzung stimmen die ersten 19 Bilder überein.
Schon im ersten abweichenden Bild verändern sich einzelne Impulszeiten
im Kern. Erst 152 Fenster später unterscheidet sich die an den Gast
gesendete Aktion. Das sind 7,60 s Modellzeit zwischen den Fenstergrenzen.

## Was zuerst auffällt, hängt von der Messgröße ab

Verglichen werden die beiden Verläufe ab Index 0. Ein Fenster dauert
50 ms. Die Zeitwerte in der Tabelle sind µs ab der vorherigen
Fenstergrenze, jeweils Original und erneute Fortsetzung.

| Index | erstes abweichendes Merkmal |
|---:|---|
| 19 | Bildinhalt, visuelle 5-ms-Zählung, Gewichtsbewegung. Sehzelle 248 feuert bei 2.505 und 2.485 µs. |
| 19 | Kernzelle 259 in Oktant 2 und Hemisphäre H3. Ihr dritter von fünf Impulsen liegt bei 25.170 und 25.193 µs. |
| 26 | Gesamtzahl visueller Impulse |
| 81 | Impulszahl des gesamten Kerns und erstmals eines einzelnen Oktanten (Oktant 4) |
| 167 | Motorzelle 616 feuert bei 46.151 und 46.243 µs |
| 168 | Motorvektor |
| 171 | Gesendete Aktion |
| 172 | Erstes abweichendes Zellereignis der Aktionskopie |
| 174 | Anzahl neuer und vorhandener Synapsen |
| 192 | Anzahl abgebauter Synapsen |

Die acht räumlichen Oktanten und vier Hemisphären sind verschiedene
Einteilungen derselben Kernzellen. Der erste Unterschied in den exakten
Impulsfolgen liegt in H3 bei Index 19, in H1 bei 68, in H0 bei 69 und in
H2 bei 168. Die Reihenfolge belegt keine Weiterleitung von einer
Hemisphäre zur nächsten. Der visuelle Eingang kann sich fortlaufend
unterscheiden. Der Vergleich variiert weder gezielt einzelne Bildmerkmale
noch die Verbindungen zwischen den Hemisphären.

## Je 10.037 Fenster, entsprechend 501,85 s

Die dritte Zeile beschreibt die getrennte [Modellübertragung](FREE01_RECOVERY.md)
bei Stand 72.890 auf einen frischen Desktop. Das Netz ist dort schon
501,85 s älter. Alter und Umgebung ändern sich zusammen. Ein unmittelbarer
Vergleich einzelner Ereigniszeitpunkte ist nur für die ersten beiden
Zeilen sinnvoll.

| Verlauf | Sehimpulse pro Fenster | Kernimpulse pro Fenster | Motorimpulse pro Fenster | Fenster mit Ausgabe | Synapsen neu / entfernt | Bestand |
|---|---:|---:|---:|---:|---:|---:|
| Original | 516,92 | 40,37 | 0,906 | 4.217 | 2.492 / 2.483 | 2.698 → 2.707 |
| Gleicher Start | 637,61 | 49,25 | 1,092 | 5.282 | 2.787 / 2.779 | 2.698 → 2.706 |
| Älteres Netz, neuer Desktop | 313,02 | 27,77 | 0,234 | 1.862 | 481 / 475 | 2.707 → 2.713 |

Bei gleichem Start unterscheiden sich in 9.904 von 10.037 Fenstern die
Bilder (98,7 %) und in 6.430 Fenstern die gesendeten Aktionslisten (64,1 %).
Trotzdem liegen die Synapsenbestände am Ende nur einen Kontakt
auseinander. Auch das Verhältnis der Kernimpulse zu Sehimpulsen ist
ähnlich (0,0781 gegenüber 0,0772). Diese Summen sagen wenig über die
Übereinstimmung der Verläufe aus. Die Zahl der Ausgaben bewertet
weder deren Sinn noch einen Aufgabenerfolg.

Auch in den 2.000 Fenstern der dritten Phase, in denen beide Läufe
keine Aktionen an den Gast sendeten, blieben die Umgebungen verschieden.
Im Original gab es 625 verschiedene Bilder und 24,32 Kernimpulse pro
Fenster, beim erneuten Start 14 Bilder und 46,15 Kernimpulse. Eine
Ausgabepause allein schafft also keine identische Reizfolge. Um
Lernregeln direkt zu vergleichen, lässt sich eine gespeicherte Bildfolge
mit denselben Rückmeldungen auf mehreren Modellkopien abspielen.

## Nachprüfung ohne Gast

Die [Kompaktdaten](intrinsic-guests.json.gz) enthalten Summen pro Phase
und die ersten Zeitunterschiede. Bilder und konkrete Eingaben sind
ausgelassen. Die erste Prüfung verwendet diese Datei. Die letzte Zeile
benötigt die drei lokalen Archive und erneuert nur die Kompaktdaten.

```sh
cd research
python3 -B -m observatory.intrinsic_guests
python3 -B -m unittest observatory.test_intrinsic_guests
python3 -B -m observatory.intrinsic_guests --collect ../../.nerva-runs
```

Der Leser prüft die beiden veröffentlichten 12.000er-Abschnitte vor
dem Kürzen auf die gemeinsame Länge. Er prüft Abstammung, Modell- und
Journalprüfsummen, Uhr, Phasen, Rückmeldungen und Synapsenbilanz. Beim
Original bindet er den unvollständigen Abschnitt über die archivierten
Prüfsummen an den rekonstruierten Modellstand. Die letzten zwei
unvollständig zugeordneten Geräteereignisse bleiben ausgeschlossen.

Für die ersten 200 Fenster werden die vollständigen Zellereignisse
als Paare von Zellnummer und µs mit Mehrfachheiten verglichen. Der
Leser prüft die Originaldateien gegen die übertragene Kopie und in
beiden Verläufen die Ereignisse gegen regionale Impulszahl, aktive
Zellen, ersten Impuls und zehn 5-ms-Intervalle. Die regionalen
Zusammenfassungen allein können einzelne Zeitverschiebungen verdecken.
