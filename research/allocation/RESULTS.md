# Wann lässt sich eine deutsche Zuordnung verbessern, ohne eine andere zu verlieren?

Stand 13. Dezember 2026 · [Versuchsaufbau](README.md) ·
[Wiederholung und Ausgabedateien](REPRODUCE.md)

**Ergebnis.** Auf 2 831 ungeübten deutschen Fragen erreicht das
allgemeine Modell 80,85 %. Bedingte Speicherplätze steigern den
Abruf einzelner Korrekturen. Sie verbessern für sich genommen
keine einzige ungeübte Antwort. Eine vorsichtigere, von der
Aktivität abhängige Änderung der allgemeinen Verbindungen
schützt alte Antworten besser. Bei der Übertragung ist ihr
Vorsprung gegenüber einer einfacher gedämpften Kontrolle offen.

## 1 · Absichten aus Alltagsanfragen

Das [Protokoll](LANGUAGE.md) verwendet die deutsche Teilmenge
von [MASSIVE](https://huggingface.co/datasets/AmazonScience/massive)
([FitzGerald et al.](https://arxiv.org/abs/2204.08582)).
11 514 Lernbeispiele, 2 033 zur Auswahl, 2 974 zur Prüfung.
60 mögliche Antworten, davon 59 im offiziellen Test vertreten.
In der strengen Menge bleibt pro normalisierter Wortfolge nur
die erste Frage, sofern diese Folge vorher weder im Lernen noch
in der Entwicklung vorkam. Das schließt ähnliche Formulierungen
und mögliche Überschneidungen des Vortrainings nicht aus.

| Verfahren | Offiziell von 2 974 | Treffer | Streng von 2 831 | Treffer | Klassenmittel streng |
| --- | ---: | ---: | ---: | ---: | ---: |
| Naive Bayes, Wörter | 2 008 | 67,52 % | 1 886 | 66,62 % | 47,89 % |
| Naive Bayes, Merkmale D | 2 300 | 77,34 % | 2 170 | 76,65 % | 63,99 % |
| NERVA, Wörter | 2 360 | 79,35 % | 2 225 | 78,59 % | 74,27 % |
| **NERVA, Merkmale D** | **2 424** | **81,51 %** | **2 289** | **80,85 %** | **76,84 %** |
| GELECTRA, vier Epochen | 2 253 | 75,76 % | 2 140 | 75,59 % | 58,54 % |
| GELECTRA, längerer Lauf | 2 506 | 84,26 % | 2 369 | 83,68 % | 77,88 % |

Das Klassenmittel gewichtet jede vertretene Kategorie gleich.
Alle sechs Verfahren gaben auf diesen Mengen immer eine Wahl ab.
Die 48 vorab festgelegten [NERVA-Varianten](LEARNING.md) wurden
anhand der Entwicklungstreffer verglichen. Die beste erzielte
1 693 von 2 033. Sie nutzt Wörter, benachbarte Wortpaare,
Buchstabengruppen und drei zusätzliche Wortkopien. Acht Epochen,
40 733 Korrekturschritte und zeitliche Mittelung ergaben
59 978 Eingangskanäle, 60 Ausgangsneuronen und 642 515 Paare
aus erregenden und hemmenden Synapsen. Das sind 1 285 030
Synapsenobjekte. Bei einer veröffentlichten Differenz ist
höchstens eine Seite des Paars positiv. Die Ausgangswerte
stimmten beim Abruf exakt mit einer getrennten NumPy-Summe
in derselben Reihenfolge überein.

Die gepaarten 95-%-Intervalle ziehen 4 000-mal ganze Gruppen
gleicher normalisierter Fragen. Im offiziellen Test sind dies
2 955 Gruppen. Sie messen die Variation über Fragen für feste
Modelle. Sie messen keine Unsicherheit über andere Trainingsläufe.

* Auf dem offiziellen Satz gewinnt NERVA D gegenüber Naive Bayes
  mit denselben Merkmalen 257 und verliert 133 Entscheidungen.
  Netto +4,17 Prozentpunkte, Intervall +2,89 bis +5,47.
  Gegenüber NERVA nur mit Wörtern +2,15 Punkte, +1,27 bis +3,10.
* Die [GELECTRA-Vergleiche](ENCODER.md) wurden nach dem ersten
  Öffnen des Ergebnisses ergänzt. Beide starten vom selben
  [vortrainierten Modell](https://huggingface.co/deepset/gelectra-base)
  und verwenden dieselben Lerntexte und Kategorien wie NERVA.
  Die Reihenfolge und der Startwert sind fest. Die Vorhersagen
  wurden getrennt aus gespeicherten Gewichten reproduziert.
  Der erste Lauf erreicht in Epoche vier 1 555 Entwicklungstreffer.
  NERVA liegt im strengen Test um 5,26 Punkte vorn.
* Im zweiten Lauf war die Lernrate über zwölf Epochen verteilt.
  Epoche elf gewann mit 1 701 Entwicklungstreffern. Dann bleiben
  streng 122 Fälle nur für NERVA und 202 nur für GELECTRA
  richtig. Differenz NERVA minus GELECTRA −2,83 Punkte, Intervall
  −4,10 bis −1,55. Offiziell −2,76 Punkte, −3,91 bis −1,55.
  Der Richtungswechsel zeigt, wie sehr die Trainingsdauer und
  ihr Lernratenplan das Urteil beeinflussen. Es gab pro Plan nur
  einen Start. Ein Vorteil durch Größe allein ist nicht ableitbar.

Auf denselben 512 vorab bestimmten strengen Fragen erzielte
NERVA D 423 Treffer, GELECTRA im längeren Lauf 430 und im
kurzen 379. Lokales Qwen2.5-Coder 7B erreichte mit allen
Kategorienamen 318, mit je einem Beispiel zusätzlich 340.
Vier bzw. drei unlesbare Kategorien zählten als Fehler.
NERVA sah im Unterricht 11 514 Beispiele, Qwen nur null oder
60 im Kontext. Diese Stichprobe erlaubt keine Aussage über
allgemeine Sprachleistung. Keine der Referenzantworten wurde
NERVA als Unterricht gegeben.

## 2 · Einzelne Korrekturen und bewegliche Gewichte

Nach der ersten Auswertung wurde an den 1 937 strengen
Entwicklungsfragen je einmal nachunterrichtet. Die ursprüngliche
Modellwahl hatte diese Fragen bereits verwendet. Die folgende
Diagnose betrachtet direkt danach im selben Zustand sowohl die
geübten als auch die ungeübten Fragen. Sie liefert keine neue
unabhängige Messung des gewählten Modells.

| Plätze | Alles speichern, geübt | Nur Abweichungen, geübt | Ungeübt, beide Verfahren |
| ---: | ---: | ---: | ---: |
| 0 | 1 604 | 1 604 | 2 289 |
| 32 | 1 610 | 1 636 | 2 289 |
| 128 | 1 628 | 1 732 | 2 289 |
| **256** | **1 653** | **1 860** | **2 289** |
| 512 | 1 704 | 1 937 | 2 289 |

Die 4 768 geprüften Adressen waren verschieden. Bei fester Basis
fehlten 333 richtige Zuordnungen. Der in Lean bewiesene Höchstwert
für exakte Ausnahmen ist hier 1 604 + min(333, Plätze).
Die bedingte Speicherung erreicht ihn bei jeder gemessenen Größe.
Bei 512 Plätzen belegt sie nur 333. Selbst eine Lockerung der
Ähnlichkeit auf 0,8 änderte auf ungeübten Fragen keine Wahl.
Die Kontrolle mit allen Lektionen hatte dabei bei 512 Plätzen
neun Aktivierungen auf ungeübten Fragen. Eine Aktivierung allein
belegt keine Änderung der Ausgabe.

In der [Zusatzprüfung](REGULATION.md) setzt die lokale Bremse je
aktivem Eingang den Faktor 1 / √(1 + bisherige Aktivierungen im
Unterricht) an. Die gleichmäßige Kontrolle verteilt deren Mittel
auf alle aktiven Eingänge. Im selben Ausgangszustand stimmen die
Summenänderungen auf dem Unterrichtsreiz in idealer Arithmetik
überein. Bereits nach einer Lektion können Teilreize Unterschiede
zeigen. „Verloren“ zählt richtige Antworten der ursprünglichen
Basis, die nun falsch sind. Neu gewonnene Treffer werden nicht
verrechnet.

| Lernregel | Alte richtig von 11 514 | Alt verloren | Geübt ohne Plätze | Geübt mit 256 Plätzen | Ungeübt von 2 831 | Dort gewonnen / verloren |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Eingefroren | 11 426 | 0 | 1 604 | 1 860 | 2 289 | 0 / 0 |
| Direkt | 11 032 | 414 | 1 858 | 1 891 | 2 235 | 89 / 143 |
| Gleichmäßig gebremst | 11 421 | 9 | 1 627 | 1 874 | 2 293 | 17 / 13 |
| Lokal gebremst | 11 426 | 2 | 1 630 | 1 876 | 2 293 | 8 / 4 |

Mit lokaler Bremse kamen auch zwei alte Treffer hinzu. Die
gleiche Gesamtzahl verdeckt den Austausch. Die beiden äußeren
Prüfmengen hatten mit und ohne 256 Plätze dieselben Treffer.
Die lokale Variante mit Speicher erwarb auf den neuen Lektionen
272 zuvor falsche Antworten ohne Verlust einer zuvor richtigen.
Die direkte Variante mit Speicher erwarb 311 und verlor 24.

## 3 · Wie stabil ist der Befund über andere Lernfolgen?

[Acht intern getrennte Aufteilungen](FOLDS.md) ausschließlich
des offiziellen Lernmaterials. Je sechs Gruppen für den Aufbau,
eine weitere für die späteren Lektionen und eine für die ungeübte
Prüfung. Jede normalisierte Wortfolge bleibt innerhalb einer
Gruppe. Jeder Text ist genau einmal ungeübter Prüffall. Die
alten Bestände überlappen sich, jeder Text kommt darin sechsmal
vor. Ihre 69 084 Antworten umfassen 68 672 zuvor richtige.
Die acht Verläufe sind keine unabhängigen Datensätze.

| Regel | Alt verloren | Alt gewonnen | Geübt ohne / mit 256 | Ungeübt von 11 514 | Ungeübt gewonnen / verloren |
| --- | ---: | ---: | ---: | ---: | ---: |
| Eingefroren | 0 | 0 | 9 348 / 11 398 | 9 309 | 0 / 0 |
| Direkt | 2 488 | 91 | 11 010 / 11 274 | 9 093 | 386 / 602 |
| Gleichmäßig gebremst | 23 | 17 | 9 505 / 11 412 | 9 338 | 69 / 40 |
| Lokal gebremst | 8 | 6 | 9 508 / 11 416 | 9 332 | 34 / 11 |

Die lokale Regel verliert in jeder Aufteilung weniger alte Treffer
als beide anderen veränderlichen Regeln. Auf ungeübten Fällen
gewinnt sie netto 3, 1, 5, 2, 5, 1, 3 und 3 Treffer. Der Gesamteffekt
beträgt +23 von 11 514, also +0,20 Prozentpunkte. Gleichmäßige
Dämpfung erreicht insgesamt +29, darunter ein Lauf mit −2. Die
Verteilung des Lernschritts scheint für den **Erhalt** nützlich.
Ob sie die Übertragung verbessert, bleibt offen.

**Vier Verluste trotz eingefrorener Basis.** Beim Wiederholen der
neuen Lektionen mit 256 genauen Plätzen wurden vier vorher richtige
Antworten falsch. In allen vier Fällen enthielt eine spätere Lektion
den buchstäblich identischen Text mit anderer Kategorie. Die letzte
Rückmeldung gewann. Unter den 11 514 Lernzeilen gibt es 11 267
verschiedene Originaltexte und 14 mehrdeutige Gruppen. Die Summe
aus Gruppengröße minus größter Klassenhäufigkeit beträgt 14.
So viele Fehler bleiben für jeden festen deterministischen Leser
dieser Texte mit einer Wahl unvermeidbar. Auch nach Zusammenfassung
nach Wort- und Wortpaarkanälen bleibt diese Untergrenze bei 14.
Von 116 offiziellen Prüffällen mit einer im Lernen vorkommenden
normalisierten Folge haben sieben eine dort nie dafür verwendete
Kategorie. Alle 116 sind von der strengen Prüfung ausgeschlossen.

## 4 · Gleiche Grundregel, verschiedene Speicherkapazitäten

Im [künstlichen Versuch](MEMORY.md) lernte die erste Stufe in jedem
der 32 Lose eine Zeilenregel aus 128 Paaren und beantwortete vor
A alle 256 Paare richtig. Mit A und B kommen je 16 Ausnahmen,
mit C acht Rücknahmen und acht neue Ausnahmen. Die Spalten A und B
zählen nur die acht bzw. 16 nach C gültigen Ausnahmen. C umfasst
alle 16 Änderungen. Das Minimum wurde je Zustand über die drei
Quoten gebildet und dann gemittelt. Die Gesamtsumme umfasst
32 × 256 Antworten nach C.

| Regel bei 24 Plätzen | Gesamt | A | B | C | Mittleres Minimum |
| --- | ---: | ---: | ---: | ---: | ---: |
| Nur Basis | 7 168 | 0 % | 0 % | 50 % | 0 % |
| Direkt ohne Plätze | 5 469 | 42,97 % | 54,30 % | 87,11 % | 40,43 % |
| Alles aufnehmen | 7 508 | 52,34 % | 0 % | 90,23 % | 0 % |
| Bei Belegung sperren | 7 870 | 100 % | 50 % | 87,11 % | 50 % |
| Älteste Bestätigung ersetzen | 7 936 | 0 % | 100 % | 100 % | 0 % |
| **Bedingt mit Zähler** | **7 916** | **52,34 %** | **69,92 %** | **100 %** | **50,78 %** |

Die Hauptbedingung gewinnt gegenüber unterschiedsloser Speicherung
in allen 32 Losen, im Mittel +4,98 Prozentpunkte, gepaartes
95-%-Intervall über Lose +4,85 bis +5,10. Die Alterskontrolle
erreicht die maximalen 248 Treffer je Los, verliert aber jede
weiterhin gültige alte Ausnahme. Mit Bestätigungszähler waren
diese nach A zu 100 % abrufbar, nach B und nach C zu 52,34 %.
Die 128 ursprünglich unterrichteten Fälle bleiben bei jeder
festen Basis vollständig erhalten. Die direkte Änderung erhält
64,58 %. Zählt man in A alle 48 unveränderten Fälle und in B
alle 64, beträgt das mittlere Minimum für die bedingte Variante
90,92 %. Gewöhnliche Fälle können Verluste von Ausnahmen verdecken.

| Bedingt mit Zähler | 8 Plätze | 16 Plätze | 24 Plätze | 32 Plätze | 64 Plätze |
| --- | ---: | ---: | ---: | ---: | ---: |
| Treffer von 8 192 | 7 409 | 7 660 | 7 916 | 8 152 | 8 192 |
| Fehlerfreie Endzustände von 32 | 0 | 0 | 0 | 5 | 32 |

## 5 · Die Reihenfolge entscheidet mit

Die ideale Ausnahmemenge enthält nach B und nach C jeweils 32
Schlüssel. Innerhalb von C kann die Zahl abweichen. Als
Zusatzprüfung wurde jeder der 16 Lehrschritte einzeln vermessen.
Die ersten beiden Reihenfolgen sind im ursprünglichen Protokoll
enthalten. Die beiden gezielt sortierten Folgen nutzen Vorwissen
über die Änderungen und dienen nur der Diagnose.

| Reihenfolge bei 32 Plätzen | Läufe mit Überlauf | Fehlerfreie Endzustände | Endfehler von 8 192 |
| --- | ---: | ---: | ---: |
| Ursprünglich | 31 | 5 | 40 |
| Umgekehrt | 23 | 11 | 36 |
| Freigaben zuerst | 0 | 32 | 0 |
| Aufnahmen zuerst | 32 | 0 | 122 |

Mit 33, 34, 35, 36 und 37 Plätzen gelingen in der ursprünglichen
Folge 21, 28, 29, 31 und 32 fehlerfreie Endzustände. Der größte
Bedarf dieser 32 Lose war 37. Von allen 12 870 möglichen
Reihenfolgen der acht Aufnahmen und acht Freigaben bleiben 1 430
ohne zusätzlichen Bedarf. Eine verlangt 40 Plätze. Diese Zählung
betrifft die ideal benötigten Plätze. Einen Überlauf kann das Netz
bis zum Ende verschmerzen, etwa wenn gerade eine später ohnehin
zurückgenommene Ausnahme verdrängt wurde. Die Aussage in Lean
betrifft die Darstellbarkeit nach jedem Anfangsstück.

## Was offen bleibt

Die Messungen isolieren die Platzanzahl im zweiten System,
die Verteilung von Gewichtsänderungen und den Einfluss der
Unterrichtsfolge. Sie isolieren weder den Einfluss der Größe
des Gesamtnetzes noch die Entstehung einer eigenen Hierarchie.
Die Wortmerkmale, zeitliche Trennung und Auswahlregeln wurden
vorgegeben. Besonders aussagekräftig wäre nun eine Prüfung, bei
der eine identische Anfrage nur mit früherem Kontext eindeutig
wird und das System selbst entscheidet, ob es nachfragen muss.
Dafür braucht es neue Fälle mit überprüfbarem Kontext und
gesonderte Messungen von Fehlentscheidungen und Rückfragen.
