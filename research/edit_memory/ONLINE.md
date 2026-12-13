# Kann die NERVA-Zelle die bessere lineare Regel online lernen?

Anschlussversuch nach den [Kontrollen](CONTROLS.md). Die
quadratisch regularisierte Regression mit allen 34 Eingängen
erreichte beim bekannten Sprachtest 85,25 Punkte. Es folgt eine
technische Überprüfung, keine unabhängige Bestätigung dieses Werts.

Die rekursive Methode der kleinsten Quadrate kommt auch bei
[FORCE für impulsgebende Netze](https://www.nature.com/articles/s41467-017-01827-3)
vor. Hier wird nur die Adressfreigabe eines vorhandenen Lesers
aktualisiert. Jedes Lernbeispiel liefert in derselben Gewichtung
wie im Hauptversuch genau einen Schritt. Es gibt keine Rückführung
der erzeugten Antworten und keine Rückmeldung über spätere
Prüffragen. Die Lernziele der Adressfreigabe sind vorgegeben.

Wir halten die 34 Gewichte und eine gemeinsame 34 × 34 Matrix P.
Sie beschreibt die Inverse der regularisierten Summe der äußeren
Produkte der bisherigen Eingänge. Beim ersten Signal x = (1, v)
startet die Konstante beim Zielwert und alle übrigen Gewichte
bei null. Die vier Blöcke von P sind 1 + vᵀv / λ, −vᵀ / λ,
−v / λ und I / λ. Damit bleibt die Konstante ohne Strafe.
Für die weiteren Eingänge lautet die Aktualisierung

    u = P x
    d = 1 + xᵀ u
    w ← w + u (y − xᵀ w) / d
    P ← P − u uᵀ / d.

Die Matrix koppelt alle Eingänge dieser Zelle. Das ist eine
stärkere Voraussetzung als bei einem Update mit nur einer
synaptischen Spur. Das Erlernen der Gewichte findet in Python
statt. Bei der Auswahl integriert die NERVA-Zelle die Ströme
der gerundeten Gewichte. Der Faktor für die Umrechnung ist
höchstens 4 096 und so klein, dass die Summe der Beträge nach
Rundung höchstens 65 535 beträgt. Welche Eingänge den Kandidaten
bestimmen, bleibt unverändert.

Der Abgleich mit der direkten Lösung nach 1, 16, 64, 256 und
allen Lernbeispielen sowie ein zweiter Durchgang in umgekehrter
Reihenfolge prüfen das Update. Beide Läufe beginnen ohne
gelernte Gewichte. Dieselben vier Werte für λ wie bei den
Kontrollen. Jeweils die beste Freigabeschwelle auf Entwicklung
nach der ganzzahligen Integration. Wir vergleichen die so
erreichte Punktzahl, die Zahl geänderter Entscheidungen gegenüber
der direkten Regression und die beiden Betriebsmodi mit der
bisherigen Regel. Die ergänzenden Ergebnisse auf den bekannten
Fragen werden unabhängig von ihrer Richtung berichtet.
