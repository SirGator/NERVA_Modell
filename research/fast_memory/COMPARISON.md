# Zusätzlicher Textvergleich nach der ersten Messung

Der Testwert des synaptischen Speichers war vor dieser Kontrolle
bekannt. Vor dem ersten Transformer-Lauf werden hier Modell, Budget
und Auswertung festgehalten. Ein Testlauf mit den Ergebnissen des
Transformers als Auswahlkriterium ist nicht vorgesehen.

Die Referenz ist ein kleiner kausaler Transformer mit vier Schichten,
vier Aufmerksamkeitsköpfen, 128 Merkmalen, Vorwärtsbreite 512 und
gelernten Positionsvektoren. Ein Trainingsblock umfasst 64 Bytes.
Der in [nanoGPT](https://github.com/karpathy/nanoGPT/blob/master/config/train_shakespeare_char.py)
dokumentierte Zeichenversuch dient als Anregung. Unsere Dimensionen,
der Ausgaberaum aus allen 256 Bytes und die vollständige Auswertung
sind eigenständig. Kein vortrainiertes Wissen. Dies ist ein Vergleich
zweier Mechanismen auf einem kleinen Datensatz.

Die Aufteilung aus M3 bleibt identisch. Jede Trainingsposition wird
je Epoche einmal Ziel. Die Reihenfolge der 64er-Blöcke wird zufällig
gemischt. Der erste Eingang ist ein eigenes Startsymbol. Jeder weitere
Eingang ist das vorangehende echte Byte. Der letzte Block ist rechts
aufgefüllt, aufgefüllte Ziele tragen keinen Verlust bei. Startwert 741,
Dropout 0,1. AdamW mit Betas 0,9 und 0,95, Gewichtsverfall 0,1,
Gradientennorm höchstens 1, 32 Blöcke je Schritt. Lineares Ansteigen
auf 0,001 über 100 Schritte, danach Kosinusabfall bis 0,0001 in
insgesamt acht Epochen. Messpunkte nach einer und nach acht Epochen.
Training und Auswertung verwenden die CPU.

Jede Position des Tests erhält einen frischen gleitenden Kontext,
einmal mit maximal zehn und einmal mit maximal 64 Vorgängern.
Bei leerer Vorgeschichte steht nur das Startsymbol zur Verfügung.
Jeder Schritt hat dasselbe Zielbyte wie in M3. Die Testgewichte sind
eingefroren. Wir messen die vollständige Folge, den Anteil richtiger
erster Vorschläge und dieselben zehn Abschnitte. Hauptvergleich ist
der Transformer nach acht Epochen mit seinem vollen Kontext gegen
den Speicher aus M3. Der Einzeldurchlauf und der kürzere Kontext
grenzen Datenbudget und Gedächtnislänge ein. Es gibt keine Gleichsetzung
von Parameterzahl, Speicherverbrauch, Rechenaufwand oder Vortraining.

## Nachträgliche Kontrolle des Modellumfangs

Beide bisherigen Testwerte sind bekannt. Der Kontextbaum mit seinen
2 897 057 Knoten und 3 745 672 Folgezählern beansprucht deutlich mehr
Speicher als die 867 456 Parameter der Vergleichsschaltung. Ich prüfe
einmalig, was bei einer Obergrenze von 3 469 824 Bytes für den
gelernten Zustand nach dem Training erhalten bleibt. Das Verfahren
wählt die kleinste ganzzahlige Mindesthäufigkeit, bei der alle
mindestens so häufigen Kontexte samt Verweisen, Folgezählern und
allen Parametern der Glättung in das Budget passen. Dabei zählt die
Kapazität der Vektoren samt Verwaltungsstruktur. Die Auswahl erfolgt
allein auf den Trainingszählern vor dem Öffnen der Testdatei.
Alle übrigen Einstellungen bleiben gleich. Weil jeder kürzere
Suffix mindestens ebenso häufig ist, bleiben sämtliche Eltern
behaltener Knoten erhalten. Das Budget betrifft weder den
vorherigen Trainingsbaum noch die Laufzeitbibliothek, die temporäre
NERVA-Schaltung oder den Prozessspeicher. Die Testdaten gelten bei
dieser Zusatzanalyse als bekannt.

## Messwerte

| Verfahren | Epochen | Vorgänger | Bit pro Byte | Erste Wahl /111 540 |
|---|---:|---:|---:|---:|
| Transformer | 1 | 10 | 3,0048 | 42 644 |
| Transformer | 1 | 64 | 3,0685 | 42 190 |
| Transformer | 8 | 10 | 2,3669 | 56 930 |
| Transformer | 8 | 64 | 2,3564 | 57 381 |
| Gelernte Mischung, alle Kontexte | 1 | 10 | 2,2988 | 61 946 |
| Gelernte Mischung, mindestens 27 Vorkommen | 1 | 10 | 2,4841 | 54 296 |
| [Umkehrbarer Index](INDEX.md), alle Kontexte | 1 | 10 | 2,2988 | 61 946 |

Gegenüber dem Transformer nach acht Durchläufen mit 64 Byte Kontext
sinkt der mittlere Fehler des vollständigen Speichers um 0,0576 Bit
pro Byte. Bei der ersten Wahl sind es 55,54 gegenüber 51,44 Prozent.
Der Vorteil ist über den Text ungleich verteilt. In den ersten sieben
Abschnitten liegt der vollständige Speicher vorn. In den letzten drei
ist sein Fehler um 0,0351, 0,1632 und 0,1783 Bit pro Byte höher.

Für den ursprünglichen Baum wurden 102 939 976 Bytes belegt und
134 268 488 Bytes reserviert. Bei der festgelegten Budgetgrenze
blieben ab 27 Beobachtungen pro Kontext 30 861 Knoten, 226 154
Folgezähler und 3 381 840 Bytes übrig. Diese Variante verliert gegen
den Transformer. Die unabhängige Python-Auswertung bestätigt die
gewählte Grenze und die sechs Verlustwerte der verkleinerten Variante.

Die spätere Indexvariante erhält alle Häufigkeiten. Sie speichert
dazu den gesamten Trainingstext in umkehrbarer Form. Der Vergleich
mit 3 469 824 Bytes an Transformer-Gewichten betrifft lediglich die
Größe gespeicherter Zustände. Er sagt nichts über Gleichwertigkeit
der Repräsentationen, über die Laufzeit oder über die Kosten beim
Training aus. Die Zähler werden im Versuchsprogramm verwaltet.
Eine vollständige Simulation aller Testpositionen mit Impulsen hat
nicht stattgefunden.

Ein einzelner Trainingslauf je Verfahren auf einem kleinen Korpus
erlaubt keine Aussage über große vortrainierte Sprachmodelle. Bei der
Festlegung der Transformer-Kontrolle waren die Ergebnisse von M3
bekannt. Beide Verkleinerungen des Speichers sind nachträgliche
Kontrollen. Der Transformer wurde nach Festlegung des Vergleichs
einmal trainiert.

## Reproduktion

Nach der [Textaufteilung](LANGUAGE.md), mit `RUN` und `MODEL` wie dort.
Die optionale Referenz lief mit PyTorch 2.10.0+cpu in einer separaten
Python-Umgebung. Die übrigen Versuche brauchen PyTorch nicht.

```bash
mkdir "$RUN/comparison" "$RUN/bounded"
python3 -B -m fast_memory.transformer "$RUN" "$RUN/comparison"
"$MODEL" language-budget "$RUN/train.txt" "$RUN/test.txt" 3469824 > "$RUN/bounded/report.json"
python3 -B -m fast_memory.text_audit "$RUN/bounded" --corpus "$RUN" > "$RUN/bounded/audit.json"
```

## Nachanalyse zur Vertrautheit der Eingaben

Für jede Testposition wurde nachträglich gemessen, wie viele der
vorausgehenden Bytes bis zur Grenze zehn als zusammenhängende Folge
mit mindestens einem Folgezeichen im Training vorkamen. Das gesuchte
Zielbyte ist bei der Gruppenzuordnung unbekannt. Die ersten zehn
Positionen sind wegen des kürzeren verfügbaren Verlaufs gesondert
aufgeführt. Jede Zeile misst den mittleren Verlust in Bit pro Byte.

| Längster im Training belegter Kontext | Positionen | vollständig | ab 27 Beobachtungen |
|---|---:|---:|---:|
| Beginn des Tests | 10 | 1,8104 | 1,9703 |
| 0 bis 3 Bytes | 4 688 | 5,0495 | 4,7741 |
| 4 bis 6 Bytes | 34 124 | 2,3878 | 2,5616 |
| 7 bis 9 Bytes | 44 740 | 2,0884 | 2,3054 |
| 10 Bytes | 27 978 | 2,0661 | 2,2918 |

Die vollständige Variante gewinnt bei den drei längeren Kontextgruppen.
Bei höchstens drei vertrauten Bytes ist die Variante mit weniger
gespeicherten Kontexten besser. Darin liegt eine überprüfbare
Folgefrage. Könnte die Auslese bei schwacher Übereinstimmung stärker
auf kürzere Kontexte vertrauen? Dafür wäre ein neuer, bislang nicht
ausgewerteter Testtext erforderlich.

```bash
python3 -B -m fast_memory.novelty "$RUN"
```
