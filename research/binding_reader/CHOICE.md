# Wenn eine Quelle verschwindet

**Eine große Lücke zum zweiten Platz kann gerade dann entstehen,
wenn der benötigte Absatz verschwindet.** Auf 4 517 deutschen
MLQA-Fragen löste der Entzug in 330 Fällen erstmals eine Antwort
aus. Eine kurze Hemmung nach einer früheren Ablehnung unterdrückte
alle 330. Bei Entzug eines ablenkenden Textes blockierte derselbe
Mechanismus aber auch neu mögliche exakte Antworten auf 242 Fragen.

Die folgenden Messungen untersuchen das Zusammenspiel aus
Quellenauswahl, konkurrierenden Signalen und einem kurzfristigen
Zustand. Die Frage bleibt während eines Vergleichs unverändert.
Eine Antwort ist ein Zitat aus einer Seite. Eine richtige Quelle
kann ein falsches Zitat liefern.

## 1. Vier Texte zur Auswahl

Der [vorab festgelegte Vergleich](SELECTIVE.md) zeigt der Reihe
nach die vorgesehene Quelle und drei Ablenkungen in einer von der
Rolle unabhängigen Reihenfolge. Die Quellenbewertung ist der größte
Vorsprung eines Zitats vor der leeren Alternative in einem Fenster.
Jeder Absatz wird unabhängig verarbeitet. Bei Gleichstand entscheidet
die kleinere Textprüfsumme. Wird eine Quelle entfernt, bleiben alle
anderen Zahlen gleich.

Auf 753 eigens ausgesonderten Dreiergruppen aus
[GermanDPR](https://huggingface.co/datasets/deepset/germandpr) wurde
die Schwelle für den höchsten Quellenwert festgelegt. Eine
Antwort erfordert ein **striktes** Überschreiten. Das lässt auf
der Einstellungsmenge 37 von 753 Fällen zu. Die Daten stammen aus
dem Trainingsteil von GermanDPR mit Deutschfragen aus der
GermanQuAD-Entwicklungsmenge. Fragen des GermanDPR-Tests und
der tatsächlichen GermanQuAD-Lernmenge wurden ausgeschlossen.
Eine Kalibrierung kann sich bei einem Wechsel der Daten verschieben.
Diese Frage untersuchen auch
[Kamath, Jia und Liang](https://aclanthology.org/2020.acl-main.503/).

| Aufgaben | n | Richtige Wahl ohne Schwelle | Geantwortet | Davon richtige Quelle | Antwort nach Quellenentzug |
| --- | ---: | ---: | ---: | ---: | ---: |
| GermanDPR, Frage im Lernen | 895 | 559 | 136 | 86 | 55 |
| GermanDPR, Frage in Entwicklung | 130 | 78 | 17 | 12 | 7 |
| XQuAD | 1 190 | 965 | 94 | 83 | 15 |
| MLQA, Folgeprüfung | 4 517 | 2 663 | 181 | 122 | 62 |

**Die GermanDPR-Testfragen sind hier alle wiedererkannt.** Nach
Vereinheitlichung von Großschreibung und Leerraum kommen sie in
der Lern- oder Entwicklungsmenge des Lesers vor. XQuAD und MLQA
erhalten jeweils die drei nach BM25 höchstbewerteten anderen
Absätze ihrer deutschen Prüfmenge. Die Auswahl der Ablenkungen
benutzt keinerlei Antworttext.

Unter den Ablenkungen befand sich noch in 60 XQuAD- und 225
MLQA-Fällen mindestens eine wörtliche Referenz. Auch eine andere
Formulierung kann die Frage beantworten. Die Spalte rechts misst
Antworten nach Entzug der **vorgesehenen Quelle**. Die Aufgabe
unterscheidet sich von eigens auf Unbeantwortbarkeit geprüften
Fragen wie in [SQuAD 2.0](https://aclanthology.org/P18-2124/).

## 2. Kann der Abstand zum Konkurrenten die Schwelle ersetzen?

Nach den ersten Daten aus GermanDPR und XQuAD wurde der
[Zusatzversuch](COMPETITION.md) für MLQA festgelegt. Die Schwelle
für den Abstand A − B der beiden besten Werte ließ auf denselben
753 Dreiergruppen ebenfalls 37 Antworten zu. Mit der Einheit
S = 2⁴² sind die exakten Grenzen 55 767 990 932 731 für A und
33 336 876 199 106 für A − B. Die Freigabe wurde weder auf
MLQA noch auf den XQuAD-Ergebnissen nachgestellt.

| MLQA, alle 4 517 Fragen | Absoluter Wert | Abstand |
| --- | ---: | ---: |
| Geantwortet bei vorhandener Quelle | 181 | 264 |
| Geantwortet aus richtiger Quelle | 122 | 249 |
| Exaktes Zitat aus richtiger Quelle nach Normalisierung | 67 | 111 |
| Geantwortet bei entfernter Quelle | 62 | 347 |
| Davon ohne wörtliche Referenz in allen drei Ablenkungen | 55 | 326 |
| Erstmals geantwortet nach Entzug | 0 | 330 |

Der Anteil aller Fragen mit freigegebener richtiger Quelle
steigt um 2,81 Prozentpunkte, 95-Prozent-Intervall [1,97, 3,66].
Für exakte Antworten aus der richtigen Quelle sind es 0,97
[0,43, 1,55]. Bei entfernter Quelle steigt die Antwortquote
um 6,31 [5,47, 7,16]. Die Intervalle stammen aus gepaarten
Ziehungen ganzer Artikel wie im [Hauptplan](PLAN.md).
Auf XQuAD lässt der Abstand 231 Antworten zu, alle aus der
richtigen Quelle, 110 exakt. Bei Entzug bleiben 167 Antworten,
davon 160 neu. Auf GermanDPR liegen die entsprechenden
Quellenzahlen bei 30 von 30 und 31 nach Entzug, alle 31 neu.
Diese beiden Nachrechnungen sind explorativ.

Seien p der Wert der entfernten Quelle, a ≥ b die höchsten
verbleibenden Werte und k die Abstandsschwelle. Genau dann
kommt eine neue Antwort zustande, wenn **a − b > k** gilt und
p im abgeschlossenen Intervall **[a − k, a + k]** lag.
[Lean](../../../NERVA_Math/research/lean/Research/Model/BindingReader.lean)
beweist die Äquivalenz. Die Auswertung hat sie auch für jede
Gruppe geprüft. Eine Regel, die jeden Gleichstand an der Spitze
einer Vierergruppe ablehnt und die Ablehnung nach jedem Entzug
beibehält, müsste jede geordnete Dreiergruppe ablehnen. Zu jeder
solchen Gruppe lässt sich der höchste Wert ein zweites Mal
hinzufügen. Dieser Grenzfall setzt frei wählbare Quellenwerte voraus.

## 3. Gedächtnis einer früheren Ablehnung

Im [Folgeversuch](HISTORY.md) entfernen wir jeden der vier Texte
einzeln. Die übrigen Werte bleiben identisch. Nur zwei Bits gehen
in die [NERVA-Zelle](../examples/binding_gate.rs) ein. Eine zuvor
abgelehnte Antwort erzeugt eine Hemmung von −1. Eine aktuell
freigegebene Antwort erzeugt +1,5. Bei einer Membranschwelle von
eins und Zeitkonstante 16 ms entscheidet der tatsächliche zweite
Impuls. Pro Paar startet eine neue Zelle. Die Simulation erhält
keinen Hinweis darauf, welche Quelle entfernt wurde.

| Vorgeschichte | Antwort bei entfernter Quelle (4 517) | Davon neu | Antwort bei entfernter Ablenkung (13 551) | Davon richtige Quelle | Exakt und richtige Quelle |
| --- | ---: | ---: | ---: | ---: | ---: |
| Frische Zelle | 347 | 330 | 1 407 | 1 351 | 575 |
| Gleiche Frage, 4 ms | 17 | 0 | 777 | 747 | 333 |
| Gleiche Frage, 16 ms | 347 | 330 | 1 407 | 1 351 | 575 |
| Verschobene Vorgeschichte, 4 ms | 21 | 20 | 59 | 57 | 22 |

Die verschobene Kontrolle übernimmt die frühere Entscheidung
der nächsten Frage in der zyklisch sortierten Reihenfolge. Auch
damit wird häufig geschwiegen, gleichzeitig brechen die richtigen
Antworten ein. Bei der passenden Vorgeschichte verschwinden nach
vier Millisekunden sowohl die 330 neuen Antworten nach Entzug
als auch alle 242 neu möglichen exakten Antworten mit richtiger
Quelle bei entfernter Ablenkung. Die übrigen 17 Antworten bei
entfernter Quelle waren schon vorher zugelassen.

Der Wechsel der Zellantwort liegt bei diesem Eingang zwischen
11 090 und 11 091 simulierten Mikrosekunden. Beide Seiten der
Grenze sind in Rust getestet. [Vier weitere formale Aussagen](../../../NERVA_Math/research/investigations/BindingReader.md)
beschreiben die Trennung am zweiten Zeitpunkt, die notwendige
Unterscheidbarkeit der Zustände und das zulässige Fehlerbudget.
Die Zeitentwicklung in Gleitkommarechnung wird separat gemessen.

Die Hemmung ist **kurzfristiges Gedächtnis**. Eine Veränderung
der Lernbereitschaft wie im [Metaplastizitätsversuch](../plastic_memory/README.md)
findet hier nicht statt. Ohne Kenntnis dessen, was sich geändert
hat, kann dieser eine Zustand nützliche neue Belege und riskante
Freigaben nicht auseinanderhalten. Die beiden experimentellen
Eingriffe bleiben außerhalb des lokalen Standardlesers.
