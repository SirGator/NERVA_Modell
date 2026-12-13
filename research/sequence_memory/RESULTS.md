# Was der Leser gelernt hat

Stand 12. Dezember 2026. **Vollständig richtige Antworten auf den
Entwicklungsdaten können falsche Speicherinhalte verdecken.**
Wenn ein Ort vor jeder
Lernfrage überschrieben wird, kann der Leser die falsche Bindung
eintragen und trotzdem alle Entwicklungsfragen lösen. Die ausgelieferte
Fassung überträgt die Aufgabe von zwei auf bis zu 24 Personen in den
verwendeten Satzformen. Freie Alltagssprache bleibt eine große Lücke.

## Vergleich mit einem lokal verfügbaren Sprachmodell

Der [zweite Vergleich](SECOND.md) verwendet vier von Hand geschriebene
Geschichten mit drei Personen. Je fünf Fragen und zwei sprachliche
Fassungen pro Geschichte. Die Antworten sind immer aus dem Text
ableitbar. Die Systeme erhalten dieselben Aussagen und Fragen. Der
NERVA-Leser wurde an 12 288 Aufgaben dieses Typs trainiert. Qwen erhält
jeweils eine deutsche Anweisung mit Formatbeispielen. Die Modelle
unterscheiden sich in ihrem Vorwissen, der Aufgabenanpassung und
den Rechenkosten. Der Vergleich trägt keine Aussage über heutige
Spitzenmodelle.

| Messgröße bei je 20 Fragen | Leser vor frühen Fragen | Leser nach frühen Fragen | Qwen2.5-Coder 7B |
| --- | ---: | ---: | ---: |
| Geordnete Ortsnamen, bekannte Satzbausteine | 15 | 20 | 13 |
| Geordnete Ortsnamen, freie Alltagssprache | 1 | 2 | 15 |
| Ganze Antwort, bekannte Satzbausteine | 15 | 20 | 0 |
| Ganze Antwort, freie Alltagssprache | 1 | 0 | 0 |

**Die Null bei Qwen betrifft die verlangte Form.** Qwen antwortete
häufig mit einem einzelnen Stadtnamen ohne Punkt. Gefordert waren
ganze Sätze oder, bei einer Kurzfrage, ein Ort mit Punkt. Deshalb ist
hier die Ortsfolge für den Systemvergleich aussagekräftiger. Auch
dieses Maß hat Grenzen. Bei NERVA enthielten beide Ortstreffer im
Alltagstest falsche zusätzliche Wörter oder ein falsches Subjekt.
Die Zählung prüft keine Verneinung und keine korrekte Zuordnung jeder
Stadt zum Subjekt. Vier Geschichten liefern keine belastbare Schätzung
der Leistung auf beliebigen Texten.

Eine [nachträgliche Kreuzung](CROSS.md) der Aussagen und Fragen
verwendet denselben Leser und dieselben 20 Situationen. Sie trennt
die beiden Fehlerquellen und prüft das schwächste gewählte
Ausgangssignal je Antwort bis zum Ende.

| Aussagen | Frage | Ganze Antwort richtig | Richtige Ortsfolge | Fehler trotz aller gewählten Stärken ≥ 0,9 |
| --- | --- | ---: | ---: | ---: |
| Bekannte Satzbausteine | Bekannt | 20 | 20 | 0 |
| Bekannte Satzbausteine | Frei | 3 | 4 | 1 |
| Alltagssprache | Bekannt | 7 | 7 | 12 |
| Alltagssprache | Frei | 0 | 2 | 4 |

Allein ein Schwellenwert auf der Aktivierung würde viele überzeugend
ausgegebene Fehler durchlassen. Eine sichere Ablehnung unbekannter
Fragen ist damit weiterhin offen.

## Entwicklung der Bindungen

### 1 · Aus vollständigen Antworten lernen

Der [erste Plan](PLAN.md) untersucht einen schnellen Speicher für
Wortadressen. Die Korrektur eines vorhandenen Gewichts greift die
Arbeit von [Schlag, Irie und Schmidhuber](https://proceedings.mlr.press/v139/schlag21a.html)
auf. Der Wechsel zwischen Erzeugen und Kopieren ist durch
[See, Liu und Manning](https://aclanthology.org/P17-1099/) motiviert.
Die hier implementierte Kombination mit NERVA-Synapsen, zwei Abrufen
und einem Eintrag je Wortform ist eine eigene Versuchsanordnung.

Die erste Fassung traf auf den Entwicklungsdaten 320/384 Antworten.
Alle 64 Fälle ohne bekannten Ort scheiterten. Erst ein gelernter
Zugriff vor dem ersten Ausgabewort ermöglichte die passende Antwortform.
Der so ergänzte Leser hatte 26 198 Parameter. Von 20 Epochen wurde
die dritte auf den Entwicklungsdaten gewählt. In jeder Testgruppe
gab es 384 neue Situationen mit anderen Namen. Je 64 Fragen betrafen
eine Person, die Kurzform, einen getragenen oder einen abgelegten
Gegenstand, zwei Personen sowie eine fehlende Information.

| Eingriff beim Test | Bekannte Satzformen | Neu kombinierte Wörter | Neue Ausdrücke |
| --- | ---: | ---: | ---: |
| Kontinuierliche Lernrechnung | 384 | 384 | 129 |
| Diskrete NERVA-Ausführung | 384 | 384 | 74 |
| Speicher leer | 64 | 64 | 46 |
| Nur erster Verweis | 291 | 291 | 66 |
| Keine Weiterleitung beim Schreiben | 320 | 320 | 76 |
| Schreibadresse und Quelle vertauscht | 64 | 64 | 46 |
| Kein Zugriff vor Ausgabebeginn | 128 | 128 | 87 |
| Keine Rückführung des letzten Wortes | 0 | 0 | 0 |

Die beiden ersten Sprachgruppen bestanden auch die Paarprüfung.
Bei 256 Änderungen musste sich der genannte Ort ändern. Bei 128
musste er erhalten bleiben. Das Weglassen allein der Aussage über
das Ablegen änderte in allen 64 Fällen den Ort wie vorgesehen.
Die beiden Arten der diskreten Berechnung stimmten auf allen
1 152 Antworten überein. Das ist von der abweichenden kontinuierlichen
Lernrechnung zu unterscheiden.

### 2 · Neue Eingangsvektoren

Die [Wortstudie](LEXICON.md) ist durch den Erwerb von Wortvektoren aus
wenigen Beispielen bei [Herbelot und Baroni](https://aclanthology.org/D17-1030/)
motiviert. Bei unveränderten bisherigen Gewichten lernen pro zusätzlichem
Wort 16 Zahlen aus vorgemachten Antworten. Die zweite Stichprobe
umfasst 384 weitere Situationen mit den schon bekannten neuen
Ausdrücken.

| Zusätzliche Geschichten | Neue Vektoren | Richtige Antworten | Alte Antworten ohne neue Wörter erhalten |
| ---: | ---: | ---: | ---: |
| 0 | 0 | 73 | 384 |
| 12 | 13 | 158 | 384 |
| 48 | 19 | 379 | 384 |
| 192 | 19 | 379 | 384 |

Alle fünf Fehler der letzten beiden Stufen betrafen Kurzfragen.
Bei den Verben „behält“ und „hinterlegt“ reichten in der engen
Paaraufgabe zwei Unterrichtspaare für 96/96 richtige Antwortpaare.
Vorher stimmte kein Paar. Bei vertauschten Sollantworten wurden
alle 192 Einzelantworten in der ursprünglichen Bedeutung falsch.
Die Paarbildung wiederholt Namen, sodass bei zwei Unterrichtspaaren
auch 16 Vektoren für diese Namen trainiert wurden. Im Test waren
die Namen neu. Der spätere kombinierte Leser verwendet von diesem
Zusatzunterricht nur die beiden Verben.

Im [ersten Vergleich](TRANSFER.md) gelangen mit den ergänzten
Vektoren 20/20 Ortsfolgen für kurze kontrollierte Texte und 4/20
für deren freie Fassungen. Die vier freien Treffer waren sämtlich
Fragen mit fehlender Ortsangabe. Qwen traf 12 beziehungsweise 13.
Dieses Material beeinflusste den nächsten Unterricht. Die später
auf denselben Sätzen erzielten 20/20 sind daher nur ein Befund
zum bereits untersuchten Material.

### 3 · Der Satzbezug

Die Idee, eine frühere Erwähnung als Bezug zu lernen, knüpft an
[Lee et al.](https://aclanthology.org/D17-1018/) an. Unser Versuch
speichert genau eine frühere Wortadresse. Ob sie verwendet werden
soll, lernt der Leser ohne Markierung der Pronomen. Die
[Bezugsstudie](REFERENCE.md) vergleicht zwei eigenständige
Trainingsläufe und die Abschaltung der Verbindung im trainierten
Leser. Die Varianten mit und ohne Namen haben dieselben Fragen
und Antworten.

| Je 384 vollständige Antworten | Gelernt mit Bezug | Bezug im Test abgeschaltet | Ohne Bezug trainiert |
| --- | ---: | ---: | ---: |
| Erzählsätze mit Pronomen | 384 | 145 | 190 |
| Ausgeschriebene Namen | 384 | 384 | 199 |
| Neue Kombinationen mit Pronomen | 384 | 145 | 146 |
| Neue Kombinationen mit Namen | 384 | 384 | 214 |

Die selektive Verschlechterung bei identischen Gewichten ist der
direktere Hinweis auf die Nutzung des Verweises. Die getrennt
trainierten Netze unterscheiden sich auch in den übrigen Parametern.
Die älteren freien Texte gelangen auch bei abgeschaltetem Verweis.
Sie allein hätten den Nutzen der neuen Verbindung nicht belegt.

### 4 · Eine Lücke bei frühen Ereignissen

Bei drei Personen bestanden nur 61 von 192 Paaren die Änderung der
Bezugsperson. Wurde eine unbeteiligte Person abgefragt, bestanden
59 von 192 Paaren. In allen 118 erfolgreichen Einzelantworten zur
unbeteiligten Person hatte der Text „fährt nach“ verwendet. Bei den
anderen 266 Einzelantworten hatte der Leser den richtigen Ort unter
der falschen Wortadresse eingetragen. Davon entfielen 106 auf
„startet in“ und 160 auf „Die Reise von … beginnt in …“.
Das Verhalten blieb beim Ersetzen der Pronomen durch Namen gleich.

Der [geänderte Unterricht](PREFIX.md) ersetzt 1 536 von 12 288
Lernaufgaben durch frühe Nachfragen. Die Zahl der Parameter und
Lernschritte bleibt gleich. In der neuen Prüfung unterscheiden
sich je zwei Texte an genau einer Namensnennung vor dem letzten
Pronomen. Jeweils beide Antworten müssen stimmen. Die Frage zur
dritten Person bezieht sich auf dieselbe Situation.

| Beteiligte | Wechsel vorher | Wechsel nachher | Dritte Person vorher | Dritte Person nachher |
| ---: | ---: | ---: | ---: | ---: |
| 3 | 16/48 | 48/48 | 13/48 | 48/48 |
| 6 | 14/48 | 48/48 | 13/48 | 48/48 |
| 12 | 18/48 | 48/48 | 14/48 | 48/48 |
| 24 | 18/48 | 48/48 | 13/48 | 48/48 |

Damit stiegen die vollständig richtigen Paare beim Startwert 3491
von 119 auf 384. Die Zahl der beteiligten Personen und die Textlänge
steigen gemeinsam. Alle Testtexte verwenden dieselben sprachlichen
Bausteine. Eine Verallgemeinerung auf beliebige Namen, Grammatik
oder Handlungen ist daraus nicht ableitbar.

### 5 · Ändert sich der Befund mit dem Startwert?

Die [Wiederholungen](REPEATS.md) verwenden dieselben Aufgaben. Pro
Startwert ändern sich Anfangsgewichte und Reihenfolge im Unterricht.
Alle sechs Leser erreichen 384/384 vollständige Antworten in der
Pronomenprüfung. Die Tabelle zählt in den beiden letzten Spalten
nur Ortsfolgen für die 20 Alltagsfragen des zweiten Vergleichs.

| Startwert | Paare vorher von 384 | Paare nachher von 384 | Alltag vorher von 20 | Alltag nachher von 20 |
| ---: | ---: | ---: | ---: | ---: |
| 3491 | 119 | 384 | 1 | 2 |
| 3492 | 384 | 384 | 3 | 3 |
| 3493 | 384 | 384 | 2 | 3 |

Die frühen Fragen beseitigten den beobachteten Fehler beim ersten
Startwert. Die zwei weiteren Leser erreichten bereits vorher die volle
Punktzahl. Aus drei Läufen lässt sich weder eine allgemeine Notwendigkeit
noch die Häufigkeit des Fehlers ableiten. Die Schwäche in Alltagssprache
tritt dagegen in allen sechs Läufen auf. Pro Lauf war höchstens eine
der 20 Antworten in der verlangten Form vollständig richtig.

## Technische Kontrolle und Grenzen des Beweises

Der ausgelieferte Leser stammt aus Epoche 9 mit Startwert 3491.
Bei erneutem Training mit gleichem Startwert war die Gewichtsdatei
bytegleich. Der SHA-256-Wert lautet
`d94198c7932eb1198c6bfd9ce6f9deaa08df6c7c1984ec2cf8fdf8b518051837`.
Ein unabhängiger Rust-Build hat 5 032 aufgezeichnete Verläufe der
ausgewählten Fassung und weitere 40 deutsche Antworten identisch
wiederholt. Das ist eine Kontrolle der technischen Ausführung.
Die wiederholten Fälle sind keine zusätzlichen unabhängigen Aufgaben.

In `NERVA_Math/research/lean/Research/Model/SequenceMemory.lean`
stehen 15 geprüfte Sätze. Sie betreffen die Massenbilanz beim
Speichern und Lesen, das Einfügen neuer Wortvektoren, die Grenzen
gleicher Eingabedarstellungen und das Aktualisieren einer früheren
Wortadresse. Das Gegenbeispiel `threshold_reversal` zeigt, dass
die Diskretisierung die Vorzugsreihenfolge zweier Ziele umkehren
kann. Eine Prüfung beider Ausführungen bleibt daher erforderlich.
Die Beweise über rationalen Zahlen und diskreten Ersetzungen treffen
keine Aussage über die inhaltliche Richtigkeit erzeugter Sätze oder
die Rundungsfehler der Programme.

**Offene Forschungsfrage.** Lassen sich Ereignisse und Fragen aus
variableren sprachlichen Formen zuverlässig auf dieselben Bindungen
abbilden? Ein aussagekräftiger nächster Versuch benötigt unabhängig
verfasste Texte, getrennte Tests für Aussagen und Fragen sowie
Gegenbeispiele, bei denen nur eine kleine Formulierungsänderung
die richtige Handlung umkehrt. Die vier bereits untersuchten
Geschichten eignen sich dazu als Diagnosematerial.
