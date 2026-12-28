# Die mittlere Abweichung bringt bei der weiteren Übung wenig

**1.688 von 1.920 Bildern** sind auf 40 neuen Graphen in allen vier
Benennungen richtig. Die unveränderte [Nachbarregel](refinement-neighbor.md)
erreicht hier 1.685. Der kleine Gewinn entspricht drei Punkten auf
fünf positiven Graphen. Sowohl das [Verbesserungsziel](refinement-update-protocol.md)
als auch der gewünschte Rückgang ausbleibender Zielreaktionen werden
verfehlt. Beide Verfahren überschreiten die absolute Grenze von 1.632.

## Was wird geprüft?

Die anfängliche Wahl der Kontakte aus 64 Bild-Zeichen-Paaren bleibt
unverändert. Bei den anschließenden 256 Paaren ergänzt b den Beitrag der
Mittelwerte in der bestehenden Regel zur Gewichtsänderung. Bei den
vier Ausgabezellen dienen die eigene Bildantwort und ein Siebtel der
späteren Antwort des jeweils direkt verbundenen Eingangs als Messwerte.

Die [Herleitung in Lean](https://github.com/SirGator/NERVA_Math/blob/e220bac/docs/update-level.md)
zeigt für ein festes Beobachtungsfenster, wie sich die Wirkung einer
Änderung von b aus der verbleibenden mittleren Abweichung ergibt.
Die gemeinsame Gewichtsgrenze pro Zielzelle kann diese Wirkung
umkehren. Bei Änderung der Regel allein für erregende Quellen
können sich deshalb auch die hemmenden Gewichte indirekt ändern.

Auf 22131 bis 22140 erreichen b = 0, 1/32, 1/8, 1/2 und 1 jeweils
446, 446, 446, 443 und 441 von 480 vollständigen Bildern. Die beiden
besten positiven Werte erreichen je 1.869 Einzeltreffer, einen mehr
als die Referenz. Gewählt wird 1/32.

## Bestätigung auf 22141 bis 22180

| Geänderte Quelle oder Kontrolle | Punkte | Vollständig | Einzeln | Ziel stumm | Weitere aktiv |
|---|---:|---:|---:|---:|---:|
| Unverändert | 1.679 | 1.685 | 7.361 | 274 | 61 |
| Nur E | 1.681 | 1.687 | 7.361 | 275 | 59 |
| Nur I | 1.680 | 1.686 | 7.361 | 273 | 60 |
| Beide | 1.682 | 1.688 | 7.364 | 275 | 54 |
| Keine neuen Kontakte | −1.920 | 0 | 0 | 7.680 | 0 |
| Zufallsquellen bei gleicher Polarität | −519 | 35 | 2.240 | 5.420 | 64 |
| Wechselnde Benennung | −1.885 | 0 | 39 | 7.641 | 146 |
| Neue E gesperrt | −1.920 | 0 | 0 | 7.680 | 0 |
| Neue I gesperrt | 1.594 | 1.602 | 7.254 | 207 | 298 |

Die Differenz der Differenzen für beide Faktoren beträgt bei den
Punkten und vollständigen Bildern null, bei den Einzeltreffern drei.
Die gemeinsame Änderung erzeugt sieben weniger aktive Konkurrenten
und eine fehlende Zielantwort mehr. Ein Vorteil von 88 Punkten
gegenüber gesperrten I auf 23 Graphen bleibt unter beiden Vorgaben.
Bei Licht 190 fallen durch die Sperre zwei vollständige Bilder weg,
bei 235 sind es 84. Bei wirksamer Hemmung entfallen 209 der 275
fehlenden Zielreaktionen auf die dunklere Stufe. Die Verteilung der
Helligkeit ist für weitere Versuche eine wichtige Kontrolle.

## Reproduktion

[Messdaten](refinement_update) mit Zeitfenstern, Kontaktlisten,
Gewichten, Spikes und allen 78.720 Entscheidungen. Die Auswahl dauert
in Summe 167,49 Prozesssekunden bei maximal 18.488 KiB RSS, die
Prüfung 973,70 bei maximal 26.808 KiB je Prozess.

~~~sh
(cd Modell && cargo test --release --example token_binding --locked)
python3 -B research/token_ports/refinement_update.py
python3 -B research/token_ports/refinement_update.py --run /tmp/new-update --jobs 6
~~~
