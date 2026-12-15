# LR-0084 · Vorabplan für Bewegungsfolgen und Effekterwartung

Gilt nach der technischen Vorprobe und vor beiden Hauptserien. Der Host
`examples/action_loop.rs` bestimmt die einzelnen Parameter. Kein
Trainingsscore, keine Positionsänderung der Zellen und kein VM-Zugriff.

## Versuch

Eine Sitzung umfasst 5,12 s durchgehende neuronale Aktivität. Baseline
`loop` wechselt alle 1,28 s die freigegebene Achse des Körpers zwischen
X (A) und Y (B), mit zwei möglichen Vorzeichen je Achse. Nur autonome
Motorentladungen können ihn während der Sitzung bewegen. Kollisionen im
selben 500-µs-Takt unterdrücken beide Aktionen. Eine mechanische Sperre
von 4 ms schützt die Zeit bis zur normalen Rückmeldung. In jedem Takt
ohne Motorentladung bleibt der Antrieb inaktiv. Die Aktivität speist
über zufällige Synapsen auch die Motorzellen. Der sensorische Strom
entspricht den vier Vorzeichenkanälen der tatsächlichen Verschiebung.
Die Umwelt ist absichtlich einfach. Die Ausgänge sind physikalisch
verdrahtet, die Kopplung wird pro Umgebung zufällig permutiert. Im Inneren
liegt ein zufälliger Graph ohne vorgegebene Verbindung zur richtigen
sensorischen Gruppe vor. Auch bei erfolglosen Versuchen wird eine
neuronale Kopie der motorischen Entladung übertragen.

Serie eins kreuzt Netzseeds 84101–84106 mit Umgebung 8411–8413, Serie
zwei 84201–84206 mit 8421–8423. Die Umgebung bestimmt die Rezeptororte
und mechanische Verdrahtung unabhängig vom Netzseed. Alle Arme werden
innerhalb jeder Kombination vollständig gepaart. Jeder Absturz stoppt
die Auswertung, ein erfolgloser Abruf bleibt im Nenner. Technische
Vorprobe 84000 × 8400 ist ausgeschlossen.

| Arm | Änderung gegenüber loop |
| --- | --- |
| frozen | Keine Gewichtsänderung, intrinsische Adaptation weiter aktiv |
| blocked | Motor gesperrt, interne Kopie bleibt |
| quiet | Intrinsischer Antrieb null |
| late | Rückwirkung nach 9 statt 2 ms ab Motorentladung |
| mirror | Beide Vorzeichen pro Achse physisch getauscht |
| aa | Durchweg X, gleicher Zeitrahmen |
| brief | 16 alternierende Abschnitte von 320 ms statt vier langen Abschnitten |
| no_adapt | Keine dynamische Schwellenanhebung |
| yoked | Motor vom Körper getrennt, Körper extern genau wie in loop bewegt |
| foreign | Wie yoked, Vorzeichen je Abschnitt durchmischt, gleiche Zeiten und Dosen |
| passive | Wie yoked, Antrieb null |

Die Vergleiche erfassen den Gesamteffekt im geschlossenen System. Die
Exposition kann sich zwischen den Armen verändern. Für foreign prüfen wir
zusätzlich die Spikemenge insgesamt und der Motoren je Sitzung (jeweils
innerhalb ±10 % von loop). Keine Nachwahl der Fälle. Yoked muss trotz
fehlender motorischer Wirksamkeit exakt gleiche Spikes, Endgewichte und
Proben liefern, sonst technischer Fehler. Dass dieser Grenzfall untrennbar
ist, begrenzt jede Deutung als Unterscheidung eigener und fremder Wirkung.

## Primärtest der vorweggenommenen Wirkung

Vor dem ersten Abschnitt und nach jedem langen Abschnitt werden getrennte
Zustandskopien befragt. Auf jeder Kopie bleiben bereits verschickte
Impulse und intrinsische Aktivität erhalten. Gewichtslernen ist aus,
es gibt keine neuen Umweltantworten. Ein externer kurzer Prüfimpuls an
genau einen Motor wird 12, 28 oder 44 ms nach Kopie gegeben. Pro Versatz
wird die Menge der Spikes exakt 1,5 ms danach um gleichzeitige Spikes
ohne Prüfimpuls bereinigt. Diese Zeit folgt aus den beiden Laufzeiten
0,5 + 1 ms und liegt 0,5 ms vor normalem Rücklauf. Die Zuordnung gilt,
wenn der angefragte Motor zur Prüfzeit feuert, mindestens 4 der 16
sensorischen Zielzellen antworten und jede andere Gruppe strikt
übertroffen wird. Pro Aktion sind mindestens zwei der drei Versätze
erforderlich. Die 4er-Schwelle aus der Kettenstudie wird nach Sichtung
der technischen Vorprobe für beide Hauptserien fixiert.

* A muss zu Beginn fehlen und ab Abschluss des ersten A durchgehend bis
  zum Ende erinnert werden.
* B muss vor Beginn und nach dem ersten A fehlen und ab Abschluss des
  ersten B durchgehend bis zum Ende erinnert werden.
* Gemeinsam zählt eine Sitzung mit mindestens einem solchen A und B.
  Alle vier Erfolge werden zusätzlich als strengeres Maß ausgewiesen.
  Für brief gilt der Primärvergleich nicht. Nach Abschnitt eins und zwei
  sowie nach 2,56, 3,84 und 5,12 s wird deskriptiv gemessen, mit gleichem
  Zeit- und Achsenbudget nur zu 2,56 und 5,12 s.

Ein vorläufiger positiver Befund erfordert in **beiden** Serien mindestens
9/18 gemeinsame Sitzungen und einen gepaarten Vorsprung von mindestens
25 Prozentpunkten über frozen, foreign, late, blocked und aa. Die unteren
Grenzen der gekreuzten 95-%-Bootstrapintervalle müssen für jede dieser
Differenzen über null liegen (4.000 paarweise Resamples von Netzzeilen und
Umgebungsspalten pro Serie, `neural_scaling.fit_models.interval`).
Die kleinen Stichproben erlauben nur explorative Unsicherheitsschätzungen.

## Mechanismen und Sekundärmessungen

* Am Ende je Wurzel die 16 Zweige der eigenen Kopie 1 µs vor dem Impuls
  trennen oder als Kontrolle die des nächsten Motors. Nur gleichzeitige
  Eingangsspitzen derselben Wurzel sind ein fairer Vergleich. Bericht
  über alle Versätze einschließlich misslungener Auslösung. Für die
  Interpretation als Wirkung dieser Kopie soll der Anteil erfolgreich
  zugeordneter Aktionen bei der eigenen Unterbrechung gegenüber der
  Kontrollunterbrechung in beiden Serien um mindestens 25 Punkte sinken.
  In mirror wird zusätzlich gegen die frühere Verdrahtung bewertet.
* Im ungestörten Verlauf messen wir dasselbe 4er-Kriterium 1,5 ms nach
  jedem tatsächlich bewegenden Motorimpuls ohne Subtraktion. Fälle kurz
  vor Versuchsende mit unbeobachteter Antwort bleiben Misserfolge.
  Vorhersageanteile pro Phase, Wiederholung und Wechsel innerhalb einer
  Achsenphase, größte Folgenlänge, Inaktivität, Konflikte und tatsächliche
  Bewegungen bleiben getrennt von Lernerfolg. Vergleich der Motorzeiten
  zwischen loop und blocked prüft rückwirkende Einflüsse.
* Auf untrainierten Kopien von loop und no_adapt acht Wiederholungen
  desselben Reizes im Abstand 16 ms. Mittel der vier letzten Antworten
  gegen die ersten vier. Vom identischen Verlauf aus nach 16 ms gleicher
  Kanal oder nächster Kanal, zusätzlich gleicher Kanal nach 400 ms.
  Zählen der tatsächlich am Reizzeitpunkt feuernden adressierten Zellen
  je 16. Als kurzfristige Gewöhnung erwarten wir bei aktiver Anpassung
  einen stärkeren Rückgang, Wechselvorteil und Erholungsvorteil als ohne
  Anpassung, jeweils im Mittel beider Einzelserien. Kein Nachweis von
  Neugier, semantischer Neuheit oder dauerhafter Gedächtnisbildung.
