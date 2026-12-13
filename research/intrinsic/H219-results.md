# H219 · Die Zelle reagierte auf die erste passende Ausgabe und verfehlte alle vier Pausen

[Plan](H219.md) · [Nachrechnung](sensory_quiet.py) · [Tests](test_sensory_quiet.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/e18ded50f8b5b2007740653a67582398302a9a8f/research/validation/CheckSensoryQuiet.lean)

**Bei allen zwölf ersten passenden Ergebnisbildern feuerte die
zusätzliche Zelle. In keinem dieser Fälle blieb das nächste Bild
sensorisch ruhig.** Die vier tatsächlich ruhigen Übergänge
fielen mit vier Pausen zusammen. Die Zelle blieb bei allen vier
stumm. Auch die zeitgleiche Kontrolle lieferte dieselben Antworten
wie der Versuch mit dem vorherigen Bild.

Wir werteten die 192 freien Fenster der 24 aufgezeichneten
[H217-Prüfungen](H217.md) nachträglich aus. Die Zelle gab keinen
Impuls an die Motorik weiter. Jede beobachtete Taste und jedes
Folgebild stammen aus dem damaligen Gastversuch.

## Was die Zelle lernen konnte

Sensorische Ruhe bedeutet, dass beim Übergang zum nächsten Bild
kein lokales 3 × 3-Änderungsmuster aktiv wurde. Kleine Änderungen
können unter der Schwelle bleiben. Eine Pause bezeichnet dagegen
ein Fenster ohne eigene Tastenausgabe. Beide Größen lassen sich
getrennt messen.

Aus den 48 Bildern des passiven Unterrichts entstanden 47
Übergänge, davon zwölf mit sensorischer Ruhe. Wie in
[H216](H216-results.md) zählte jedes 8 × 8-Muster pro Bild
höchstens einmal, unabhängig vom Ort. Das erste Bild hatte
keinen Vorgänger. Die Folge lief über die Grenzen zwischen den
Vorführungen hinweg weiter. Die Zelle erhielt weder Tasten
noch Hinweise auf eine fertige Aufgabe oder eine erwünschte Pause.

Nach zwei Beobachtungen galt ein Muster als vertraut. Folgte
ihm zweimal sensorische Ruhe, wirkte es erregend. Die übrigen
vertrauten Muster wirkten hemmend. Beide Zähler sättigten bei
zwei. Von 24 078 vertrauten Mustern hatten 23 634 die Bestätigung
für Ruhe erreicht. Beide Ausleseregeln verlangten mindestens
einen erregenden Eingang. Die strenge Regel erlaubte keine
Hemmung, die tolerante höchstens acht hemmende Eingänge.

## Wann die Zelle feuerte

Eine passende Einsendung erforderte beim ersten Enter den
richtigen Befehl und die sichtbare Referenzzeile. Das Fenster
mit der Enter-Wahl zählt noch zur Eingabe. Im nächsten Fenster
war das Ergebnis erstmals für das Netz sichtbar. Spätere
Anschläge konnten eine zunächst passende Eingabe wieder verändern.

Die drei Bedingungen bezeichnen die Motoranbindung der damaligen
H217-Vorhersage. Die Spalten unterscheiden die beiden nachträglich
geprüften Toleranzen der neuen Zelle. Alle Brüche zählen Fenster
mit einer Antwort der Zelle unter den jeweiligen Beobachtungen.

| H217-Bedingung | Zeitpunkt | Streng | Tolerant |
|---|---|---:|---:|
| Ohne Weiterleitung | Ohne passende Einsendung | 4/64 | 6/64 |
| Exakte Vorhersage | Bis einschließlich Enter | 0/14 | 0/14 |
| Exakte Vorhersage | Erstes Ergebnisbild | 4/4 | 4/4 |
| Exakte Vorhersage | Später | 6/14 | 6/14 |
| Exakte Vorhersage | Ohne passende Einsendung | 4/32 | 6/32 |
| Tolerante Vorhersage | Bis einschließlich Enter | 0/28 | 0/28 |
| Tolerante Vorhersage | Erstes Ergebnisbild | 8/8 | 8/8 |
| Tolerante Vorhersage | Später | 8/28 | 10/28 |

Zusammen ergaben sich **0/42 bis einschließlich der passenden
Einsendung und 12/12 beim ersten Ergebnisbild**. Die Trennung
gilt nur für die Versuche, in denen eine passende Einsendung
bereits gelang. In den übrigen Versuchen reagierte die strenge
Zelle in 8 von 96 Fenstern, die tolerante in 12 von 96. Eine
Hemmung der Motorik hätte dort auch weitere Eingabeversuche
treffen können. Nach dem ersten Ergebnisbild feuerte die Zelle
in 14 von 42 beziehungsweise 16 von 42 weiteren Fenstern.

## Konnte die Zelle das nächste Bild vorhersagen?

Wir verglichen jedes Eingabebild mit der Aufnahme nach der
tatsächlich ausgeführten Wahl. Die Wahl selbst kann das Bild
verändern. Auch für das letzte freie Fenster jedes Versuchs
lag eine solche Aufnahme vor.

| Auslese | Antworten in 192 Fenstern | Davon gefolgt von Ruhe | Erkannte ruhige Übergänge | Antworten bei eigener Pause |
|---|---:|---:|---:|---:|
| Streng | 34 | 0/34 | 0/4 | 0/4 |
| Tolerant | 40 | 0/40 | 0/4 | 0/4 |

Die vier Pausen lagen jeweils später im Verlauf nach einer
passenden Ausgabe. In allen vier Fenstern trafen 21 773 erregende
und zwölf hemmende Eingänge ein. Damit war die Hemmung für
beide Regeln zu hoch. Gemessen an der Frage, ob das nächste
Bild sensorisch ruhig bleibt, waren sämtliche ausgelösten
Vorhersagen Fehlalarme.

## Was die Kontrollen zeigen

In der Zeitkontrolle verbanden wir die Ruhebeobachtung mit
dem zweiten statt dem ersten Bild des jeweiligen Übergangs.
Die Zahlen erregender und hemmender Eingänge stimmten auf
allen 117 verschiedenen Prüfbildern überein. Damit lässt sich
hier kein Vorteil der zeitlich vorauseilenden Zuordnung belegen.

Wir verschoben außerdem die 47 Ruhebeobachtungen zyklisch gegen
die Eingangsfolge. **Sechs der 46 anderen Verschiebungen**
ergaben für beide Toleranzen dieselben Zählsummen in jeder
Bedingung und Phase. Das waren die Verschiebungen um 5, 11,
17, 23, 29 und 46 Stellen. Gleiche Summen garantieren keine
identischen Einzelantworten. Die Verschiebungen verwenden
dieselben wiederholten Bilder und sind voneinander abhängig.
Aus dem Verhältnis lässt sich keine unabhängige Treffer- oder
Irrtumswahrscheinlichkeit ableiten.

## Grenze der Regel und nächster Versuch

Lean zeigt, dass Bilder mit derselben Menge vertrauter Merkmale
dieselbe Antwort erhalten. Auch eine Teilmenge eines auslösenden
Bildes genügt, solange eine Erregung erhalten bleibt. Gibt es
in beiden Bildern eine Erregung, kann eine gemeinsame Toleranz
das gewünschte Bild nur bei strikt weniger Hemmungen auswählen.

Nach zwei Bestätigungen bleibt der einzelne Kontakt auch bei
beliebig vielen späteren Widersprüchen erregend. Ein bisher
unbekanntes Merkmal kann dagegen später erstmals hemmend wirken.
Diese Grenze der Lernregel erklärt, warum eine wiederholt
bestätigte falsche Zuordnung schwer zu korrigieren sein kann.
Sie weist keine bestimmte Ursache der gemessenen Antworten nach.

In H220 prüfen wir deshalb, welche Folgen ein zeitlich begrenzter
hemmender Impuls für die eigenen Anschläge hat. Entscheidend
ist dabei auch, ob erwünschte Eingaben ausbleiben. Aus H219
folgt weder ein Verständnis der Terminalausgabe noch die
Fähigkeit, nach einem richtigen Ergebnis selbstständig zu warten.

## Wiederholung

Ab `research/` mit dem privaten Unterricht von H217, den
zugehörigen H211-Bildern und den geprüften H217-Aufnahmen.
Für die Ergebnisdatei einen neuen Pfad in `setup-H219` verwenden.

```sh
python -B -m unittest intrinsic.test_sensory_quiet
python -B -m intrinsic.sensory_quiet "$INTR/H217" "$INTR/setup-H219/results.json"
```

SHA-256 der Auswertung
`082f8fc4f00ad8aab62c9416a9df9899641c6dbb913563e0b81a49156726dc3c`.
