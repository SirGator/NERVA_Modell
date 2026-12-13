# Antwort finden und Antwort zuordnen

[Anwendung](README.md) · [Nachbau](REPRODUCE.md) · [Festgelegte Varianten](GROUPS.md)

Die zusätzliche Breite hilft dem Leser kaum, wenn er nach Wahl des
Bezugsworts die Frage nicht mehr erkennen kann. Die richtige Frage
einer bekannten Antwort zuzuordnen fällt ihm erheblich leichter als
die exakten Antwortgrenzen selbst zu finden. Beide Aussagen gelten
für diesen Aufbau und die folgenden englischen Daten.

## Welche Information braucht der Leser?

Aus dem ursprünglichen [QA-SRL Bank 2.0](https://aclanthology.org/P18-1191/)
bleiben Fragen mit strikter Mehrheit aller Urteile für dieselbe
einzelne zusammenhängende Textstelle. 178.160 von 215.432 Lehrfragen
erfüllen diese Bedingung. Bei Entwicklung und Test entfallen außerdem
Sätze, die früher in der Folge Training, Entwicklung, Test bereits
vorkamen. Maßgeblich ist die kleingeschriebene Tokenfolge. Die
[GS-Zweitannotation](https://aclanthology.org/2020.acl-main.626/)
wird gegen Training und Entwicklung bereinigt. Ihre 994 übrigen
Satzgruppen kommen sämtlich auch im ursprünglichen Test vor. Davon
liefern 982 auswertbare Fragen. GS ist eine Prüfung mit anderen
Annotationen auf geteilten Sätzen.

Die Tabelle zählt genaue Anfangs- und Endpositionen. Die Entwicklungswahl
verwendet nur die Spalte „Entwicklung“. Sie fiel auf `grounded`.
Bei „Verb gegeben“ wird die annotierte Position im Bank-Test verwendet.
Alle anderen Spalten verwenden den ersten Leser. Er findet 37.097 von
37.792 bzw. 5.671 von 5.829 Positionen. Das Token-F1 misst pro Frage
den doppelten Umfang der Schnittmenge der Positionen geteilt durch
die Summe beider Längen. Die letzte Spalte zählt Paare, bei denen
beide freien Antworten richtig sind.

| Leser | Entwicklung / 31.902 | Bank / 37.792 | Token-F1 Bank | Verb gegeben / 37.792 | GS / 5.829 | Paare / 13.689 |
|---|---:|---:|---:|---:|---:|---:|
| blind | 11.100 | 13.083 | 0,4066 | 13.268 | 1.432 | 2 |
| wide | 11.096 | 13.107 | 0,4062 | 13.303 | 1.453 | 2 |
| hash | 16.543 | 19.263 | 0,6093 | 19.528 | 2.122 | 3.678 |
| bag | 19.026 | 22.360 | 0,6959 | 22.663 | 2.688 | 4.707 |
| small | 19.245 | 22.959 | 0,7112 | 23.267 | 2.749 | 5.038 |
| form | 20.409 | 24.052 | 0,7473 | 24.359 | 2.907 | 5.697 |
| **grounded** | **21.475** | **25.282** | **0,7783** | **25.612** | **3.108** | **6.316** |
| compact | 20.567 | 24.151 | 0,7566 | 24.472 | 2.892 | 5.755 |

* **Informationsgrenze.** Bei gleicher Satzfolge und gleicher
  vorgegebener Position kann ein deterministischer Leser ohne weitere
  Frageinformation pro Klasse höchstens die Häufigkeit der häufigsten
  Sollantwort treffen. Die Summe ist 19.284 von 37.792 bzw. 2.379 von
  5.829. Beide uninformierten Varianten treffen bei vorgegebener
  Position null vollständige Bank-Paare. Bei geschätzter Position
  können verschiedene Fragen zu verschiedenen Positionen führen.
  Das erklärt, warum die Nullgrenze dort entfällt.
* **Kapazität.** 131.072 bzw. 393.216 Eingangskanäle ergeben bei
  `blind` und `wide` 367.477 bzw. 731.081 belegte Kontakte im
  gespeicherten Zustand. Die Breite verändert auch Hashkollisionen.
  Das ist keine unabhängige Variation der gesamten Neuronenzahl,
  des rekurrenten Grades oder der Entwicklungszeit. Mit derselben
  Gruppierung gewinnt `grounded` gegenüber `compact` bei vierfacher
  Breite 1.131 Antworten. Die Grenze schließt Nutzen zusätzlicher
  Kapazität bei verfügbarer Information also keineswegs aus.
* **Woher kommen die Gruppen?** Schon die aus Fragen allein gelernten
  32 Gruppen von `form` erreichen 24.052 Treffer. Die demonstrierten
  Antwortprofile bringen 3.504 Gewinne und 2.274 Verluste. Die Differenz
  von 3,25 Prozentpunkten hat ein 95-%-Bootstrapintervall von 2,86 bis
  3,64 Punkten bei 4.000 paarweisen Wiederziehungen von 10.052 ganzen
  Sätzen. Das erfasst die Variation der Sätze bei festen Gewichten.
  Die Gruppenbildung mit Antworten erhält zusätzliche Aufsicht.
* **Unbekannte Formen.** Bei 492 unüblichen Frageformen außerhalb der
  5.686 gelernten Muster trifft `form` 196 und `grounded` 180. Ein
  zusätzlicher Leser für Gruppen aus Fragefragmenten trifft auf den
  372 unbekannten Entwicklungsfällen 119 statt 131, bei 16 Gewinnen
  und 28 Verlusten. Im Test sind es 161 statt 180. Diese nachträgliche
  [Variante](bridge.py) ersetzt die ursprüngliche Zuordnung nicht.

## Sind die Rollen richtig gebunden?

Die [Diagnose](BINDING.md) wählt pro Satz und Verbposition, soweit
möglich, zwei oder drei Fragen mit disjunkten Antworten abseits des
Verbs. Die Auswahl benötigt die Annotation. Der Leser hat zuvor
jede Antwort frei gesucht. Erst anschließend werden die tatsächlichen
Ausschnitte als Kandidaten benutzt. Bei ihnen muss die Summe der
richtigen Zuordnung jede andere Permutation strikt schlagen.

| Satzgruppe und Größe | Fälle | Frei alle richtig | Strikter Sieg | Gleichstand | Niederlage | Robust bei 0,10 |
|---|---:|---:|---:|---:|---:|---:|
| Bank, zwei | 13.689 | 6.316 | 13.316 | 147 | 226 | 13.146 |
| Bank, drei | 4.036 | 1.058 | 3.681 | 129 | 226 | 3.527 |
| GS, zwei | 1.983 | 571 | 1.908 | 22 | 53 | 1.863 |
| GS, drei | 1.094 | 150 | 936 | 49 | 109 | 882 |

Alle Zahlen verwenden selbst ermittelte Positionen. Für jedes
konkurrierende Ergebnis mit m bewegten Fragen muss der Vorsprung
größer als 2m mal die erlaubte Störung pro Tabellenwert sein. Die
letzte Spalte verwendet 0,10 in den Einheiten des jeweiligen Scores.
Bei Bank bestehen 3.686 Dreierfälle alle Paarvergleiche. Fünf davon
verlieren gegen eine Rotation, bei GS sind es zwei. Der Lean-Prüfer
bestätigte alle Zählungen der Tabellenvergleiche für beide Bedingungen,
einschließlich der separat vorgegebenen Position. Die freie Trefferzahl
kommt aus dem Export. Die Prüfung umfasst keine Verifikation des
Rust-Programms oder der Herkunft der Annotation.

Beim Tausch der beiden Fragegruppen unter vorgegebener Position
vertauschen sich die Ausgaben exakt. Nur 8 von 13.689 Paaren sind
dann richtig, vorher waren es 6.411. Bei freier Position und Ersatz
beider Antworten durch neue Namen gelingen 4.178 Paare, nach Tausch
der Namen 4.147. Alle sechs Antworten einschließlich des Originals
treffen 2.532 Paare. Die Ersetzung kann Grammatik und Bedeutung
ändern. Sie prüft Empfindlichkeit gegenüber dem Wortlaut.

## Frei formulierte Fragen

Für [QAMR](https://aclanthology.org/N18-2089/) verwenden wir die
gefilterten Wiki-Fragen mit einer zusammenhängenden Mehrheitsantwort.
Alle Sätze aus QA-SRL und früheren QAMR-Teilen entfallen. Im QAMR-Test
liegen allein 8.376 von 16.138 geeigneten Fragen auf 222 Sätzen des
QA-SRL-Tests. Nach dem Ausschluss bleiben 22.061 Lehrfragen, 6.739
Entwicklungsfragen und 7.762 Testfragen auf 257 Testsätzen. Wiederholte
Fragen im selben Teil zählen mit. Der erste Leser für die Bezugsposition
bleibt unverändert. Bei neuer Lehre lernt ein eigener Antwortleser
auch im Unterricht mit geschätzten Positionen.

| Variante | Neue Lehre | Genau / 7.762 | Token-F1 | Davon unbekannte QA-SRL-Form / 5.297 |
|---|---|---:|---:|---:|
| grounded | keine | 1.974 | 0,3664 | 989 |
| form | keine | 2.174 | 0,4073 | 1.137 |
| Fragefragmente | keine | 1.760 | 0,3423 | 775 |
| plain | QAMR | 2.287 | 0,3595 | 1.267 |
| group | QAMR und Gruppen | 3.039 | 0,4817 | 1.689 |
| echo | QAMR und Wortbezüge | 3.021 | 0,4703 | 1.774 |
| **combined** | **QAMR und beides** | **3.508** | **0,5453** | **2.044** |

Die [Zusatzstudie](TRANSFER.md) begann nach dem Haupttest. Der
Entwicklungsgewinner `combined` mit 2.959 Treffern erhält zusätzliche
Merkmale für übereinstimmende Wörter oder Wortanfänge im lokalen Fenster.
Sein Testvorsprung vor `group` beträgt 6,04 Prozentpunkte (95-%-Intervall
5,12 bis 6,99), vor `echo` 6,27 Punkte (4,93 bis 7,67). Der Vorteil
gegenüber beiden Einzelvarianten zeigt einen Nutzen ihrer Kombination.
Die Einzelzuwächse sind nicht additiv. Bei Verwendung von `--frei`
entscheidet der Mensch über den Aufgabenwechsel.

## Wie weit reicht die eigene Vorschlagsliste?

Die nachträgliche [Rangdiagnose](RANK.md) bestätigt jede erste Wahl
und zählt, ob bei jeder Frage des Falls die richtige Stelle unter
den ersten k Vorschlägen steht. Nur die erste Spalte mit Treffern
ist die erreichte Antwortleistung.

| Fälle | Erste Wahl | Unter drei | Unter acht |
|---|---:|---:|---:|
| Bank einzeln / 37.792 | 25.282 | 32.041 | 35.308 |
| Bank Paare / 13.689 | 6.316 | 10.058 | 12.088 |
| Bank Dreier / 4.036 | 1.058 | 2.299 | 3.195 |
| GS einzeln / 5.829 | 3.108 | 4.121 | 4.761 |
| QAMR einzeln / 7.762 | 3.508 | 5.036 | 6.167 |

Bei Bank überlappen 6.481 der 12.510 falschen ersten Wahlen mit dem
Ziel und verfehlen genau eine Grenze. 413 verfehlen beide Grenzen
trotz Überlappung. 5.616 liegen völlig daneben. Bei QAMR liegen
3.003 von 4.254 Fehlern völlig daneben. Die Verbesserung allein der
Grenzen würde dort weniger abdecken. Auch identische tokenisierte
Eingaben können widersprechende Antworten tragen. Bei Bank gibt es
114 solche Konfliktgruppen und höchstens 37.674 eindeutige Treffer
für einen festen deterministischen Leser. Bei QAMR sind es 91 Gruppen
und höchstens 7.669 Treffer.

## Vergleich mit einem lokalen Sprachmodell

[Protokoll](PROTOCOL.md) und [Transfer](TRANSFER.md) legen je 96
Einzelfragen aus verschiedenen Satzgruppen fest. Die Wortfolge
zählt hier nach Kleinschreibung und einheitlicher Trennung, auch
wenn sie an mehreren Stellen des Satzes vorkommt. Das F1 vergleicht
Worthäufigkeiten einschließlich Satzzeichen. Das unterscheidet sich
von der positionsgenauen Hauptmessung.

| Stichprobe | System | Wörtlich | Normalisiert | Wort-F1 |
|---|---|---:|---:|---:|
| Bank | NERVA | 57 | 57 | 0,760 |
| Bank | Qwen2.5-Coder 7B | 47 | 50 | 0,705 |
| QAMR | NERVA | 50 | 50 | 0,569 |
| QAMR | Qwen2.5-Coder 7B | 41 | 47 | 0,681 |

Bei Bank trifft nur NERVA 21 Fälle, nur Qwen 14. Bei QAMR sind es
22 und 19. Die nachträglichen exakten zweiseitigen McNemar-Tests
ergeben p = 0,311 und p = 0,755. Die Stichproben belegen keine
Überlegenheit. Auf 32 weiteren Bank-Sätzen treffen beide Fragen
18-mal bei NERVA und 10-mal bei Qwen. Alle vier Ersetzungen treffen
10 bzw. 11, alle sechs Antworten 10 bzw. 3. NERVA erhielt aufgabenbezogenen
Unterricht, Qwen nur die Instruktion ohne Beispiele. Das Vortraining
der Referenz ist hier nicht kontrollierbar. Der Vergleich betrifft
eine einzelne lokale Referenz und extraktive Fragen, keine allgemeine
Sprachleistung.

## Wiederholung

Der Hauptlauf und der Transfer wurden aus den archivierten Quellen
neu trainiert. 112 Daten-, Modell-, Vorhersage- und Ergebnisdateien
stimmten inhaltlich nach Entpacken überein. Die lokalen Qwen-Ausgaben
wurden aus den gespeicherten Einzelprotokollen geprüft. Der Vergleich
mit der Referenz gehört nicht zum erneuten Training.
