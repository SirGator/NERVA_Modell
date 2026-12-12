# H150 · Nur in der gemischten Gruppe kippt die Wahl durch das erste Bild

[Plan](H150.md) · [Berechnung](context_origin.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/e3b1d36b040d66b5a871b941f6d961adf289a97e/research/validation/CheckFirstObservation.lean) · [Gastversuch](H149-results.md)

Die Reihenfolge der Vorführungen bestimmte bei gemischten Beispielen
die gesamte Reaktionsfolge. Rechnen wir aus dem gelernten Zustand
allein den Beitrag der Erregung im allerersten Bild heraus, ergeben
beide Reihenfolgen dieselben 20 ersten freien Entscheidungen.
Bei passenden oder verkehrten Vorführungen bleibt jede dieser
Entscheidungen erhalten.

| Beobachtung | Folge | Andere erste Taste oder Pause bei Abzug des ersten Beitrags | Bei durchweg langsamer Leitung |
|---|---|---:|---:|
| Passend | ABBA | 0/20 | 10/20 |
| Passend | BAAB | 0/20 | 10/20 |
| Verkehrt | ABBA | 0/20 | 6/20 |
| Verkehrt | BAAB | 0/20 | 6/20 |
| Gemischt | ABBA | 7/20 | 10/20 |
| Gemischt | BAAB | 11/20 | 6/20 |

Die Spalten vergleichen jeweils mit dem unveränderten Nachlauf.
Von 120 Wahlen änderten sich 18 bzw. 48. Keine Taste wurde
zum Gast gesendet. Die Ausgangszustände aus dem Unterricht
blieben einschließlich aller früheren motorischen Wirkungen
erhalten. Wir ersetzen bei der Ablesung nur den direkten
Erregungsbeitrag zu den lokalen Summen. Die ursprüngliche
Helligkeit des Bilds und sein Beitrag zur Bildanzahl bleiben
erhalten. Der Versuch beantwortet damit eine engere Frage
als eine Wiederholung der gesamten Entwicklung ohne erstes Bild.

## Warum der Anfang genügt

Die Tabelle zeigt die vier Vorzeichenwechsel der vorab ausgewählten
24 Ablesungen von B und W im Bild mit sichtbarer Vorlage. Ausschließlich
die gemischte Gruppe ist betroffen. Die Einheit ist die ganzzahlige
Summe aus der [lokalen Regel](H148.md).

| Folge | Sichtbarer Auftrag | Zelle | Ursprünglich | Nach Abzug |
|---|---|---|---:|---:|
| ABBA | Stille | B | −624376008 | 24258096 |
| ABBA | Stille | W | −678863592 | 16775352 |
| BAAB | Wiederholen | B | −427298220 | 213425712 |
| BAAB | Wiederholen | W | −529036884 | 142887096 |

Das erste Bild beginnt mit einem Übergang vom alten H135-Desktop
zur ersten Unterrichtsaufgabe. In der gemischten Folge ABBA ist
die Erregungssumme bei A abzüglich der Summe bei B für die Zelle B
gleich 94. Davon entfallen 82 auf das erste Bild und 12 auf die
übrige Folge. Bei BAAB sind es −81 und 12, insgesamt −69.
Für W ergeben sich 88 und 8 bzw. −85 und 8. Die übrigen
Erfahrungen heben den anfänglichen Unterschied hier nicht auf.

In allen drei Bedingungen stimmen die Summen nach dem Abzug
über beide Reihenfolgen überein. Der Beweis in Lean zeigt den
exakten abzuziehenden Term und wann sich dadurch die Wahl
zwischen den beiden Abklingzeiten ändert. Eine andere Abklingzeit
garantiert noch keine andere Motorwahl.

## Welche Paare bleiben erhalten?

Nach Abzug des ersten Beitrags tippen beide gemischten Zweige
bei B und W auf dem vertrauten Bildschirm unter beiden Aufträgen.
K und X trennen die Aufträge weiterhin passend. Bei H erscheint
intern als erste freie Wahl H beim Wiederholen und die Rücktaste
bei Stille. Auch für die neuen langen Paare wird sowohl beim
Wiederholungsauftrag als auch bei Stille die jeweilige Taste W
oder X gewählt. Bei den kurzen Texten ist es zweimal W bzw.
zweimal Stille für X. Kein neues Paar gelingt.

Ohne Ausdruck der neuen Kontakte reagiert der Motor bei jeder
Vorlage in beiden Aufgaben gleich. Bei H wählt er immer die
Rücktaste. Die leeren Kontrollen bleiben still. Das erklärt,
warum eine neue Verzögerung allein das Problem des passenden
Einsatzes einer Taste in [H145](H145-results.md) offenließ.

Die Originalrechnung reproduzierte alle 360 Entscheidungen der
120 Dreierfolgen einschließlich der motorischen Ströme und
Impulse. Die direkte Subtraktion und eine zweite Akkumulation
aller 96 Bilder stimmten für alle 29 Zellen in jedem Fenster
überein. [Reproduktion](H149-reproduction.md)
