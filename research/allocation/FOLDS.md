# Zusatzprüfung der Lernbereitschaft über acht Aufteilungen

Entscheidung nach dem ersten Befund der [Regulation](REGULATION.md).
Der direkte Schritt verlor netto 54 Treffer auf der strengen Testmenge.
Beide gebremsten Varianten gewannen jeweils vier. Dieses kleine Plus
könnte von der gewählten Folge und dem Aufgabenmaterial abhängen.

Wir verwenden nur die 11 514 offiziellen Lernfälle. Für jede
normalisierte Wortfolge bestimmt SHA-256 mit Präfix 12981 modulo
acht eine Gruppe. Im Durchlauf i dient Gruppe i als ungeübte Prüfung,
Gruppe i+1 modulo acht als spätere Lektionen in Reihenfolge mit
Präfix 12982 und alle sechs übrigen Gruppen als Ausgangsmaterial.
Gleiche normalisierte Texte bleiben zusammen. Jede Zeile geht genau
einmal in die ungeübte Prüfung ein. Die späteren Lektionen und alten
Bestände werden im selben Endzustand abgefragt.

Die Konfiguration D mit acht Durchgängen, Margenregel und Mittelung
bleibt fest. Wörterbuch und Verbindungen entstehen für jede Runde
neu aus ihrem Ausgangsmaterial. Die acht Bedingungen folgen der
[Regulationsprüfung](REGULATION.md). Die tatsächliche Häufigkeit
aktiver Eingänge im jeweiligen Ausgangskurs initialisiert die Zähler.
Für jeden Lauf werden alle Antworten eingefroren, bevor die jeweilige
ungeübte Gruppe bewertet wird. Kein Zugriff auf Entwicklungs- oder
offizielle Prüfdaten. Die Zeilen waren bereits Teil des vollen
Lernmaterials früherer Modelle. Es handelt sich um eine interne
Replikation mit anderem Startwissen. Ein unbekannter externer
Datensatz bleibt eine offene Anforderung.

Hauptvergleich ist der Erhalt zuvor richtiger Antworten auf den
jeweils alten Fällen bei lokal gebremster, im Mittel gleich
gebremster und direkter Korrektur ohne zusätzliche Zellen. Getrennt
zählen wir Gewinne, Verluste und die Richtung der Differenz pro
Durchlauf für alle drei Teilmengen. Alle acht Durchläufe und alle
Varianten bleiben im Bericht. Die Lernmengen überschneiden sich.
Die Durchläufe sind keine unabhängigen Wiederholungen und die
Treffer auf alten Fällen enthalten Mehrfachzählungen.
