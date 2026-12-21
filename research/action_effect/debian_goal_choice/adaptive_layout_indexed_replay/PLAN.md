# Getrennte Erkundungszustände pro tonischer Eingabe

Der vorhandene globale Gegentastenregler wird gegen
einen Regler mit zwei getrennten Zuständen verglichen.
Der Index ist die exakte Folge der tonischen Paare
aus Zeit und Rezeptoradresse. Der Index entsteht aus
dem Empfangssignal. Er verwendet weder den
Versuchskontext noch die Belegung oder den Bildhash.
Zwei Einträge reichen für die zwei Eingaben des
vorliegenden Protokolls. Bei Überlauf wird der am
längsten nicht verwendete Eintrag verdrängt.

Regel, Auslöseschwelle und native Lernprozesse bleiben
gleich. Innerhalb eines Eintrags gelten die zuletzt
beobachtete wirksame Taste und die Fehlversuche seit
der letzten passenden Rückmeldung. Inaktive Einträge
werden während der anderen Eingaben nicht verändert.

Das Replay reproduziert zuerst die vorhandenen
Motorläufe und prüft dann die indexierte Variante.
Die zwei Mehrkontext-Verläufe bilden den
Hauptvergleich. Die vier Verläufe mit einer
einzigen tonischen Eingabe dienen als Invarianzcheck.
Gemessen werden wirksame eigene Vorschläge,
Warteentscheidungen und erzwungene Tests, jeweils
über die ganze Phase und in ihrer zweiten Hälfte.
Aufzeichnungen mit Interventionen liefern
physische Effekte aus bereits vermessenen
RGB-Paaren. Sie sind keine neuen Gastläufe.
