# H269 · Neue Ordnernamen und eine verschobene Spalte

[Plan](H269.md) · [Gastlauf](https://github.com/SirGator/NERVA_Modell/blob/42bc17f2c2435b0cba74ac8069286107987a4154/research/intrinsic/margin_study.py) · [Prüfung](https://github.com/SirGator/NERVA_Modell/blob/d2a41c4ac3194bf88a0035d1314ef94bc60d7ccd/research/intrinsic/margin_audit.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/6ffdbddaaa67d4e895cb8c42c7c9ec997c202b32/research/validation/CheckFollowingInk.lean)

**16 von 16 Doppelaufgaben gelangen.** Bei jeder Frage zum
letzten Zeichen des ersten Ordners wechselte die Antwort,
wenn x und y die Plätze tauschten. Bei jeder Frage zum Anfang
des letzten Ordners blieb die Antwort gleich.

Die isolierte Debian-13-VM startete pro Durchgang mit geöffnetem
Terminal und Aufgabe.txt. Das Labor richtete die Ordner über
Thunar ein und wechselte nach der ersten Frage den sichtbaren
Text. NERVA erzeugte jede Liste mit den einzelnen Tasten l, s
und Enter. Alle Buchstaben waren unmittelbar im ersten freien
Antwortfenster richtig. Jeweils sieben anschließende Fenster
blieben ohne Taste. Kein Antwortbuchstabe wurde abgeschickt.
Jeder Versuch begann beim gleichen [H267-Stand](H267-results.md)
mit einer Million Kernzellen. Der Abruf blieb eingefroren.

| Erster Name in beiden Reihenfolgen | Letzter Name | Anfang des letzten | Ende des ersten | Versatz der ersten Namensgruppe |
|---|---|---|---|---:|
| Braxy und Brayx | Ymint | y und y | y und x | 0 Pixel |
| Branaxy und Branayx | Xmint | x und x | y und x | +20 Pixel |
| Braanaxy und Braanayx | Xmint | x und x | y und x | +30 Pixel |
| Brixiy und Briyix | Ymint | y und y | y und x | +10 Pixel |

Die Spaltenanfänge waren in beiden Zeilen 0, 9, 20, 30 und 41.
Bei acht Buchstaben verschoben sie sich auf 0, 10, 21, 31 und
42. Neben dem Abstand änderte sich auch der Name. Bei den
letzten beiden Namen stand ein i zwischen den Tauschzeichen.
In allen acht Vergleichen gleicher Frage änderten sich genau
164 Bildstellen innerhalb der beiden Zeichen, davon 76 nach
Binarisierung.

Dies erweitert die Bedingungen aus [H268](H268-results.md).
Die zwei englischen Fragen, die möglichen Antwortzeichen und
die Oberfläche blieben vertraut. Der entworfene Vergleich mit
dem Rand eines Zeichens kann einen Treffer über freie Fläche
hinter dem Zeichen auswählen. Sinnverständnis und selbstständiges
Öffnen der Aufgabe werden hier nicht geprüft.

## Aufzeichnung und Kontrolle

Alle 272 Fenster und 16 Endzustände ließen sich reproduzieren.
64 eigene Tasten wurden übertragen. Der durchgehende lokale
Kamerafilm umfasst 4 567 Bilder in 456,7 Sekunden einschließlich
214 Wiederholungen. Bei der Kontrolle des Aufgabentexts
überschritten **zwei von 1 432 Bildern** an insgesamt 28
Stellen die Helligkeitstoleranz von 24 Stufen. Das Maximum war
32. Eine zweite Dekodierung verglich jedes dieser Aufgabenbilder
mit allen 47 Referenzzeilen. Der Abstand zur nächsten Alternative
überstieg den doppelten eigenen Fehler überall um mindestens
109 Stufen. Die separat gespeicherten Sensorbilder waren
verlustfrei. Prüfprotokoll SHA-256
`8a4767bc9c9d6129ddf5c65912dc0a9747809f481b455bc7e5edba8856fe80ca`.
