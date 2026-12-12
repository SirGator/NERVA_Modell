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

## E9b nach der Messung

Die folgende ergänzende Auswertung vergleicht dieselben 28 neuen
Anzeigen einzeln. Sie verwendet die [Versuchsanordnung](../echo/E9b.md)
mit festem visuellen Eingang und zusätzlicher Verarbeitung. Die Zählung
von 0 bis 16 384 betrifft nur die zusätzlichen Zellen. Die Basis hat
1 156 Zellen. Die Tabelle gibt das Minimum und Maximum über alle
Verläufe je Bedingung an. Jedes Ergebnis ist eine Trefferzahl aus 28.

| Zusätzliche Zellen | Früh | Spät | Früh mit 512 freien Schritten | Spät mit 512 freien Schritten |
|---:|---:|---:|---:|---:|
| 0 | 23 | 12 | 24 | 13–14 |
| 256 | 23–24 | 11–15 | 24–26 | 12–18 |
| 1 024 | 22–26 | 12–16 | 23–26 | 12–16 |
| 4 096 | 23–25 | 14–17 | 23–25 | 14–20 |
| 16 384 | 19–25 | 14–17 | 19–27 | 15–17 |

Zwei Gäste und zwei Startreihenfolgen ergeben vier Verläufe in der
Nullgruppe. Mit drei Verdrahtungen sind es je zwölf für jede weitere
Größe. In jedem der 52 Vergleiche sank die Zahl der richtigen Antworten
von früh nach spät. Das galt sowohl unmittelbar als auch bei getrenntem
Vergleich nach 32, 128 und 512 freien Fenstern. Die vier Zeitpunkte
teilen denselben Ausgangsstand. Zusätzliche freie Schritte sind eine
Abzweigung vom erreichten Lernstand. Sie ersetzen keine Unterrichtsphase.

### Ein gemessener Gleichstand mit veränderten Antworten

Beim Übergang von 4 096 auf 16 384 Extrazellen vergleichen wir jeweils
denselben Gast, dieselbe Reihenfolge und dieselbe Verdrahtungsnummer
bei der späten Probe unmittelbar nach dem Unterricht. Alle zwölf
Gesamtzahlen pro Paar blieben gleich. Acht der zwölf Antwortmuster
änderten sich trotzdem. Von jeweils 336 Antworten gingen 24 richtige
verloren und 24 wurden neu richtig. Von den Einzelzeichen gelangen
zuvor 144 von 144 und danach 128. Bei den Zweierkombinationen stieg
die Zahl von 40 auf 56 der 192 Antworten. Beides ergibt 184 Treffer.
Dieser Vergleich beschreibt die gesamte Entwicklung der beiden Netze.
Da jedes Netz selbst handelte, können sich die eigenen Erfahrungen
schon während der Übung unterschieden haben.

Für die größte Schaltung mit Verdrahtung 91 ist der unmittelbare Test
in beiden Gästen gefilmt. Dort gelangen 19 von 28 früh sowie 15 von
28 spät. Die übrigen Größen, Verdrahtungen und freien Fortsetzungen
sind Nachläufe. Der größte Einzelwert von 27 bei Verdrahtung 92 nach
512 freien Fenstern ist eine nachträgliche Beobachtung. Kein Verlauf
erreichte 28. Die Daten stützen weder einen einheitlichen Vorteil von
mehr Übung noch eine feste Schwelle für die Zellzahl.

### Lokale Untersuchung

Der [Generator](threshold_view.py) lässt zuerst den
[Prüfer von Echo](../echo/field_compare.py) die Messdaten, Tasten,
Bildwirkungen und Speicherstände abgleichen. Darunter sind 728
Entscheidungen aus den beiden Gastaufnahmen, einschließlich 448
Blindentscheidungen. Die Prüfung umfasst 29 120 Blindentscheidungen
über alle Schaltungen, auch für frühere Kontrollphasen und alte Anzeigen.
Die Ansicht wertet ausschließlich die 28 neuen Anzeigen pro Probe aus.
Ab research mit dem privaten Ordner 09 und einer neuen Zieldatei ausführen.

```bash
python3 -m observatory.threshold_view "$ARCHIV/09" "$AUSGABE/Lernkurve.html"
```

Die lokale Seite bietet beide Gäste und Startreihenfolgen sowie alle
drei Verdrahtungen und vier Zeitpunkte an. Der Zusatz `#gleichstand`
wählt den Vergleich der beiden größten Schaltungen bei der späten Probe
aus. Die Zeile ohne zusätzliche Zellen ist bei allen Verdrahtungen
dieselbe Kontrolle. Die Ansicht zeigt die gepaarten Antworten und die
Änderungen für jede Anzeige. Der Export mit den Messdaten bleibt privat.
