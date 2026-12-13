# H214 · Ein Pixel verdrängt den Buchstaben erst bei Wiederholung

[Plan](H214.md) · [Nachrechnung](repeat_evidence.py) · [Tests](test_repeat_evidence.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/695da857198c2069ec85314f798101a735ae8a01/research/validation/CheckRepeatEvidence.lean)

**Eine einzelne Pixelstörung kostete die neue Regel keinen der
16 zuvor erkannten Fälle. Zwei identische Störungen kosteten sie
fünf.** Auch echte neue Wirkungen mussten sich wiederholen.
Nach acht weiteren Übungen erkannte die neue Regel in beiden
aufgezeichneten Verläufen jeweils zwei Buchstaben weniger als
die Regel aus [H211](H211-results.md).

## Was die Zelle vergleicht

Jede der 29 lokalen Zellen speichert die letzte nichtleere Menge
von Änderungsmerkmalen, die zusammen mit der Kopie ihrer eigenen
Taste ankam. Diese Spur beginnt leer. Stimmen die neuen Merkmale
genau mit der Spur oder mit der Menge der aktuell leitenden
Kontakte überein, darf die Zelle ihre Kontakte wie in H211
aktualisieren. Bei einer Abweichung ändert sich nur die Spur.
Beide Vergleiche erfolgen vor der Aktualisierung.

Pausen, Kopien anderer Tasten und leere Bildänderungen lassen
die Spur dieser Zelle bestehen. Bei gesperrtem Lernen bleiben
auch die Spuren eingefroren. So kann eine Wiederholung noch
viele Fenster später zählen.

## Welche Buchstaben die Zellen erwarben

Wir begannen in beiden Verläufen mit demselben gespeicherten
H203-Zustand und 21 eindeutigen Antworten auf die 26
[H136-Buchstabenproben](H136-results.md). Bei einer eindeutigen
Antwort feuert allein die zum Zeichen gehörige Zelle. Die
Prüfung erfolgt ohne eigene Tastenkopie und ohne Lernen.
Die 272 Bilder und tatsächlich ausgeführten Tasten aus H211
blieben für beide Regeln gleich.

| Verlauf | Regel | Treffer nach 4 Übungen | Treffer nach 8 Übungen | Neu erworben bis Übung 8 |
|---|---|---:|---:|---|
| Ungestört | H211 | 25 | 26 | j, d, k, q, r |
| Ungestört | Wiederholung | 22 | 24 | j, d, q |
| Mit Rücktaste | H211 | 22 | 23 | r, d |
| Mit Rücktaste | Wiederholung | 21 | 21 | keine |

Im ungestörten Verlauf traf die Wirkung von j erstmals in
Fenster 42 und erneut in 63 ein. H211 erkannte j ab 42, die
neue Regel ab 63. Bei d verschob sich der Erwerb von 45 auf 82,
bei q von 58 auf 117. Für k und r gab es jeweils nur eine
passende Kopie. Im Verlauf mit äußerer Rücktaste gab es für
r und d ebenfalls jeweils nur eine nichtleere passende Kopie.
Alle Indizes beginnen bei null.

In den unveränderten Folgen verlor keine Regel einen bereits
erkannten Buchstaben. Der Unterschied entstand beim Erwerb.
Auch die Zahl der Gewichtsschritte allein zeigt diesen Unterschied
nur unvollständig. Im gestörten Verlauf ließ die neue Regel
23 Aktualisierungen zu. Dabei stiegen 1 205 einzelne Gewichte
um eine Stufe und acht sanken. Kein Kontakt wechselte zwischen
leitend und stumm.

| Verlauf | Regel | Leitend nach 4 Übungen | Leitend nach 8 Übungen | Einschaltungen bis Übung 8 | Abschaltungen bis Übung 8 |
|---|---|---:|---:|---:|---:|
| Ungestört | H211 | 2 765 | 2 827 | 514 | 60 |
| Ungestört | Wiederholung | 2 462 | 2 677 | 304 | 0 |
| Mit Rücktaste | H211 | 2 457 | 2 555 | 236 | 54 |
| Mit Rücktaste | Wiederholung | 2 373 | 2 373 | 0 | 0 |

Zu Beginn leiteten 2 373 Kontakte. Die beiden rechten Spalten
zählen Schaltvorgänge über alle 29 Zellen inklusive Sondertasten.

## Wie oft ein einzelner Pixel die Zuordnung verdrängte

Für jede der 22 aufgehobenen Eingaben aus [H213](H213-results.md)
rekonstruierten wir den Zustand beider Regeln unmittelbar vor
der eigenen Kopie. Beide erkannten dieselben 16 Fälle. Jede der
elf möglichen Varianten pro Fall begann erneut bei diesem Stand.
In der zweiten Prüfung traf dieselbe Pixeländerung zweimal mit
derselben Tastenkopie ein. Keine Variante wirkte in spätere
Versuchsfälle fort.

| Rückmeldung | Regel | Fälle mit mindestens einem Verlust | Varianten mit Verlust | Passende Kopien bis zur Korrektur |
|---|---|---:|---:|---:|
| Einmal | H211 | 5/16 | 55/176 | 2 |
| Einmal | Wiederholung | 0/16 | 0/176 | entfällt |
| Zweimal | H211 | 10/16 | 83/176 | 2 |
| Zweimal | Wiederholung | 5/16 | 55/176 | 3 |

Die fünf Verluste nach zweimaliger Störung betrafen g in 160,
l in 163 und 231, x in 245 und m in 268. Die Spur war vor
allen fünf Ereignissen leer. Die erste Störung belegte die
Spur, die zweite änderte die Kontakte. Beim Wechsel zurück zum
richtigen Zeichen belegte die erste passende Kopie wiederum
nur die Spur. Erst nach zwei weiteren Kopien war die Antwort
wieder eindeutig. Bei allen Verlusten blieben zunächst sämtliche
Zellen auf die Buchstabenprobe stumm.

Als Kontrolle setzten wir die neue Regel mit derselben Spur auf
die ursprünglichen H211-Gewichte und Schaltzustände an. Sie ergab
dieselben Verlustzahlen wie auf ihren eigenen Zuständen. Die
176 Varianten teilen sich 16 Ausgangsfälle. Aus ihnen lässt
sich keine Häufigkeit realer Störungen ableiten.

## Wann ein gelerntes Muster die Zelle zum Feuern bringt

**Die Zelle kann schon ein einzelnes wiederholt bestätigtes
Merkmal lernen. Zum Feuern muss der Antrieb mindestens acht
betragen.** Bei einer Probe ohne
Tastenkopie zählt jedes aktive Merkmal eine Einheit. Jeder
Unterschied zur leitenden Menge kostet 16 Einheiten. Bei
exakter Übereinstimmung entspricht der Antrieb deshalb der
Merkmalszahl.

In den 55 Verlustvarianten der neuen Regel nach doppelter
Störung führte eine Probe des Pixelmusters selbst nur zehnmal
zur eindeutigen Antwort. Das waren die zehn Muster mit neun
Merkmalen im Bildinneren. Bei 25 Randmustern mit sechs und
20 Eckmustern mit vier Merkmalen blieb die Antwort unter der
Schwelle, obwohl die Leitung das Pixelmuster übernommen hatte.

In der synthetischen Kontrolle mit anfangs leeren Kontakten
löste ein reproduzierbarer Pixel mit neun Merkmalen nach der
zweiten passenden Kopie eine Antwort aus. H211 brauchte eine
Kopie. Die strengere Größensperre aus H213 ließ auch bei fünf
Kopien keine Zuordnung entstehen. Wechselten sich eine Aufhellung
und eine Abdunklung von Anfang an in der Folge `ABABABABAB`
ab, erwarb die neue Regel keine der beiden
Zuordnungen. Nach zwei A am Anfang blieb die Antwort auf A
in der Folge `AABABABABA` erhalten.

## Was Lean absichert

Lean zeigt, dass eine gültige Leitung bei passenden Beobachtungen
erhalten bleibt, solange keine Abweichung unmittelbar die vorige
Spur wiederholt. Passive Fenster unterbrechen diese Wiederholung
nicht. Bei leerem Anfang genügen zwei gleiche nichtleere
Beobachtungen für die Leitung. Für eine vorläufige Zuordnung
auf Stufe eins mit passender Spur genügen auch zwei gleiche
abweichende Beobachtungen, um sie zu ersetzen.

Aus jedem gültigen Kontaktzustand reichen fünf gleiche nichtleere
Kopien für eine vollständige Umstellung auf das neue Muster mit
Gewicht vier. Vier können zu wenig sein. Dieselbe Grenze gilt für
eine anschließende Korrektur. Die Regel kann die Wiederholung
einer Täuschung ebenso bestätigen wie eine echte Tastenwirkung.

Diese Prüfung blieb lokal. Sie zeigt weder eine verbesserte
Aufgabenlösung noch die künftigen Tasten eines Systems, das mit
der neuen Regel selbst im Gast handeln würde.

## Wiederholung

Ab `research/` mit den privaten H211-Aufnahmen, den H136-Proben
und den Auswertungen von H211 und H213. Für die Ergebnisdatei
einen neuen Pfad verwenden.

```sh
python -B -m unittest intrinsic.test_repeat_evidence
python -B -m intrinsic.repeat_evidence "$INTR/H211" "$INTR/setup-H214/results.json"
```

SHA-256 der Auswertung
`252bd453a7b7a76d662a873e5cb21adc5b260dd26bc205826635ab1f4d453693`.
