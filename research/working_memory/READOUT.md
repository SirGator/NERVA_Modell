# Auswahl des Lesers

Festlegung nach Prüfung der Impulsbereiche auf einem Teil des
Unterrichts und vor der Auswertung. Bei 100 000 Kernzellen
kommen pro Primäradresse im Mittel 390,625 Zellen zum Einsatz.
Die Summe über vier Takte wird durch viermal diese Zahl geteilt.
Im Kontrollkanal ist ein Impuls je Takt der Bezugspunkt.
Bei beiden Eingängen sind fünf Abbildungen auf das Intervall
0 bis 256 zugelassen.

* Der lineare Anteil, nach oben begrenzt und abgerundet.
* Die Quadratwurzel desselben Anteils mit derselben Grenze.
* Das Dreifache des Anteils mit derselben Grenze.
* Die binäre Schwelle bei einem Achtel.
* Die binäre Schwelle bei einem Viertel.

Zu den 256 Eingängen kommt eine Konstante. Rekursive
Kleinste-Quadrate-Aktualisierung mit Strafstärken 1, 10 und
100 auf die variablen Gewichte. Alle 30 Ausgänge teilen sich
die bereits im [Lernspeicher](../edit_memory/ONLINE.md)
untersuchte inverse Eingabestatistik. Jeder Ausgang lernt einen
Zielwert von eins bei seinem Symbol und sonst null. Vor der
Integration werden die Gewichte gemeinsam so gerundet, dass
die Summe der Absolutbeträge in jeder Zeile höchstens 65 535
beträgt. Bei einem Gleichstand gewinnt Stille. Entscheidend
ist die Zahl richtiger Einzelzeichen auf 340 Entwicklungsbildern.
Bei Gleichstand die erste Variante nach obiger Reihenfolge und
dann die kleinere Strafstärke.

Ein erkannter Buchstabe lädt einen neuen Platz mit 26
vorzeichenbehafteten Potenzialen. Die Werte werden pro Fenster
mit 63/64 multipliziert und zum Betrag null hin gerundet. Bei
einem Hinweis aktivieren drei konkurrierende Verbindungen
den ältesten Platz, den jüngsten Platz oder die Löschung aller
Plätze. Die Verbindungen beginnen ohne Gewicht. In den
Demonstrationen verstärkt eine bestätigte erste Ausgabe, die
eindeutig zum ältesten oder jüngsten Platz passt, die jeweilige
Verbindung. Eine Demonstration ohne Ausgabe verstärkt den
Löschweg. Fehler in der Zeichenerkennung werden nicht mit den
Versuchsdaten berichtigt. Gelernt wird ausschließlich aus den
36 Demonstrationen. Nach der Wahl aktiviert jeder weitere
Kameratakt einen Platz und entfernt ihn. Bei Überlauf werden
die ältesten Werte verdrängt. Der Eingang ist während der
Ausgabe gesperrt. Es gibt keine automatische Start- oder
Endmarkierung je Aufgabe.

Zur Kontrolle der Reihenfolge werden die beiden Verbindungen
für die erste und letzte Position vertauscht. Für die Kontrolle
ohne Speicherung leert ein als leer erkanntes Fenster vor der
Richtungswahl alle Plätze. Die Kontrollrechnungen verwenden
dieselben vier Impulsfelder je Fenster wie der Hauptlauf.
