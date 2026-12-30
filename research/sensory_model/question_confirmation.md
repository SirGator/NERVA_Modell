# Beide Regeln bleiben in der Hälfte der Fälle abrufbar

NERVA erhält bei **216 von 432 Fällen** die erste Regel und
lernt die zweite dazu. Dazu begrenzen wir an jeder Quellzelle,
wie viel Gewicht sie auf die Verbindungen zur Auswahl und zur
Vorhersage verteilen kann. Verteilen wir die gleiche erlaubte
Summe stattdessen auf die Zielzellen, gelingt **kein gemeinsamer
Fall**. Der Vorteil hängt stark von der Bildansicht und der
Dauer des Weiterlernens ab.

[Vorab festgelegter Plan][plan] · [Versuch](question_confirmation.py) ·
[Archiv](results/question-confirmation.jsonl.xz) · [Fallmasken](results/question-confirmation-estimates.json.gz) ·
[Unabhängige Prüfung](audit_question_confirmation.py)

![Gemeinsamer Erfolg nach Start und Bildansicht](../sensory_organization/figures/question-confirmation.svg)

## Was zum Erfolg gehört

Je zwei Netze pro Start lernen beide Bedeutungen. Sie sehen
96 Übungen mit w und g, danach 192 Übungen mit u und f bei
vertauschter Bedeutung. Eine Übung zeigt nach der Frage nur ein
Zeichen. Bei der Prüfung wechseln die Reihenfolge der beiden
Zeichen und die Bedeutung der Frage. In jeder der drei neuen
Ansichten prüfen wir sechs Paare aus i, m, c und x.

Ein vollständiger Fall verlangt alle acht Entscheidungen zum
Paar sowie die 16 Einzelprüfungen, in denen eine Position leer
ist. Beim gemeinsamen Erfolg muss derselbe Fall für w und g vor
dem Weiterlernen und für beide Fragepaare im selben späteren
Stand gelingen. Vor der ersten Übung mit u und f gelingen mit
der gewählten Quellgrenze **0 von 432** für diese neue Regel.

| Kriterium für die Quellgrenze nach 192 neuen Übungen | Vorgabe | Beobachtung |
|---|---:|---:|
| Gemeinsam richtig | mindestens 216 von 432 | 216 |
| Vorsprung vor der passenden Zielgrenze | mindestens 10 Prozentpunkte | 50 |
| Starts mit Vorsprung | mindestens 18 von 24 | 24 |
| Neue Regel für sich | mindestens 90 % | 417 von 432 oder 96,53 % |

Alle vier Kriterien sind erfüllt. Beim ersten wird die Grenze
genau erreicht. Der Vorsprung beträgt sechs Fälle auf den Starts
31310, 31314, 31315, 31316, 31319, 31320, 31321, 31322, 31324,
31325, 31326 und 31329. Auf den übrigen zwölf Starts beträgt er
zwölf Fälle. Im Hauptvergleich gibt es keine Verluste gegenüber
der passenden Zielgrenze. Mehrere Fälle pro Start teilen
Eingaben, Gewichte und Einzelprüfungen.

## Gleiches Bild, andere Begrenzung

Die Tabelle zeigt Fallzahlen von 432. Die Spalten **beide**
verlangen jeweils den Anfangserfolg. **Übertragung** zählt von
216 Fällen die richtige innere Auswahl bei h, r und y über
dieselben drei Bedingungen. Für diese Zeichen wurde keine
Zielbewegung geübt.

| Variante | Erste anfangs | Beide nach 96 | Erste nach 192 | Zweite nach 192 | Beide nach 192 | Übertragung |
|---|---:|---:|---:|---:|---:|---:|
| Ursprüngliche Zielgrenze | 420 | 208 | 0 | 417 | 0 | 0 |
| Nur Schwellen geändert | 420 | **405** | 0 | 273 | 0 | 0 |
| Nur Summe erhöht | 420 | 0 | 0 | 0 | 0 | 0 |
| Zielgrenze mit höherer Summe und neuen Schwellen | 420 | 0 | 0 | 0 | 0 | 0 |
| Große Quellgrenze ohne Schwellenwechsel | 214 | 152 | 201 | 417 | 145 | 69 |
| Große Quellgrenze mit neuen Schwellen | 420 | 330 | 216 | 417 | **216** | **108** |
| Kleine Quellgrenze mit eigenen Schwellen | 258 | 82 | 144 | 267 | 88 | 45 |

Die beiden Hauptbedingungen haben 12.288 lernende Kontakte,
eine erlaubte Gewichtssumme von 166,4 für die beiden Fragewege,
eine Auswahlschwelle von 1,025 und Vorhersageschwellen von 0,21
bis 0,45. Die ursprüngliche Summe beträgt 66,4.
[Alle einzelnen Einstellungen](QUESTION_PLAN.md) wurden vor
der Messung festgelegt.

Mit der großen Zielgrenze scheitert am Ende sogar die zweite
Regel allein. Damit belegt der Vergleich keine allgemeine
Überlegenheit der Quellgrenze bei gleicher Beherrschung der
neuen Aufgabe. Besonders aufschlussreich ist die ursprüngliche
Zielgrenze. Dort gelingt die neue Regel am Ende ebenfalls 417 Mal,
während die erste vollständig ausfällt. Bei kürzerer Übung liegt
die kleine Zielgrenze mit geänderten Schwellen sogar vorn.

## Wo das Weiterlernen eingreift

Mit der gewählten Quellgrenze bleiben von den 330 frühen
gemeinsamen Erfolgen 177 erhalten. 153 gehen verloren, 39
kommen hinzu. In der Ansicht `zoom2` fällt die erste Regel
vollständig aus. Die [Aufschlüsselung der Impulse](question_signals.py)
betrachtet dazu die 576 Folgen mit zwei Zeichen je Frage und
Ansicht nach dem Weiterlernen.

| Ansicht und Frage | Richtige innere Auswahl | Anderes Zeichen | Leeres Muster | Weitere Muster |
|---|---:|---:|---:|---:|
| zoom2, g | 39 | 441 | 39 | 57 |
| bold, w | 432 | 48 | 0 | 96 |
| Jede der zehn übrigen Kombinationen | 576 | 0 | 0 | 0 |

Beim g in `zoom2` feuert in 432 von 576 Folgen die
Differenzzelle für die entgegengesetzte Position bei 7.351 µs.
In 408 dieser 432 Folgen erscheint bei 7.901 µs genau das andere
Zeichen. Das grenzt die Störung auf einen Zeitpunkt vor der
Motorantwort ein. Die Beobachtung allein klärt noch nicht, ob
ein Eingriff in die Vorhersage beide Regeln zurückbringen kann.

## Räumliche Gegenproben

| Fragebilder der zweiten Phase | Gemeinsame Fälle mit Zielgrenze | Mit Quellgrenze | Übertragung mit Quellgrenze / 216 |
|---|---:|---:|---:|
| Wieder w und g | 0 | 0 | 0 |
| u und f unverändert | 0 | 216 | 108 |
| u und f zufällig umgeordnet | 0 | 324 | 163 |
| u und f mit getrennten Übungseingängen | 0 | 414 | 214 |

Die unveränderten Bilder teilen in der Übung 36 der 62
Adressen der ersten Fragegruppe mit der zweiten. An den übrigen
26 Quellen bleiben bei der Quellgrenze nach der zweiten Phase
sämtliche ausgehenden Gewichte in beiden Regionen gleich. Bei
der passenden Zielgrenze unterscheiden sich 47.622 Werte vom
ersten Stand. Eine unveränderte Verbindung garantiert für sich
keinen Abruf.

Die getrennte Umordnung kennt die aktiven Adressen der
Übungsbilder. Sie dient als Kontrolle für die Wirkung der
Überlappung. Das normale Modell erhält keinen solchen Eingriff.
Die [nächste Prüfung](RANK_PLAN.md) verwendet wieder dieselben
unveränderten Bilder und vertauscht auch die Zuordnung von u
und f.

Die [Abrufprobe auf Kopien](question_access.md) prüft, welche
Altfälle nach einer einmaligen Begrenzung ohne weiteren
Übungsreiz wieder gelingen.

## Reproduktion

Die unabhängige Rechnung prüft 624 Netze, 765.648 Folgen,
167.533.469 Impulse, 108.856.992 Gewichtsänderungen und
23.003.136 gespeicherte Gewichte. Beim zweiten Netz von Start
31331 trifft die Zelle 201 nach 96 Übungen in zwei
Kontrollbedingungen exakt die Schwelle. Die Rekonstruktion
berücksichtigt die Rundung jedes Kontakts und der
Membranspannung. Eine Näherung in doppelter Genauigkeit lag an
dieser Stelle knapp darunter. Alle archivierten Impulse blieben
unverändert.

~~~sh
cd research
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/question-confirmation
python3 -B -m sensory_model.question_confirmation "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_question_confirmation "$p.jsonl.xz" "$p-estimates.json.gz"
python3 -B -m sensory_model.question_signals "$p.jsonl.xz"
python3 -B -m sensory_organization.question_confirmation_figure
~~~

[plan]: https://github.com/SirGator/NERVA_Modell/blob/e103d3d272c8daf6236fce927c9d05783c40b204/research/sensory_model/QUESTION_PLAN.md
