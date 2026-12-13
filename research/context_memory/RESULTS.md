# Gemeinsame Antwortauswahl am 12. Dezember 2026

**Der gemeinsame Leser verbessert die Wortüberlappung auf dem
bekannten GermanQuAD-Test. Auf dem erstmals ausgewerteten deutschen
MLQA-Test ist ein Vorteil nicht belegt.** Die gemeinsame Auswahl
tendiert zu längeren Zitaten. Dort verliert sie 150 exakte Treffer.
Für ausdrücklich gewünschte kurze Antworten gibt es einen getrennt
geprüften Modus.

## Hauptversuch

Der [vorab festgelegte Vergleich](PLAN.md) verwendet die deutsche
Frage und ihren deutschen Absatz aus [MLQA](https://aclanthology.org/2020.acl-main.653/).
Alle 4 517 Testfälle aus 4 053 Absätzen und 2 525 Artikeln gehen ein.
Nach Vereinheitlichung von Großschreibung und Leerraum ist keine
Frage und kein Absatz mit den verwendeten GermanQuAD-Fällen identisch.
Vorwissen des externen Encoders lässt sich so nicht ausschließen.
Testantworten waren an der Auswahl der Leser und Einstellungen
unbeteiligt. Alle Verfahren mussten immer eine Antwort liefern.

| Verfahren | Wort-F1 | Exakt | Wörtlich | Richtige Stelle | Wörter je Antwort |
|---|---:|---:|---:|---:|---:|
| Erster Leser | 45,71 | 24,95 | 20,21 | 19,48 | 5,04 |
| Zweiter Leser | 45,38 | 24,95 | 20,41 | 19,84 | 5,20 |
| Gemeinsam | 45,87 | 21,63 | 17,71 | 17,25 | 8,02 |

Der Unterschied zum ersten Leser beträgt **+0,16 Punkte Wort-F1**
mit einem 95-Prozent-Intervall von −0,76 bis +1,04. Von 2 414
geänderten Zitaten haben 951 mehr und 870 weniger Wortüberlappung.
Gegenüber dem zweiten Leser sind es +0,49 Punkte [−0,25 bis +1,24].
Bei exakter Übereinstimmung gewinnt die gemeinsame Auswahl 173
Antworten und verliert 323 gegenüber dem ersten Leser. Die
ergänzende Differenz beträgt −3,32 Prozentpunkte [−4,20 bis −2,35].

Das [Projektmaß](../passage_memory/measure.py) verwendet pro Frage
den besten Wert über die Referenzen. Wort-F1 ist das harmonische
Mittel von Präzision und Trefferquote der Wörter mit Vielfachheiten.
„Exakt“ vergleicht nach Kleinschreibung, Entfernen von ASCII-Satzzeichen
und den englischen Artikeln a, an und the sowie Vereinheitlichung von
Leerraum. „Wörtlich“ verlangt dieselbe Zeichenfolge, „richtige Stelle“
zusätzlich denselben Absatz und Startindex. Wortzahlen sind
normalisiert. Die ersten vier Spalten sind auf 0 bis 100 skaliert.
Jedes ausgegebene Zitat ist im gewählten Text enthalten.

Das [originale MLQA-Skript](https://github.com/facebookresearch/MLQA/blob/main/mlqa_evaluation_v1.py)
entfernt auch deutsche Artikel und Unicode-Satzzeichen. Damit ergeben
sich für den ersten Leser 46,81 F1 und 27,10 exakt, für den zweiten
46,31 und 26,37 sowie gemeinsam 46,95 und 23,38. Die Werte stammen
aus eigener Auswertung mit diesem Skript.

## Was zur Verbesserung beiträgt

Der erste Leser hat 389 189 trainierte Parameter, der neue 434 741,
jeweils ohne den festen [MiniLM-Encoder](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2).
Der zweite lernt in einem Lauf mit Startwert 8301 und zehn
Durchgängen über 10 541 [GermanQuAD-Fragen](https://aclanthology.org/2021.mrqa-1.4/).
Die neunte Epoche erreicht den höchsten Wort-F1 auf 977
Entwicklungsfragen. Auf diesen Fragen werden für die Abstimmung
auch die Temperatur 1,5, gleiche Anteile und das Zulassen neuer
Grenzkombinationen gewählt.

| Wort-F1 | Entwicklung | MLQA | GermanQuAD mit Absatz | GermanQuAD mit Suche |
|---|---:|---:|---:|---:|
| Erster Leser | 48,58 | 45,71 | 54,46 | 46,66 |
| Zweiter Leser | 50,65 | 45,38 | 57,51 | 49,03 |
| Abstimmung nur über erste Vorschläge | 50,31 | 43,41 | 54,75 | 47,07 |
| Abstimmung nur über zweite Vorschläge | 52,38 | 45,40 | 58,85 | 50,28 |
| Beide, nur vorhandene Intervalle | 54,24 | 45,85 | 60,61 | 51,82 |
| Beide, auch neue Grenzen | 54,27 | 45,87 | 60,59 | 51,82 |

Die beiden letzten Spalten betreffen dieselben **bereits bekannten**
2 204 Fragen aus 233 Artikeln mit zusammen 6 536 Referenzantworten.
Bei der [Suche](../document_memory/RESULTS.md) erhalten alle Leser
jeweils dieselbe gefundene Quelle. In 1 805 Fällen ist es der vorgesehene
Absatz. Die anderen 399 bleiben in der Wertung.

* Mit vorgegebenem Absatz gewinnt die gemeinsame Auswahl 6,13 Punkte
  [4,79 bis 7,55] gegenüber dem ersten und 3,08 [2,01 bis 4,14]
  gegenüber dem zweiten Leser. Exakte Treffer gegenüber dem ersten
  ändern sich von 37,21 auf 37,16 Prozent.
* Mit gesuchtem Absatz beträgt der Gewinn 5,16 [3,96 bis 6,49]
  bzw. 2,80 [1,80 bis 3,80] Punkte. Gegenüber dem ersten Leser
  verbessern sich 559 Antworten und 334 verschlechtern sich.
  Der Anteil exakter Treffer geht von 31,08 auf 30,99 Prozent.
* Neue Grenzen außerhalb der ursprünglichen Vorschläge gewinnen
  bei MLQA 67 Mal, bei GermanQuAD 44 bzw. 51 Mal. Ihr Beitrag zum
  mittleren F1 gegenüber der Auswahl aus vorhandenen Vorschlägen
  ist in allen drei Fällen kleiner als 0,03 Punkte. Den erkennbaren
  Gewinn bei GermanQuAD liefert bereits die gemeinsame Auswahl
  aus den beiden Vorschlagslisten.

Die Intervalle beruhen auf 2 000 gepaarten Ziehungen ganzer
Artikelschlüssel mit Zurücklegen, Startwert 8302. Sie behandeln
die Gewichte als fest. Nebenvergleiche sind deskriptiv. Es gibt
weder eine Wiederholung über mehrere Trainingsstarts noch eine
Korrektur für die Zahl dieser Vergleiche. Der zweite Leser ändert
mehrere Verarbeitungsschritte auf einmal. Der isolierte Beitrag von
Fensterkodierung, Abgleich und lokaler Verarbeitung bleibt offen.

## Zusatzversuch mit gewünschter Kürze

Die Referenzen im Hauptversuch haben im Mittel 3,14 Wörter. Bei
2 024 Fällen mit höchstens einem Referenzwort verschlechterte sich
der Wort-F1 von 40,6 auf 37,9. Daraufhin wurde der
[Zusatzversuch](BRIEF.md) festgelegt. Aus 398 GermanQuAD-Entwicklungsfragen
mit kurzen Referenzen ergab sich die beste von 27 Einstellungen
mit 55,60 Wort-F1. Bei Temperatur 1,5 hat jeder Vorschlag zusätzlich
das Gewicht 1/L für L Textpositionen. Die Positionsüberlappung und
die exakte Übereinstimmung der Grenzen zählen je zur Hälfte. Die
Kandidaten stammen direkt aus beiden Vorschlagslisten.

Die Prüfung nutzt erstmals die 512 deutschen MLQA-Entwicklungsfragen
aus 281 weiteren Artikeln. Diese Daten wurden für die Einstellung
des Kurzmodus nicht verwendet. Das Ergebnis ist eine ergänzende
Untersuchung nach Kenntnis der Hauptmessung.

| Ausgabe | Wort-F1 | Exakt | Wörter je Antwort | F1 bei 1–3 Referenzwörtern | F1 ab 4 |
|---|---:|---:|---:|---:|---:|
| Erster Leser | 41,32 | 22,66 | 5,37 | 40,21 | 45,07 |
| Zweiter Leser | 40,82 | 21,48 | 5,14 | 39,23 | 46,17 |
| Gemeinsam | 42,72 | 19,14 | 8,47 | 39,68 | 53,02 |
| Gemeinsam mit `--kurz` | 44,59 | 27,34 | 3,76 | 45,59 | 41,21 |

Die primäre Differenz gegenüber der gemeinsamen Standardausgabe
beträgt +1,86 Punkte [−0,99 bis +4,80]. Von 269 geänderten Zitaten
gewinnen 98 und verlieren 102 Wort-F1. Exakt stimmen 140 statt 98
Antworten. Die 57 Gewinne und 15 Verluste entsprechen +8,20
Prozentpunkten [5,11 bis 11,25]. Nach dem Originalskript ändern
sich F1 und exakte Treffer von 44,26 und 20,70 auf 46,36 und 29,88.

395 Fragen haben ein bis drei Referenzwörter, 117 längere Antworten.
Die Referenzlänge steht erst bei der Auswertung fest. Eine automatische
Umschaltung nach dieser Länge wäre beim Einsatz unmöglich. Wegen des
Rückgangs bei längeren Antworten bleibt `--kurz` optional.

## Vergleich mit einem lokalen Sprachmodell

Für die [48 früher festgelegten Fälle](../document_memory/COMPARISON.md)
wurden die gespeicherten Antworten von [Qwen2.5-Coder 7B](https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct)
erneut nach demselben Wortmaß ausgewertet. Modellkennung,
Einstellungen und der Hash jeder Eingabe wurden geprüft. Je Zeile
bekamen alle Verfahren denselben Absatz und dieselbe Frage.

| Quelle | Erster Leser | Zweiter Leser | Gemeinsam | Qwen | Gemeinsam minus Qwen |
|---|---:|---:|---:|---:|---:|
| Vorgegeben | 60,90 | 57,21 | 62,22 | 74,80 | −12,57 [−25,33 bis +0,20] |
| Gesucht | 55,70 | 51,02 | 56,97 | 67,96 | −11,00 [−23,15 bis +1,34] |

Beide Punktschätzungen liegen hinter Qwen. Bei gesuchter Quelle
enthalten die Absätze 28 der 48 Qwen-Ausgaben wörtlich. NERVA
übernimmt durch die Konstruktion alle 48 Zitate aus den Absätzen.
Das belegt die Herkunft und sagt wenig über die Richtigkeit aus.
Aus der kleinen Stichprobe folgt weder Gleichwertigkeit noch eine
Aussage über freies Schreiben, Planung oder allgemeine Intelligenz.

## Was Lean und die Kontrollen absichern

14 Sätze in `NERVA_Math/research/lean/Research/Model/ContextMemory.lean`
untersuchen den erwarteten Nutzen, das Weglassen von Vorschlägen
und die Rundung. Bei höchstens 64 Vorschlägen, normierter Gesamtmasse,
höchstens 1/8192 Gewichtsfehler je Vorschlag und Abrundung der
Ähnlichkeit in Schritten von 1/2048 beträgt der Nutzenverlust
höchstens **17/2048** bei gleicher Kandidatenmenge. Das ist eine
Schranke für den erwarteten Nutzen der Positionen. Sie erfasst
weder den gemessenen Wort-F1 noch das Vorwissen des Encoders oder
den Verlust durch Auswahl der stärksten 32 Vorschläge je Leser.

Die native Schaltung vergleicht die Potenziale mit einer ganzzahligen
Kontrollsumme. [Eine zweite Implementierung](vote.py) überprüft
Kandidaten, Stimmen und Sieger. Die Rundung verändert den Sieger der
gewählten Regel 13 Mal auf MLQA und je 3 Mal auf GermanQuAD. Der
größte beobachtete Nutzenverlust in diesen Vergleichen liegt unter
0,000208. Wiederholungen aus gespeicherten Eingängen bestätigten
65 010 Entscheidungen der Hauptreihe und 1 024 des Zusatzversuchs.

Bei der Kontrolle über den Dateileser erwies sich das automatische
Entfernen äußeren Leerraums als relevant. Von 412 betroffenen Fragen
änderte sich bei neun die gemeinsame Standardantwort. Nach Übernahme
der Originalzeichen stimmten 397 direkte Vergleiche im Hauptversuch
sowie je 44 im Zusatzversuch mit beiden Einstellungen in Antworten,
beiden Einzelvorschlägen und Fundstellen überein. Alle betroffenen
Fragen waren darin enthalten. Die Messungen selbst verwendeten von
Anfang an die Originalzeichen.

## Nachträgliche Frage zur Einigkeit beider Leser

Obwohl beide Leser dieselbe Stelle an erste Position setzen,
können andere Vorschläge einander durch ihre Überlappungen so
weit unterstützen, dass eine andere Stelle gewinnt. Wie oft
geschieht das und was wäre, wenn die gemeinsame erste Wahl
Vorrang hätte? Die [Gegenrechnung](agreement.py) verwendet exakt
dieselben Vorschläge. Übereinstimmung erfordert identische Positionen,
auch wenn ein Wort mehrfach vorkommt.

| Bedingung | Einig | Sieg garantiert | Andere Stelle gewählt | Wort-F1 mit Vorrang | Zusätzliche exakte Treffer |
|---|---:|---:|---:|---:|---:|
| MLQA, 4 517 Fragen | 1 828 | 168 | 263 | 46,36 | 63 |
| GermanQuAD mit Absatz, 2 204 Fragen | 837 | 29 | 117 | 60,63 | 31 |
| GermanQuAD mit Suche, 2 204 Fragen | 828 | 26 | 114 | 51,76 | 25 |
| 512 Zusatzfragen, normal | 205 | 15 | 30 | 43,24 | 9 |
| 512 Zusatzfragen, kurz | 205 | 56 | 23 | 45,14 | 2 |

Auf MLQA steigt der Anteil exakter Treffer von 21,63 auf 23,02
Prozent. 127 Antworten gewinnen und 90 verlieren Wort-F1. Bei der
GermanQuAD-Suche sind es 44 Gewinne und 48 Verluste. Hier gibt es
mehr exakte Treffer und einen geringfügig niedrigeren Wort-F1.
Diese Vergleiche entstanden nach Einsicht in die Ergebnisse. Für
einen unabhängigen Wirksamkeitsnachweis fehlen neue Prüftexte.
Die Option `--einig` bleibt experimentell und standardmäßig aus.

Sechs zusätzliche, separat geprüfte Lean-Sätze in
`NERVA_Math/research/validation/CheckContextAgreement.lean` leiten
eine hinreichende Bedingung her. Ein von einem Favoriten mit n
Positionen abweichender Kandidat kann höchstens den Anteil
2n/(2n+1) an Positionsüberlappung erreichen. Im normalen Modus
ist seine maximale Unterstützung pro Stimme dieses Favoriten
c = ⌊2048 · 2n/(2n+1)⌋. Im Kurzmodus steht 1024 anstelle von
2048 im Zähler. Bei m Stimmen für den Favoriten genügt

    m · c + (8192 − m) · 2048 < m · 2048.

Die linke Seite räumt dem Konkurrenten alle übrigen Stimmen
mit voller Stärke ein. Deshalb ist die Bedingung konservativ.
Im Kurzmodus genügen unabhängig von der Länge 5 462 Stimmen.
In keinem gemessenen Fall mit erfüllter Bedingung wich die
Abstimmung ab. Der Satz über den rechnerischen Sieg enthält
keine Aussage über die inhaltliche Richtigkeit.

[Wiederholung](REPRODUCE.md) · [Lokale Verwendung](README.md)
