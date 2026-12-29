# Reicht eine gleich große lokale Änderung pro Bild?

Beim [neutralen Empfänger](https://github.com/SirGator/NERVA/blob/b1a71f6/docs/research/local-practice.md)
veränderte die Vielfalt der Beobachtungen je Aktualisierung die
Lernbedingungen. Hier prüfen wir die Rolle der Fensterbreite auf
dem [visuellen Prüfstand mit selbst gebildeten Zeichenpfaden](refinement-circuit.md).
Jeder bisherige Block umfasst 16 Bild-Zeichen-Paare und zeigt jede
der vier Klassen viermal. Dadurch herrscht in diesem Versuch
bereits bei kleinen Blöcken eine ausgeglichene Klassenhäufigkeit.

## Ablauf

Auf 40 neuen Graphen 22821 bis 22860 beginnen wir mit 256
ungerichteten Impulsen der Dichte 1/32, der Rückmeldung der
eigenen eindeutigen Ausgabe und lokaler Partnerwahl für die
Zeichenverbindungen mit dem festen Startbetrag 0,35. Die
Eingabeports und Ausgabeports haben feste Identitäten. Bei
vier getrennten Zuordnungen folgen je 64 Paarungen zur
Bildkontaktbildung und 256 zum Gewichtslernen. Alle Bedingungen
beginnen mit denselben Quelllisten und derselben Vorgeschichte.
Sie sehen dieselben Bildmasken in derselben Reihenfolge mit
Licht 210 und 255. Die Zeitschritte zwischen Beobachtungen bleiben
gleich. Spätere Netzantworten dürfen sich unterscheiden.

Die zentrierte Kontaktregel des Frameworks und das Budget 1,5 pro
Empfänger bleiben erhalten. Die drei Hauptstufen verwenden pro
Änderung 16 Paare bei Rate 0,010, 32 bei 0,020 und 64 bei 0,040.
Bei gleicher nomineller Rate je Paar gibt es also 16, acht oder
vier Eingriffe. Die Referenz mit 16 Paaren behält die bisherigen
Sperrkontrollen der neuen E- und I-Kontakte. Zusätzlich vergleichen
wir 16 bei 0,005, 32 bei 0,010 sowie 64 bei 0,010 und 0,020.
Die zeitliche Gruppierung beeinflusst auch die Zentrierung,
die Normalisierung und die Zahl der Budgetkorrekturen.

## Auswertung

Für 48 bisherige Testpositionen mit neuen Masken messen wir
Antworten bei vier Helligkeiten. Jede Kombination aus Graph,
Position und Licht zählt genau dann als vollständig, wenn alle
vier Zuordnungen stimmen. Das Ziel muss selbst aktiv sein und
die höchste Ausgabespur tragen. Wir berichten außerdem die
Einzelantworten, ausbleibende Zielaktivität und die Zahl der
zusätzlich aktiven Ausgaben.

Die Hauptfrage ist, ob 64 bei 0,040 gegenüber 16 bei 0,010 mindestens
384 der 7.680 Positionen gewinnt, auf wenigstens 26 Graphen besser
ist und bei 190 und 235 zusammen höchstens 76 Positionen einbüßt.
Für eine besonders nachteilige Wirkung gelten dieselben Grenzen in
umgekehrter Richtung. Zusätzlich berichten wir denselben Vergleich
bei halbem Ratenbudget und 64 gegen 16 mit festem Schritt 0,010.
Keine nachträglich gewählte Variante ersetzt die Hauptprüfung.
Die Bilder sind synthetisch und kommen aus dem isolierten Test.
