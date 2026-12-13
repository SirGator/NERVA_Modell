# Regionaler Abruf · erster Versuchsplan

Auf [EFR-01](../regionalization/RESULTS.md) folgt eine Aufgabe mit
zeitlicher Abhängigkeit. Die erste Welle trägt zwei Werte. Ein
späterer Hinweis wählt einen der beiden aus. Die Auslese sieht
ausschließlich die letzte Welle. Ein Erfolg auf vertauschten
Werten erfordert bei fester linearer Auslese eine Wechselwirkung.
Die Reize sind künstlich. Die Frage ist, ob der unüberwachte Umbau
bei vorgegebenem Kontaktbudget diese Wechselwirkung unterstützt.

## Festlegung vor dem Versuch

* Acht gepaarte Starts 27031 bis 27038. 1.024, 4.096 und 16.384
  Zellen mit jeweils zwölf Eingängen, identische Startkanten und
  identische Zuordnung zu den Sensoren innerhalb eines Starts und
  einer Größe. A fest, B lokaler Umbau, D regulierter Umbau nach
  EFR-01. Das Netz erfährt in 16 Entwicklungsblöcken je 64
  Einzelreize ohne Paar-, Frage-, Antwort- oder Gebietsinformation.
  Erst anschließend wird die Verdrahtung eingefroren.
* Eine Sinnesfläche mit 128 Kanälen. Jede Zelle greift auf genau
  einen Kanal zu. Zehn Zeichen mit je zwölf getrennten Kanälen
  werden zufällig verteilt. Die Umwelt verwendet für die beiden
  Positionen je vier Zeichen und für die Hinweise zwei weitere.
  Eine Darbietung verwendet neun zufällige Kanäle des jeweiligen
  Zeichens. In der Entwicklung kommt ein Störimpuls hinzu.
  Die wiederkehrenden Eigenschaften sind in der Umwelt vorgegeben.
* Eine Aufgabe beginnt mit zwei gleichzeitig sichtbaren Zeichen.
  Danach folgt ein Schritt ohne äußeren Reiz. Jede Zelle reagiert
  beim Erreichen ihrer aktuellen Schwelle. Beim letzten Schritt
  trifft der Hinweis ein. In der integrierenden Variante liefert
  ein örtlicher Sinnesimpuls die Schwelle minus eins zusätzlich zu
  den eingehenden Impulsen. In der Koinzidenzvariante wird der
  rekurrente Beitrag unterhalb der Schwelle begrenzt. Dort muss
  die Zelle sowohl einen örtlichen Impuls als auch mindestens
  einen rekurrenten Impuls erhalten. Alle Zellen teilen dieselbe
  Regel. Die Koinzidenzvariante ist der Hauptversuch.
* Jede Wiederholung enthält alle 32 Fälle aus vier mal vier
  Werten und beiden Hinweisen. Für jedes Zeichen ist das
  Impulsmuster innerhalb einer Wiederholung fest. Die letzte
  Sinneseingabe ist für jeden Hinweis über alle Vorgeschichten
  exakt identisch. Bei gleichem Wertepaar ist auch die gesamte
  Vorgeschichte für die beiden Hinweise identisch.
* Für jeden Start werden zwei disjunkte ungeordnete Paare durch
  Zufall gewählt. Die vier geordneten Varianten dieser Paare
  erscheinen nie im Unterricht der Hauptauslese. Jede Antwort
  kommt gleich oft vor. 32 Unterrichtswiederholungen, 16 neue
  Testwiederholungen. Die vier Ausgänge lernen ihre lokalen
  Gewichte durch gleichzeitige Eingangs- und vorgeführte
  Ausgangsimpulse. Ohne Rückwirkung auf den Graphen.
  Bei Höchstgleichstand ist die Ausgabe falsch. Eine zweite
  Auslese mit allen Paarungen trennt die Schwierigkeit neuer
  Kombinationen von neuer sensorischer Darstellung.
* Bei einem zurückgehaltenen Paar (a,b) zählen jeweils vier Fälle
  zusammen. Beide Hinweise nach (a,b) und beide nach (b,a) müssen
  stimmen. Einzelquote und vollständige Vierergruppen berichten.
  Auf diesem Teilbestand kann eine rein additive Verrechnung von
  Vorgeschichte und Hinweis mit anschließendem Maximum höchstens
  drei der vier lösen. Das ist eine Grenze für die Logits vor der
  Entscheidung. Eine nichtlineare externe Auslese wird dafür
  ausgeschlossen.

## Was leistet die Verbindung zwischen Gruppen?

Die Gruppierung entsteht ausschließlich durch Leiden auf den
Endkanten wie in EFR-01. Keine Auswahl nach Treffern. Wir ersetzen
für einen Kontakt die Impulsfolge durch diejenige aus der passenden
Gegenprobe mit vertauschten Werten. Die gesamte Impulszahl dieses
Kontakts bleibt exakt erhalten. Die Gruppe selbst bleibt aktiv.

Je Ziel gleich viele interne und gruppenübergreifende Eingänge
ziehen. Anzahl ist das Minimum beider Anzahlen. Vier unabhängige
Ziehungen mit denselben Kontakten für beide Zeitpunkte. Bei einem
frühen Eingriff die Zwischenantwort und dann die letzte Welle neu
berechnen. Bei einem späten Eingriff nur die letzte Welle ändern.
Die Auslese für alle Eingriffe einfrieren.

* Früh ist der Vorteil der internen Übertragung die Trefferquote
  nach äußerem Tausch abzüglich der Quote nach innerem Tausch.
* Spät ist der Vorteil der äußeren Übertragung die Quote nach
  innerem Tausch abzüglich der Quote nach äußerem Tausch.
* Hauptmaß ist der kleinere der beiden Vorteile je Netz auf neuen
  Paaren. Hauptvergleich B minus A. Größen je Start gleich gewichten.
  4.000 Ziehungen ganzer Starts und zweiseitiger Vorzeichenwechsel
  bei symmetrischer Nullverteilung. Beide Richtungen separat ausweisen.
  Ein positives Ergebnis beweist keine autonome Aufgabenteilung.
* Gegenproben mit vertauschten Gruppennamen je Zelle, mit Tausch
  innerhalb desselben Sensors und durch vollständiges Vertauschen
  der Vorgeschichte. Messen, wie viele übertragene Impulse sich
  tatsächlich ändern. Eine Gruppe ohne veränderliche Aktivität
  liefert keine Information über eine besondere Verarbeitung.
  A, B und D auch ohne stillen Zwischenschritt und mit zusätzlichen
  Schritten prüfen. Alle Folgeauswertungen sind beschreibend.
