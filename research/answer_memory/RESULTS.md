# Welche Rolle spielt die Erinnerung an frühere Wörter?

[Vorabplan](PLAN.md) · [Trainingswahl](TRAINING.md) ·
[Quellen](SOURCES.md) · [Sprachvergleich](COMPARISON.md)

## 1. Was gelernt wurde

Der [Leser](../binding_reader/README.md) liefert Ausschnitte.
Der neue Schreiber sieht nur Fragen und ein oder zwei Belege.
Er kann auf Wörter der Fragen zeigen, eines von 123 gelernten
Wörtern oder Satzzeichen ausgeben, einen Beleg unverändert
einsetzen oder enden. Die Aufgabe knüpft an die Umformulierung
von Fragen und Antworten zu Aussagen bei
[Demszky, Guu und Liang](https://arxiv.org/abs/1809.02922)
und an das Kombinieren von Zeigern und Wortausgabe bei
[See, Liu und Manning](https://aclanthology.org/P17-1099/) an.

Die ersten acht Schichten eines eingefrorenen
[GELECTRA-base](https://huggingface.co/deepset/gelectra-base/tree/bda804fa52cf5c8205159fb622a436291f88b38f)
liefern Wortmerkmale. Von jedem Beleg gehen bis zu 48 Unterwörter
in die Kodierung ein. Ausgegeben wird der ganze Block. Der
überwacht trainierte Schreiber hat 596 613 freie Parameter.
Aufmerksamkeit wirkt auf die Eingabe. Bei der Ausgabe setzt
die gelernte Auslese eine Adresse an die Spitze. Nur deren
NERVA-Zelle erhält einen auslösenden Impuls. Bei jedem folgenden
Schritt werden die Aktivitätsspur und die Erhöhung der Schwelle
aller Adressen erneut gelesen. Diese bleiben pro simuliertem
Zeitschritt zu 1/4 bzw. exp(−1/16) erhalten. Die Zeitnummer und
die noch ausstehenden Belege stehen separat zur Verfügung.

Die Idee langsamer Zustände über angepasste Schwellen ist
verwandt mit [Bellec et al.](https://arxiv.org/abs/1803.09574).
Die Architektur ist ein Hybrid. Beim Lernen werden frühere
Lehreraktionen analytisch in Spuren übersetzt. Die Messung
verwendet die tatsächlich gewählten früheren Aktionen und die
[Rust-Zellen](../examples/answer_write.rs). Je Schritt wird
der zurückgelesene Zustand mit der Rekursion abgeglichen.
Die korrekte nächste Adresse gelangt nie in ihre eigene Vorhersage.
Bei der Standardausgabe darf jeder Block genau einmal ausgelöst
werden. Ohne Endimpuls binnen 48 Schritten zählt der Satz als leer.
Die Sperre verhindert keine unabhängige Wiederholung desselben
Worts aus der Frage.

## 2. Natürliche Fragen

Aus [GermanRAG](https://huggingface.co/datasets/DiscoResearch/germanrag)
mit 3 362 Einträgen stammen 2 243 Fragen mit positiver Quelle.
Die 1 119 übrigen werden hier nicht als beantwortbar behandelt.
Von 1 890 Lernfragen in 317 Artikeln konnten 656 vollständig als
Adressfolgen dargestellt werden. Diese wurden zusammen mit
2 400 künstlichen Einzel- und 1 600 Doppelfragen trainiert.
165 Fragen aus 25 anderen Artikeln bestimmten die Epoche.
Alle 188 Fragen aus den 29 zurückgehaltenen Artikeln gingen
in die Prüfung ein. Sie gehörten zum Entwicklungsteil des
früheren Lesers. Der Hauptvergleich gibt deshalb den richtigen
GermanQuAD-Beleg vor. Viele Referenzsätze formulieren ihn um.
Die Auswahl genau darstellbarer Lernbeispiele schränkt die
Übertragbarkeit ein.

Wir verwenden einen satzweisen Zeichenvergleich nach
[Popović](https://aclanthology.org/W15-3049/) mit β = 2,
Unicode-Normalisierung NFC, ohne Leerraum, Großschreibung
beachtet und bis zu sechs Zeichen pro Gruppe. Bei kürzeren
Zeichenfolgen zählen die verfügbaren Ordnungen. Der zweite Wert
ist der F1-Wert der längsten gemeinsamen Wortfolge inklusive
Satzzeichen. Exakt bedeutet dieselben Wörter und Satzzeichen in
derselben Reihenfolge mit identischer Großschreibung.

| Vergleich | chrF von 100 | Geordnete Wörter, F1 von 100 | Exakt von 188 |
|---|---:|---:|---:|
| Beleg allein | 38,14 | 44,97 | 0 |
| Frage gefolgt vom Beleg | 73,93 | 58,93 | 0 |
| Nur kurze Spur trainiert, Start 11701 | 74,06 | 71,50 | 12 |
| Beide Spuren, Start 11701 | 76,31 | 74,15 | 11 |
| Beide, ohne Belegsperre | 75,83 | 74,07 | 11 |
| Beide, mit selbst gefundenem Beleg | 68,58 | 66,47 | 5 |
| Lokales Qwen2.5-Coder 7B, gegebener Beleg | 76,28 | 73,04 | 19 |

**Hauptvergleich.** Über dieselben drei Trainingsstarts hinweg
ergaben beide Spuren 75,86 gegenüber 73,55 chrF. Unterschiede
je Start +2,25, +3,15 und +1,52 Punkte. Über 2 000 gepaarte
Ziehungen ganzer Artikel lag der mittlere Gewinn bei +2,31
Punkten mit 95-Prozent-Intervall [+1,15, +3,79]. Die Unsicherheit
gilt für die Artikel bei diesen Starts. 107 Fragen verbesserten
sich im Mittel über die Starts, 59 verschlechterten sich und 22
blieben gleich.

**Direkter Eingriff.** Beim bereits mit beiden Spuren trainierten
Start 11701 ergaben nur die langsame Spur 45,67 chrF und die kurze
allein 0,65. Ohne beide entstand kein beendeter Satz. Der Verlust
eines beim Lernen vorhandenen Signals weicht erheblich von der
Verteilung im Unterricht ab. Der Vergleich mit eigener Schulung
der kurzen Variante ist die aussagekräftigere Kontrolle.

**Prüfung der Herkunft.** Mit Sperre endeten 187 Sätze und
enthielten den Beleg. In zehn Fällen änderte die Sperre mindestens
eine Entscheidung. Ohne Sperre enthielten 178 Sätze genau eine
Belegaktion. In 182 Fällen kam der Beleg wörtlich vor.
Der zuvor trainierte Leser wählte in 73 von 188 Fällen exakt den
vorgegebenen Ausschnitt. Bei Nutzung seines tatsächlichen Belegs
sank chrF um 7,73 Punkte [5,56, 11,11].

## 3. Ähnlicher Wortlaut genügt nicht

Bei gleichem vorgegebenen Material lag die chrF-Differenz
zwischen Start 11701 und Qwen bei +0,04 Punkten
[−1,63, +2,29]. Schon das bloße Aneinanderhängen von Frage
und Beleg erzielt einen hohen Wert. Die Modelle erhalten dieselben
Fakten. Nur das Vergleichsmodell benötigt eine natürlichsprachliche
Anweisung. Der eigene Schreiber hat eine besondere Architektur
für diese Aufgabe. Eine Gleichwertigkeit mit generativen Modellen
lässt sich aus diesem Wert nicht ableiten.

Bei 32 nach Prüfsumme ausgewählten Paaren wurde die Herkunft
während der Beurteilung verdeckt. Die Bewertung nahm der
ausführende Agent selbst vor. Sie ist subjektiv und kann durch
erkennbare Sprachmuster beeinflusst sein. Eine unabhängige
menschliche Beurteilung steht aus.

| Kriterium | Schreiber | Qwen |
|---|---:|---:|
| Verständlicher vollständiger Satz | 7 | 26 |
| Inhaltlich eindeutig passend | 22 | 28 |
| Inhaltlich unklar | 5 | 2 |
| Beide Kriterien erfüllt | 5 | 22 |

Bei den 1 190 deutschen XQuAD-Fragen mit selbst gewähltem
Ausschnitt endeten 1 169 Sätze mit dem Beleg. Der Ausschnitt
erreichte 62,16 F1 gegen die Kurzantworten. Es gibt hier
keine Satzreferenz. Bei der separaten Durchsicht von 24 Fällen
erschienen 19 Belege inhaltlich passend, acht Einordnungen
eindeutig richtig und fünf Sätze in allen drei Kriterien
überzeugend. Insbesondere fehlen Verben, werden Satzteile
wiederholt oder grammatische Rollen verwechselt.

Die [Bewertung](assessment.json) enthält ausschließlich die
Kennungen der beiden Prüfpakete und die in verdeckter Reihenfolge
vergebenen Urteile. Je Antwort steht zuerst Satzbildung, dann
inhaltliche Passung. 1 bedeutet erfüllt, 0 verfehlt und ? unklar.
XQuAD hat zusätzlich die Passung des Belegs zur Originalantwort.
Die Rollenauflösung prüft [review.py](review.py) über die
vollständige Prüfsumme des jeweiligen Pakets.

## 4. Zwei Werte zu einem Ereignis

Die 200 konstruierten Ereignisse verwenden andere Objekte, Namen
und Orte als die Lernbeispiele. Eine zweite Serie mit denselben
Ereignissen ändert Frageform und Verben. Die beiden Belege
stammen jeweils aus unterschiedlichen Absätzen. Die
[Quellensuche](sources.py) bewertet alle vier Frage-Absatz-Paare
und darf zweimal denselben Absatz wählen. Auf der vertrauten
Form waren beide Belege in 200 von 200 Fällen exakt richtig.
Bei ungewohnter Form gelang dies 198 Mal.

Mit vorgegebenen Belegen wurden in beiden Serien alle Werte
eingesetzt. Beim Wechsel der Fragenreihenfolge blieben alle
200 Sätze gleich. Nach Ersatz beider Werte änderten sich alle
200 Sätze und beide alten Werte verschwanden. Trotzdem ergab
die vorher festgelegte Wortwertung **null exakt richtige Sätze**.
Der Zeiger hatte im Satzinneren das großgeschriebene „Von“ aus
dem Frageanfang übernommen. Unter den je 48 gepaarten Fällen
traf Qwen 27 vertraute und vier ungewohnte Referenzen exakt.
Eine andere gültige Wortstellung kann ebenfalls als Abweichung
zählen.

Die [nachträgliche Schreibkorrektur](casing.py) liest die
Großschreibung von Wörtern im Satzinneren aus den Lernplänen.
Mindestens drei passende Beobachtungen und 90 Prozent Übereinstimmung
sind nötig. Belege bleiben unverändert. Damit stimmten bei
vorgegebenen Werten alle 200 Sätze jeder der vier Serien überein.
Bei natürlichen Fragen wurden 18 Schreibweisen auf Satzebene
verändert. Die Zahl exakt richtiger Sätze blieb bei elf,
chrF stieg auf 76,47. Die Korrektur beruht auf einer nach der
Fehleranalyse getroffenen Entscheidung. Die vier Serien teilen
Ereignisse und sind keine 800 unabhängigen Aufgaben.

Für die anschließende [Kopplung mit lokalem Gedächtnis](../capability_lab/RESULTS.md)
wurden weitere fiktive Orte, Objekte und Verben verwendet.

## 5. Wann auf den Entwurf verzichtet wird

Dieser Zusatz entstand nach einem Fehler beim Test eines
zweiseitigen PDF. Die einzige vorgelegte Seite behandelte eine
andere Einrichtung, der Leser übernahm dennoch einen Namen.
Der [Plan zur zweiten Kontrolle](FILTER.md) entstand,
nachdem die Wortprüfung allein auch die gleichartigen Quellen
der konstruierten Aufgabe nicht unterscheiden konnte.
Die Formprüfung schätzt allein, ob eine Antwort typischerweise
Ziffern enthält. Beide Prüfungen erfolgen nach der Auswahl. Sie
verändern die gespeicherten wissenschaftlichen Hauptwerte nicht.

| Bedingung | Offen | Wortprüfung | Belegform | Beide | Beide und hohe Leseschwelle |
|---|---:|---:|---:|---:|---:|
| 188 natürliche Fragen, Antworten | 188 | 124 | 172 | 113 | 12 |
| Davon vorgegebener Wortlaut | 73 | 43 | 69 | 41 | 7 |
| 400 konstruierte Doppelfragen, Antworten | 400 | 400 | 398 | 398 | 0 |
| 800 Einzelfragen nach Entzug ihres Belegs | 800 | 800 | 0 | 0 | 0 |
| XQuAD mit vier Quellen, Antworten | 1 190 | 671 | 1 126 | 646 | 51 |
| Davon wörtlicher Kurzbeleg | 396 | 263 | 364 | 248 | 28 |
| XQuAD mit drei verbleibenden Ablenkungen | 1 190 | 164 | 1 067 | 146 | 4 |

Bei den 398 akzeptierten Doppelfragen stimmten beide Belege.
Die beiden falschen Zuordnungen wurden abgelehnt. Gerade hier
ist die Trennung von Namen und Jahreszahlen besonders einfach.
Bei XQuAD werden 148 wörtlich richtige Treffer durch die
Kombination verworfen. Ein verbliebener Absatz kann ebenfalls
eine gültige Antwort enthalten. Der Test misst die Häufigkeit
von Antworten nach Entzug einer Quelle. Er bestimmt keine
allgemeine Irrtumswahrscheinlichkeit. Die Standardprüfung des
lokalen Programms verlangt beide Merkmale. Die zusätzliche
hohe Schwelle bleibt wegen des sehr geringen Anteils
beantworteter Fragen optional.

## Formale Reichweite

`Research.AnswerMemory` in NERVA_Math zeigt für einen isolierten
binären Impulsverlauf die Unvereinbarkeit zweier Aufgaben bei
einer einzigen exponentiellen Spur und zwei Schwellen. Ein
Lesefehler bis 1/32 ist zugelassen. Bei beliebiger älterer
Vorgeschichte soll das jüngste Ereignis erkennbar sein. Außerdem
soll ein isolierter Impuls nach acht leeren Schritten von Stille
unterscheidbar bleiben. Zwei Raten genügen im angegebenen Modell.
Die trainierte Sprachkomponente verwendet viele Adressen und
eine nichtlineare Auslese. Die Lean-Aussage beweist weder
eine bestimmte Ausgabequalität noch die Notwendigkeit dieser
Schaltung für jede Sprachaufgabe.
