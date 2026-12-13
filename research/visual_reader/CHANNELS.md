# Zusatzversuch zur Integration

Festlegung nach der ersten Gesamtauswertung, vor dem Training
der beiden Kontrollen. Aus den vorzeichenbehafteten Impulsen
lässt sich bei bekanntem Anfangswert die erreichte Stufe
rekonstruieren. Folgt daraus, dass der zeitlich begrenzte
Faltungsleser auch ohne eine explizite Integration auskommt?
Und was trägt die Differenz zusätzlich zur Stufe bei?

Verglichen werden die vorhandene Darstellung aus Stufe und
Änderung, nur Stufe und nur Änderung. In den letzten beiden
Fällen wird die jeweils andere Hälfte vor der ersten Faltung
auf null gesetzt, im gesamten Training und beim Lesen.
Die gespeicherte Parameterzahl bleibt gleich, die Zahl der
wirksamen Eingangsgewichte halbiert sich. Beide Kontrollen lernen
von der gleichen Initialisierung aus auf denselben Zeilen und
in derselben Reihenfolge mit je acht Durchgängen und der gleichen
Auswahlregel. Alle drei Varianten verwenden die lineare Kennlinie.
Es gibt keine Anpassung des Fragenlesers.

Maß ist der Zeichenfehler einschließlich Leerzeichen auf allen
474 Seiten je Schrift nach der Ganzzahlprojektion. Wir berechnen
den gemeinsamen Editierabstand geteilt durch die Länge aller
Vorlagen sowie die gepaarte Differenz gegenüber beiden Kanälen.
Für ein beschreibendes 95-Prozent-Intervall ziehen wir 2 000 Mal
ganze Artikel mit Zurücklegen, Startwert 10144. Die Bildpunkte
und Texte der Prüfseiten sind aus dem ersten Versuch bekannt.
Es gibt nur einen Trainingsstart je Bedingung. Die Vergleiche
dienen der Diagnose und werden nicht für die Wahl des Modells
oder der Ausgaberegel verwendet.
