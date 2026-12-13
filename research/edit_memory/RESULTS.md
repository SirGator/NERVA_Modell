# Gelernte Antworten behalten und passend einsetzen

12. Dezember 2026 · [Ausprobieren](README.md) · [Wiederholen](REPRODUCE.md)
· [Zeitliche Lernregulation](TIME.md)

NERVA kann eine deutsche Antwort nach einer Mitteilung lokal
speichern und nach einem Neustart abrufen. Die zentrale
Schwierigkeit ist die Entscheidung, wann eine andere Formulierung
noch dieselbe Frage meint. Im vorsichtigen Modus gab der erste
Leser bei 157 von 413 Umformulierungen den richtigen Eintrag
zurück. Die später untersuchte rekursive Regression erreichte
214 Treffer. Sie übernahm bei acht von 551 thematisch nahen
Folgefragen unberechtigt eine Antwort.

Das Ergebnis betrifft einen **hybriden Prototyp**. Ein
vortrainierter Encoder erzeugt Sprachvektoren, NERVA integriert
die Eingänge zur Auswahl einer Adresse. Text, Zustände und
Vektoren liegen in einer lokalen SQLite-Datei. Der unabhängige
[Quellenleser](../context_memory/RESULTS.md) erhält bei
Umformulierungen Vorrang vor gespeicherten Vermutungen.

## 1. Was genau wurde geprüft?

Aus den 743 deutschen Fällen der [MzsRE-Daten](https://github.com/weixuan-wang123/ReMaKE/tree/f0db8725c75742f8f113d8483f8b791ce6c329e1/data/MzsRE)
wurden nach dem [Versuchsplan](PLAN.md) 128 zum Lernen, 64 zur
Regelauswahl und 551 zur Prüfung verwendet. Das ist eine eigene
Aufteilung des Materials von [Wang et al.](https://aclanthology.org/2024.acl-long.21/).
Die vorgegebenen neuen Antworten können absichtlich falsch sein.
Gemessen wird, ob die eingetragene Änderung zur richtigen Frage
gehört. Eine sachliche Prüfung der Mitteilung findet nicht statt.

* Auf dem Prüfsatz waren nach 9 000 weiteren Einträgen alle
  **551 ursprünglichen Antworten** unter ihrer Adresse erhalten.
  Zusätzlich gelangen alle 138 Wiederholungen mit identischer
  normalisierter Adresse. Beides ist direkter Datenbankabruf.
* Die 413 übrigen Umformulierungen müssen der richtigen Adresse
  zugeordnet werden. Eine bloße Übereinstimmung des Textes
  genügt nicht. Bei 551 fremden Fragen und 551 thematisch nahen
  Folgefragen soll keine gespeicherte Antwort übernommen werden.
  Die Aufgabe misst keine selbstständige Beantwortung der Folgefrage.
* Der Gesamtwert gewichtet den Anteil richtiger Umformulierungen
  zur Hälfte und beide Anteile korrekt abgelehnter Kontrollfragen
  zu je einem Viertel. Ein reiner Exaktvergleich erzielt damit
  bereits 50 Punkte. Die folgenden Intervalle sind gepaarte
  95-Prozent-Bootstrapintervalle mit 2 000 Ziehungen ganzer
  Gruppen. Die größte Auswertung enthält 500 Gruppen.

## 2. Belastung mit 9 551 beantwortbaren Einträgen

Die beiden rechten Zählspalten zeigen **unerwünschte Übernahmen**.
Eine kleinere Zahl ist dort günstiger. Die Spalte „Richtig“
verlangt eine richtige Adresse unter allen 413 Umformulierungen.

| Auswahl | Richtig | Übernommen von 413 | Fremd von 551 | Nahe von 551 | Punkte |
|---|---:|---:|---:|---:|---:|
| Nur exakte Adresse | 0 | 0 | 0 | 0 | 50,00 |
| Immer nächster Satzvektor | 345 | 413 | 551 | 551 | 41,77 |
| Schwelle am höchsten Skalarprodukt | 283 | 318 | 2 | 112 | 79,09 |
| Schwelle am gemischten Rangwert | 318 | 372 | 2 | 193 | 79,65 |
| Gelernte NERVA-Zelle | **333** | 384 | 6 | 152 | **83,15** |
| Nachträglich vorsichtige Schwelle | 160 | 160 | 0 | 7 | 69,05 |

Die gelernte Zelle übertraf die vorab festgelegte
Skalarproduktschwelle um 4,06 Punkte [+1,98, +6,09].
Sie lieferte 337 richtige Antworttexte, davon vier über eine
andere Adresse mit gleichem Text. Ohne die 9 000 zusätzlichen
Einträge erreichte sie 375 richtige Umformulierungen, griff aber
bei 209 nahen Folgefragen ein. Der Gesamtwert betrug 85,74.

Der [Adressenvergleich](activation.py) verwendet acht Kandidaten
aus dem Skalarprodukt der normierten, gerundeten MiniLM-Vektoren.
Die Rangfolge gewichtet das Skalarprodukt dreimal so stark wie
den Dice-Wert von Zeichentrigrammen. Danach bestimmen 34 Eingänge
die Freigabe. Die [lokale normierte Delta-Regel](../examples/edit_read.rs)
lernte aus 452 gewichteten Beispielen je Durchgang.
Gewählt wurden 16 Durchgänge und die Schwelle −326 538 bei
einer Auflösung von 2⁻²⁰. Die nachträgliche
[vorsichtige Schwelle](FOLLOWUP.md) von 763 707 begrenzte die
unerwünschten Übernahmen auf Entwicklung auf höchstens drei
pro Kontrolltyp. Diese Grenze gilt nicht für unbekannte Fragen.

## 3. Was tragen Sprachencoder und Auswahlregel bei?

Die [zusätzlichen Kontrollen](CONTROLS.md) und die
[rekursive Regression](ONLINE.md) wurden nach Kenntnis der
ursprünglichen Ergebnisse entworfen. Sie wiederholen die
Aufteilung und denselben Hauptwert. Die Intervalle der Differenzen
sind daher deskriptiv.

| Kandidatensuche und Freigabe | Richtige Umformulierungen | Abgelehnt fremd | Abgelehnt nahe | Punkte |
|---|---:|---:|---:|---:|
| Zeichentrigramme mit Schwelle | 189 | 550 | 529 | 71,84 |
| Zeichentrigramme mit NERVA und Delta-Regel | 245 | 532 | 481 | 75,62 |
| Zeichentrigramme mit Ridge-Regression | 175 | 549 | 539 | 70,55 |
| Vektoren und Wortformen mit NERVA und Delta-Regel | 333 | 545 | 399 | 83,15 |
| Gleiche Eingänge mit Ridge-Regression | 323 | 543 | 474 | 85,25 |
| Gleiche Eingänge mit NERVA und rekursiver Regression | 323 | 543 | 474 | 85,25 |

Für die Delta-Regel bringt der Wechsel von Zeichentrigrammen zu
der Kombination mit dem vortrainierten Encoder +7,52 Punkte
[+5,17, +10,11]. Dabei ändern sich zugleich die Suchergebnisse
und die daraus gebildeten Merkmale. Die Messung isoliert also
keinen einzelnen Effekt der Vektoren auf die Zellspannung.

Die rekursive Regression erreicht gegenüber der Delta-Regel +2,10
Punkte [+0,97, +3,18]. Von den 413 Umformulierungen löst sie zehn
weniger. Dafür lehnt sie 75 zusätzliche nahe Folgefragen korrekt ab.
Bei allen 2 204 Fällen stimmte die Entscheidung mit der direkten
Regression überein. Bei der ursprünglichen Zelle ergab auch das
direkte ganzzahlige Skalarprodukt jedes einzelne gemessene Potenzial.
Damit zeigt der Vergleich die Wirkung von Merkmalen, Gewichten und
Schwellen. Er belegt keinen Vorteil durch das einzelne Neuron
als Rechenoperation.

Für die rekursive Variante werden 34 Gewichte und während des
Lernens zusätzlich 1 156 Matrixeinträge gehalten. Die Matrix
verknüpft die Eingänge. Alle 452 Lernbeispiele laufen einmal
durch. Bei den vier Strafstärken 0,01, 0,1, 1 und 10 wurde
nach 1, 16, 64, 256 und 452 Beispielen die direkte Lösung
verglichen. Die größte absolute Gewichtsabweichung betrug
1,90 × 10⁻¹¹. Umgekehrte Reihenfolge ergab dieselben gerundeten
Gewichte. Die Entwicklung wählte 0,01.

## 4. Verhalten bei wenigen tatsächlich gelernten Antworten

Ist nur die jeweils zugehörige Antwort eingetragen, fehlen
konkurrierende Adressen. Die ursprüngliche gelernte Zelle
übernahm im Eintragstest diese Antwort sogar bei 538 von 551
nahen Folgefragen. Mit vorsichtiger Schwelle waren es noch 124.
Die Anwendung verwendet daher die 9 000 fremden Fragen als
Konkurrenz **ohne Antwortkanal**. Im Eintragstest sinken diese
Zahlen auf 152 und acht. Der Hintergrund kann eine Ausgabe
verhindern, selbst aber keine Antwort liefern.

Die folgende Tabelle betrifft den Anwendungsspeicher mit **551**
gelernten Antworten. Die vorsichtige Variante prüft zusätzlich
[Zahlen und seltene Wörter](IDENTITY.md). Der künstliche
Subjekttausch verändert den Gegenstand einer Frage. Die resultierenden
Sätze können sprachlich ungewöhnlich sein.

| Regel und Modus | Umformulierungen richtig von freigegebenen | Nahe Fehlübernahmen | Fremde Fehlübernahmen | Subjekttausch von 401 |
|---|---:|---:|---:|---:|
| Delta, vorsichtig | 157 von 157 | 7 | 0 | 0 |
| Delta, weit | 333 von 335 | 149 | 0 | 24 |
| Rekursiv, vorsichtig | 214 von 214 | 8 | 0 | 0 |
| Rekursiv, weit | 323 von 324 | 73 | 0 | 10 |

Jede Zeile enthält 413 Umformulierungen und je 551 nahe und
fremde Fragen. „214 von 214“ heißt, dass bei 199 Umformulierungen
keine Antwort kam. Auch die 214 richtigen Zuordnungen schließen
Fehler unter den Kontrollfragen nicht aus. Die Zusatzprüfung bei
der Delta-Regel kostet gegenüber der vorsichtigen Schwelle allein
drei richtige Umformulierungen. Bereits ohne sie wurde im
vorsichtigen Modus kein künstlicher Subjekttausch übernommen.
Ein allgemeiner Schutz vor Namensverwechslungen ist offen.

## 5. Erhalt früherer Antworten aus Textquellen

Je einem der 474 bereits bekannten GermanQuAD-Absätze wurde eine
verbindliche Antwort entnommen und eingelernt. Die übrigen 1 730
Fragen prüfen, wann eine Erinnerung den [früheren Leser](../context_memory/RESULTS.md)
stört. Bei den ersten Varianten waren die zusätzlichen 9 000
Antwortkanäle aktiv. „Verloren“ und „gewonnen“ betreffen exakte
Antworten nach der Normalisierung des Lesertests.

| Automatische Übernahme | Eingriffe | Verloren | Gewonnen | Wort-F1 in % |
|---|---:|---:|---:|---:|
| Nur exakte Fragen | 0 | 0 | 0 | 59,63 |
| Nächster Nachbar | 1 730 | 627 | 1 | 2,73 |
| Skalarprodukt | 118 | 43 | 1 | 56,41 |
| Gemischter Rangwert | 160 | 56 | 2 | 55,49 |
| Gelernte Zelle | 396 | 142 | 1 | 47,71 |
| Vorsichtige Schwelle | 39 | 16 | 1 | 58,55 |
| Anwendung mit Delta, falls Hinweise direkt übernommen würden | 34 | 15 | 1 | 58,64 |
| Anwendung mit Regression, falls Hinweise direkt übernommen würden | 68 | 24 | 1 | 57,64 |

In der Anwendung ersetzt eine ähnliche Erinnerung deshalb keinen
Quellenbefund. Die ersten Betriebsprüfungen ohne Belegfilter
erhielten alle 474 Lehreinträge und sämtliche 1 730 bisherigen
Antworten einschließlich der Start- und Endpositionen. Die 34
Hinweise standen separat. Die Angaben betreffen Bestandserhalt
bei bekannter Quelle. Eine richtige Fundstelle garantiert keine
richtige Antwort auf eine fremde Frage.

Mit der jetzt standardmäßigen Belegprüfung reproduzierte der
Leser dieselben 1 730 Fundstellen. Er gab **1 560** davon aus und
hielt 170 zurück. Unter den zurückgehaltenen waren 61 der
ursprünglich 629 exakten Antworten. Es blieben 568 exakte
Antworten unter den 1 560 ausgegebenen. Ein zurückgehaltener
Beleg hatte zusätzlich einen Erinnerungshinweis. Dieser Test
enthält vorgegebene, beantwortbare Absätze. Er zeigt die Kosten
des Filters, wenn eine Antwort im Text vorhanden ist. Bei
gesichert passender Quelle lässt sich mit `--immer-zitieren`
der ursprüngliche Wortlaut in allen Fällen abrufen.

## 6. Vergleich mit einem lokalen Sprachmodell

Bei der [ersten Stichprobe](COMPARISON.md) und der
[getrennten Wiederholung](REPLICATION.md) war jeweils nur eine
Entscheidung erlaubt. Darf die gespeicherte Antwort für die neue
Frage übernommen werden? Jedes Verfahren erhielt denselben
Kandidaten aus der gemischten Suche unter 9 551 Einträgen.
[Qwen2.5-Coder 7B Instruct](https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct)
in Q4_K_M sah die beiden normalisierten Fragen und eine feste
deutsche Anweisung. Die NERVA-Zelle nutzt zusätzlich Werte der
konkurrierenden Adressen und hat auf Beispielen aus demselben
Datensatz gelernt. Qwen erhielt keine solchen Beispiele. Alle
1 137 Modellausgaben waren syntaktisch gültig. Der Vergleich
misst weder freie Textproduktion noch allgemeine Modellqualität.

Die drei Zählspalten geben richtige Adresswahl bei Umformulierungen
und korrektes Ablehnen der beiden Kontrolltypen an. Jede Gruppe
liefert jeweils eine Frage aus jeder Spalte. Bei einer falschen
Vorauswahl können die Verfahren den richtigen Kandidaten nicht
nachträglich hinzufügen.

| Stichprobe und Verfahren | Umformuliert | Fremd | Nahe | Richtig gesamt | Punkte |
|---|---:|---:|---:|---:|---:|
| 64 Gruppen, Qwen | 33 | 64 | 60 | 157/192 | 74,22 |
| 64 Gruppen, Delta-Regel | 48 | 63 | 44 | 155/192 | 79,30 |
| 64 Gruppen, vorsichtige Schwelle | 26 | 64 | 63 | 153/192 | 69,92 |
| 315 weitere Gruppen, Qwen | 200 | 314 | 281 | 795/945 | 78,97 |
| 315 weitere Gruppen, Delta-Regel | 259 | 311 | 231 | 801/945 | 84,13 |
| 315 weitere Gruppen, vorsichtige Schwelle | 120 | 315 | 310 | 745/945 | 68,65 |

Der vorab definierte gewichtete Unterschied der Delta-Regel zu
Qwen war in der ersten Stichprobe +5,08 Punkte [−1,56, +11,72].
Die zweite Messung verwendete alle verbleibenden Gruppen mit
echter Umformulierung. Der Abstand betrug +5,16 [+2,46, +7,70].
Bei gleichem Gewicht jeder Frage blieben nur +0,63 Prozentpunkte
[−1,90, +2,86]. NERVA erkannte 59 weitere Umformulierungen,
übernahm aber auch bei 50 weiteren nahen Folgefragen eine Antwort.

### Nachträgliche Auswertung der rekursiven Regression

Die [ergänzende Rechnung](secondary.py) setzt die schon berechneten
Entscheidungen der Regression in dieselben Gruppen ein. Die
Regel wurde nach Kenntnis der ersten Ergebnisse untersucht.
Diese Zahlen sind **explorativ**.

| Stichprobe | Umformuliert | Fremd | Nahe | Richtig gesamt | Punkte |
|---|---:|---:|---:|---:|---:|
| 64 Gruppen | 46 | 63 | 54 | 163/192 | 81,64 |
| 315 weitere Gruppen | 250 | 311 | 275 | 836/945 | 86,19 |

Die Differenz zur lokalen Referenz über die 315 Gruppen beträgt
bei gleicher Gewichtung +4,34 Prozentpunkte [+2,01, +6,56].
Die Auswertung betrifft die gelehrte Adressentscheidung mit
aktiven Antwortkanälen. Der vorsichtige Anwendungsmodus verwendet
weitere Sperren. Ein Vergleich auf einem unabhängigen Korpus
mit mehreren Modellen und Anweisungen steht aus.

## Weitere Prüfungen

Die [zeitlichen Versuche](TIME.md) behandeln unzuverlässige
Beobachtungen unabhängig von der Wahl der Frageadresse.
Für beide Schaltungen wurden nach dem Wiederöffnen der jeweiligen
Datenbank je 4 408 Abrufe mit den vorher festgelegten Entscheidungen
verglichen. Alle stimmten überein. Zusätzlich ergaben 1 024
Beobachtungen über mehrere Neustarts bei der einfachen Regel
dieselben Antworten wie die zusammenhängende Verarbeitung.
Das ist eine technische Wiederholungsprüfung.

Die in NERVA_Math ergänzten 24 Lean-Sätze in
`Research.Model.EditMemory` betreffen die Entscheidungsregeln,
die zeitliche Bewertung und die algebraischen Voraussetzungen
der rekursiven Regression. Das Modul verifiziert weder
Sprachverständnis noch die Qualität des Encoders oder die
gesamte Implementierung.
