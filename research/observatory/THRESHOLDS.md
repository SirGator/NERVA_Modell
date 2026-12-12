# Wie erkennt man eine Schwelle beim Lernen?

Eine kleine Zahl großer Messabstände kann einen Sprung vortäuschen.
Umgekehrt kann eine kurze Phase hoher Leistung vollständig zwischen
zwei Messpunkte fallen. Eine Trefferzahl bezieht sich hier immer auf
festgelegte Aufgaben, eine Motorbelegung und einen Prüfzeitpunkt.

## Beobachtung aus den beiden Forschungsreihen

Im [Schriftvergleich](TYPE.md) lieferte die größere Darstellung in
sechs statt zwei Sensorkanälen verschiedene Raten für die beiden
Zielzeichen. Es gelang in beiden Größen kein vollständiger Auftrag.
Daraus lässt sich weder ein Mindestumfang des Netzes noch eine
prinzipielle Unfähigkeit zum Zeichenlernen ableiten.

In [Echo E8g](../echo/E8g-results.md) fand der explorative Nachlauf
einen kurzen Abschnitt, in dem alle 24 bisherigen Anzeigen richtig
beantwortet wurden. [E9a](../echo/E9a-results.md) prüfte diesen Zeitpunkt
vorab festgelegt mit weiteren Buchstaben und 12 unterschiedlichen
Buchstabenpaaren. Nach dem fünften aufgefüllten Einzelzeichen lagen je
nach Reihenfolge neun oder zehn Vorführungen vor. Spät wurde nach 24
Vorführungen geprüft, davon zwölf aufgefüllte Einzelzeichen.

| Unmittelbare Blindprobe in E9a | Früh | Spät |
|---|---:|---:|
| Bisherige Anzeigen | 24/24 | 19/24 |
| Neue Einzelzeichen, auch neben Leerzeichen | 10/12 | 12/12 |
| Neue doppelte Zeichen wie bb | 3/4 | 0/4 |
| Neue gemischte Paare wie be | 10/12 | 0/12 |
| Alle neuen Anzeigen | 23/28 | 12/28 |

Diese Werte stimmen in den beiden Gastaufnahmen bei beiden Reihenfolgen
überein. Die vier Verläufe teilen sich Vorgeschichten. Sie sind keine
vier unabhängigen Wiederholungen. Die Prüfung verwendet eingefrorene
Kopien ohne Lehrer, die Fortsetzung den Stand vor der Prüfung.
Die sehr unterschiedliche Art der beiden Versuche schließt eine
gemeinsame Trefferstatistik mit TYPE aus. Die Kontrollwerte sind in
den privaten Filmordnern zu E9a unter Blind.json angegeben. Der
[Auswerter](../echo/mixed_score.py) behandelt die späteren freien
Phasen getrennt.

Die zwölf späten Treffer bei neuen Anzeigen stammen ausschließlich
von Einzelzeichen. Bei gleichem Kriterium liegt ein konkreter Verlust
von elf Treffern vor. Eine dauerhafte Schwelle für mindestens 23 von 28
ab dem ersten erfolgreichen Zeitpunkt widerspricht damit der späteren
Messung. Auch früh war die Anforderung von 28 aus 28 nicht erfüllt.
Das sagt nichts über eine mögliche spätere Erholung aus.

## Formale Grenzen

[CheckLearningThreshold.lean](https://github.com/SirGator/NERVA_Math/blob/5fcb9723bec549c46aa29d1059850c2d28f85b93/research/validation/CheckLearningThreshold.lean)
beweist die folgenden Aussagen über ganzzahlige Trefferzahlen. Die
Messwerte der VM sind empirische Eingaben zur Interpretation.

* Bei monotoner Leistung erzwingen gleiche Trefferzahlen an den
  Endpunkten einen konstanten Wert dazwischen. Die Menge der richtigen
  Aufgaben kann sich trotzdem ändern. Ohne Monotonie vertragen sich
  die gleichen Messungen mit einer einzelnen Spitze an jeder ausgelassenen
  Stelle.
* **Rechenbeispiel mit hypothetischen Werten.** Auf dem [E9b-Raster](../echo/E9b.md)
  von 0, 256, 1 024, 4 096 und 16 384 zusätzlichen Zellen seien die
  Trefferzahlen 0, 0, 28, 28 und 28. Eine einzige Stufe an jeder der 768
  Stellen zwischen 257 und 1 024 passt dazu. Ebenso passt eine Zunahme
  um je einen Treffer ab Zelle 257 bis 284. Beide Kurven sind monoton.
  Bei 257 Zellen macht die zweite Kurve genau einen Treffer, jede
  solche Stufe dagegen null oder 28. Der Zusatzpunkt trennt diese
  konkreten Erklärungen. Andere Kurven bleiben möglich.
* Wächst die Leistung über w Schritte um mehr als w mal c, muss
  mindestens ein Schritt mehr als c Treffer hinzugewinnen. Dafür
  ist keine Monotonie nötig. Die genaue Position folgt daraus nicht.
* Ein bestandenes Kriterium und ein späteres Scheitern schließen
  eine einzige dauerhafte Schwelle auf dieser Achse aus. Eine
  Intervallhalbierung auf der Suche nach einem Grenzwert ist nur
  unter einer eigenen Annahme über das Bestehen ab dieser Grenze
  gerechtfertigt.

## Folgerungen für die Versuchsplanung

Für eine mögliche Größenwirkung dieselben Anzeigen und denselben
Zeitpunkt vergleichen. Neben Gesamtwerten die Wechsel je Aufgabe
festhalten. Geteilte Starts als Paare auswerten. Zeigt sich ein
Anstieg, weitere Größen innerhalb der Lücke festlegen und mit neuen
Verdrahtungen und bisher ungesehenen Anzeigen bestätigen. Für die
Lerndauer gesondert prüfen, ob eine Verbesserung die nächste Vorführung
und eine freie Phase übersteht. Zusätzliche Übung, mehr Zellen und ein
größeres Zeichen verändern jeweils andere Teile des Versuchs. Eine
allgemeine Intelligenzschwelle ist damit bislang nicht belegt.
