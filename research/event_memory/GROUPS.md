# Vergleichsreihe vor dem Antworttraining

Aus dem Training sind die 32 häufigsten Fragewörter einschließlich
Satzzeichen bekannt. Etwa 5 700 verschiedene Muster bleiben bei
Ersetzung aller selteneren Wörter durch denselben Platzhalter übrig.

Alle Varianten lernen die Spanne über drei Durchgänge in derselben
Folge. Die Eingangszahl des Positionsnetzes ist 131 072. Für die
Antwortwahl werden getrennte Netze trainiert.

| Variante | Eingänge | Gruppencode der Frage |
|---|---:|---|
| blind | 131 072 | überall derselbe |
| wide | 393 216 | überall derselbe |
| hash | 131 072 | feste Streuung der Muster auf 32 Nummern |
| bag | 131 072 | 32 Gruppen nach Wortvorrat |
| small | 131 072 | 8 Gruppen nach Wortfolge |
| form | 131 072 | 32 Gruppen nach Wortfolge |
| grounded | 131 072 | 32 Gruppen nach Lage und Umgebung der gezeigten Antwort |
| compact | 32 768 | dieselben Gruppen wie grounded |

Bei gleicher Frageform wird die Gruppe wiederverwendet. Für ungesehene
Formen die ähnlichste gelernte Frageform heranziehen. Bei Gruppen
aus Antwortbeispielen fließen ausschließlich Trainingsantworten ein.
Die formalen Gruppen verwenden weder Position noch Antwort.

Zur Vorhersage je Variante alle Positionen aus dem ersten Leser
und getrennt die markierten Positionen. Nur erstere bestimmen die
Auswahl. Bei gleicher exakter Trefferzahl weniger Eingänge, dann
frühere Zeile. Für die Paaraufgabe und Eingriffe die gewählte Variante
unverändert weiterverwenden. Fragenummern oder Testantworten dürfen
keinen Einfluss auf die Zuordnung zur Gruppe haben.
