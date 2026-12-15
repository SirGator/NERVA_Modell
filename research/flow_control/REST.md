# LR-0084 · Lokale Reaktivierung in einer Ruhephase

Explorative Festlegung nach der Hauptauswertung. Zwei Serien aus je
drei Graphen und zwei Belegungen (84401–03 × 8441–42, 84411–13 × 8451–52).
Ausgangsregel wie im Haupttest, vier geteilte Zellen, vier Alternativen.
Nach den 198 Erwerbsfenstern ein Leerfenster und sieben weitere
Ruhefenster unter fortlaufender STDP. Keine sensorischen Hinweise in
der Ruhe. Für jede Zelle zählt allein, ob sie im vorigen Fenster
gefeuert hat (x = 0 oder 1). Eine Spur mit Startwert null folgt
h ← a h + (1−a) x. Wir vergleichen a = 1/2 und a = 127/128.

Pro Ruhefenster und Zelle liefert ein fester, unabhängiger Zufallsstrom
bei U < h einen lokalen Impuls von 1,6 nach 1000 µs. Technisch wird der
Antrieb vom nativen Versuchshost eingegeben. Der Host kennt weder
Reizgruppen noch Zielpfade. Für eine exakte Mengenkontrolle werden
dieselben Impulse zusätzlich im zweiten Durchlauf an eine feste,
zufällige Permutation der Zelladressen geschickt. Die zeitliche Folge
der Kontrollimpulse stammt aus dem ersten Lauf. Dieses externe
Kontrollverfahren bleibt von der lokalen Regel getrennt. Referenz ohne
Antrieb. Keine Gewichtsänderung auf Prüfkopien.

Primär zählt ein intern fortgesetzter Ablauf nur bei eindeutiger
X-, Y-, Z- und W-Identität am Beginn und den drei folgenden
Leitungstakten im selben Fenster. Je Gruppe mindestens vier exklusive
Zellen und ein strikter Vorsprung. Spätere Stufen bekommen dabei
keine weiteren Impulse. Pro Arm zusätzlich Anzahl selbst ausgelöster
Impulse, Entladungen, Gewichtsänderungen und strenge Enderfolge wie
im Hauptversuch. Voraussetzung für einen weiterführenden Test sind
mindestens ein solcher Ablauf pro Serie, mehr Abläufe als nach
Adresspermutation und kein Verlust der strengen Erfolge gegenüber
der Referenz. Keine Interpretation als Nachweis von Konsolidierung,
spontaner Reaktivierung ohne Antrieb oder Langzeitgedächtnis.
