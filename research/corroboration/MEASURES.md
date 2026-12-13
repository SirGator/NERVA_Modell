# Auswertungsdetails vor der ersten Prüfung der menschlichen Urteile

Für jede Kombination aus Person und gemeldetem Bit wird die
Schätzung der beiden Ausgänge getrennt geführt. Ein gemeinsames
Zeitfenster deaktiviert weitere Impulse desselben Sinneseingangs
für diesen Versuch. Es gibt eine Darbietung pro Unterrichtsfall.
Die unüberwachte Schätzung lässt jede Person einzeln weg und
nimmt die Mehrheit der neun übrigen als späteren Lehrerimpuls.
Dies setzt ein informatives Umfeld voraus. Zur Kontrolle dieselbe
Ereignisfolge mit ursprünglicher Paarregel und mit Lehrimpulsen
der Referenz. Je Person und Bit beginnt jeder Ausgang bei 1/2.
Die Regel aus [CIRCUIT.md](CIRCUIT.md) schätzt die bedingte Häufigkeit
je Meldung. Die eingefrorene Entscheidung verwendet den größeren
Summenstrom, bei Gleichstand Nein. Zur Prüfung der Abhängigkeit von
der Reihenfolge die Fenster umkehren. Die Reihenfolge der Quellen
innerhalb eines Fensters bleibt nach Eingang sortiert.

Die statistische Kontrolle lernt ohne Referenzen ein binäres Modell
mit einer Verwechslungsmatrix pro Person wie bei
[Dawid und Skene](https://doi.org/10.2307/2346806). Initialisierung
mit geglätteten Abstimmungsanteilen, Pseudoanzahl eins je Feld
und Klasse, 40 EM-Schritte über die Lernpaare. Im Test bleiben die
Parameter fest. Die Beobachtungen werden für dieses Modell als
bedingt unabhängig behandelt. Die separat gemessenen Korrekturen
und Rückschritte beziehen sich auf die harte Mehrheit.

## Kosten begrenzter Beobachtung

Dieser Zusatz entstand nach dem ersten konstruierten Versuch.
Für die 800 Textpaare
gibt es genau zehn nominell verschiedene Personen je Urteilssatz.
Die Liste der Personen ist bekannt, das jeweilige Urteil wird erst
nach Auswahl beobachtet. Ordne nach dem Betrag der Differenz des
Ja-Gewichts nach beiden möglichen Meldungen, bei Gleichstand nach
pseudonymisierter Kennung. Verwende die erlernte Orientierung
einer Person, kehre also bei negativem Zusammenhang die Meldung
um. Ein Nullabstand erhält die ursprüngliche Ausrichtung.

Vergleiche bei gleicher verfügbarer Liste den erstplatzierten
Beobachter, die gewichteten ersten zwei, die ersten drei mit
Mehrheit sowie eine Rückfrage nach der dritten Meldung genau bei
Widerspruch der ersten beiden. Die Rückfrage wird mit derselben
Sechs-Zellen-Schaltung ausgelöst wie beim künstlichen Test.
Sie muss dieselbe Ausgabe wie die ungekürzte Dreiermehrheit haben.
Kontrolle mit zufälliger, vor der Abfrage festgelegter Reihenfolge
und identischer Rückfrage. Aufwände sind angeforderte Urteile.
Dies ist ein nachträglich simulierter Dialog. Keine Person wurde
für dieses Experiment kontaktiert. Auch alle zehn Urteile zusammen
bieten keine Garantie für Unabhängigkeit oder Richtigkeit.
