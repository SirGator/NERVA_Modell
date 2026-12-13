# H218 · Die Motorik folgt beiden Befehlen und tippt nach Enter weiter

[Plan](H218.md) · [Nachrechnung](prediction_prefix.py) · [Tests](test_prediction_prefix.py) · [Kopplung](anticipation_build.py) · [Unterricht](anticipation_study.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/f277b25972758921cdd3f956ce6cf12a82b7270a/research/validation/CheckPredictionPrefix.lean)

**Mit Weiterleitung der Vorhersage wählte das Netz auf den
bekannten Bildern beide Tastenfolgen bis einschließlich Enter
korrekt. In beiden Fällen kam unmittelbar danach eine weitere
Taste.** Ohne Weiterleitung wich bereits die erste freie Wahl ab.

## Welche Folgen zählen

Wir starteten jeden Nachlauf beim selben eingefrorenen Lernstand
aus [H217](H217.md) bei Takt 30 768. Die vier Vorführungen je
Show-Auftrag aus [H211](H211-results.md) im Verlauf `clean`
hatten jeweils dieselben sechs Sensorbilder in derselben
Reihenfolge. Pro Bedingung zählen deshalb zwei verschiedene Folgen.
Sie gehörten bereits zum Unterricht.

Das leere Terminal erschien zweimal, zuerst als gesperrte Vorschau
und dann zur ersten freien Wahl. Erst nach einer passenden Wahl
folgten das nächste archivierte Bild und die Kopie der tatsächlich
gewählten Taste. Bei einer Abweichung oder Pause brachen wir ab.
Nach Enter prüften wir genau ein weiteres Fenster.

| Weiterleitung | Freie Wahl für `ls` | Freie Wahl für `pwd` | Richtig bis Enter | Danach still |
|---|---|---|---:|---:|
| Keine (`silent`) | k | n | 0/2 | nicht erreicht |
| Streng (`exact`) | l s Enter t | p w d Enter Enter | 2/2 | 0/2 |
| Tolerant (`tolerant`) | l s Enter t | p w d Enter Enter | 2/2 | 0/2 |

Die beiden Schwellen aus [H216](H216-results.md) ergaben hier
identische Vorhersagen. Bei gleicher Bild- und Tastengeschichte
stimmten die Kernankünfte an allen 29 Motorzellen in jedem Takt
überein. Bei der ersten freien Wahl erhielt die Zielzelle für
l bzw. p mit Weiterleitung acht zusätzliche Eingänge und feuerte
je fünfmal. Ohne Weiterleitung blieben beide Zielzellen stumm.

## Warum die Auslese nach Enter eine Taste meldete

Die optische Messung erkannte die Wirkung von Enter. Gleichzeitig
blieben die Vorhersage der nächsten Taste und die ursprünglichen
lokalen Ausgänge stumm. Wir prüften für alle 32 Takte des
Folgefensters, dass kein Impuls über die acht Kontakte ankam.
Die Motorzellen erhielten weiterhin Eingänge aus dem Kern.

Wir rechneten die externe Tastenwahl aus den Einzelimpulsen nach.
In beiden Fällen lagen die besten zwei Zellen bei der Impulszahl
und beim Zeitpunkt des ersten Impulses gleichauf. Damit entschied
die höhere Zahl der Kernankünfte.

| Nach | Erste zwei Plätze | Impulse je Zelle | Erster Takt ab null | Kernankünfte |
|---|---|---:|---:|---:|
| `ls` und Enter | t vor x | 12 | 0 | 879 zu 873 |
| `pwd` und Enter | Enter vor y | 6 | 0 | 616 zu 603 |

Das Ausbleiben einer Vorhersage genügte hier also nicht für eine
Pause. Der Einfluss früherer Impulse und der eigenen Enter-Kopie
bleibt offen. Die abgetrennte Kontrolle erreichte dieses Fenster
nie. Der Nachlauf verwendete weder neue Formulierungen noch einen
laufenden Gast. Er belegt keine selbst erzeugte Terminalausgabe.

## Wie weit die Nachrechnung reicht

Lean zeigt unter zwei Voraussetzungen, wie lange eine solche
Nachrechnung mit dem geschlossenen Verlauf übereinstimmt. Das
Netz muss deterministisch vom gleichen Zustand starten. Die
Umgebung muss bis zur betrachteten Wahl dieselben Bilder liefern,
solange die vorherigen Handlungen passen. Dann stimmt auch die
erste abweichende Wahl selbst noch mit derjenigen des geschlossenen
Versuchs überein. Bereits im nächsten Fenster können sich die
Wahlen trotz gleicher Eigenkopie unterscheiden. Der Beweis enthält
ein Gegenbeispiel. Die tatsächliche Bildgleichheit im Gast wird
separat in [H217](H217-results.md) geprüft.

## Wiederholung

Ab `research/` mit den privaten H211-Aufnahmen, den geprüften
H217-Programmen und `course.nvm`. Für die Ausgabe einen freien
Dateinamen in `setup-H218` wählen.

```sh
python -B -m unittest intrinsic.test_prediction_prefix
systemd-run --user --wait --collect --pipe --working-directory="$PWD" \
  -p MemoryMax=8G -p MemorySwapMax=0 -p Nice=15 --setenv=OPENBLAS_NUM_THREADS=1 \
  "$(command -v python)" -B -m intrinsic.prediction_prefix \
  "$INTR/H217" "$INTR/setup-H218/results.json"
```

SHA-256 der Auswertung
`9c3706a737c04c292958f2483a884623e5a2f1956b3b964c7e1c8a02c4229362`.
