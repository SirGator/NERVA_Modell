# Wie viel bleibt nach dem Wechsel der Sprache?

13. Dezember 2026 · [Versuchsplan](PLAN.md) · [Paarbildung](PAIRS.md) ·
[Anwendung](README.md) · [Wiederholung](REPRODUCE.md)

**Der Schutz oft benutzter Eingänge vermindert das Vergessen in beiden
Lernrichtungen.** Beim Wechsel von Deutsch zu Englisch gehen 33 von
2 504 zuvor richtigen Aufträgen verloren. Direktes Weiterlernen verliert
348. Umgekehrt sind es 18 statt 426 von 3 449. Das neue Lernen kostet
dafür 61 englische bzw. 40 deutsche Treffer gegenüber der direkten Regel.
Die stärkste Veränderung entsteht bei den Rollen im Satz.

## Was als Treffer zählt

Die Absicht, alle äußeren Rollen und beide Grenzen jeder Rolle müssen
genau stimmen. Bei einem Paar muss das **gleiche Modell** beide Fassungen
der gemeinsamen MTOP-Kennung gegen ihre jeweiligen Ziele vollständig
lösen. Alle 3 549 deutschen Testkennungen kommen unter den 4 386
englischen vor. Weitere 837 englische Aufgaben zählen zur Sprachquote.
Die beiden Richtungen nutzen dieselben Übersetzungen. Sie sind keine
unabhängigen Wiederholungen.

### Deutsch lernen, dann Englisch

| Verfahren | Deutsch von 3 549 | Früher richtig, jetzt falsch | Früher falsch, jetzt richtig | Englisch von 4 386 | Beide von 3 549 |
|---|---:|---:|---:|---:|---:|
| Vorher | 2 504 | 0 | 0 | 318 | 247 |
| Nur Wörterbuch erweitert | 2 502 | 2 | 0 | 327 | 253 |
| Direkt | 2 261 | 348 | 105 | 3 427 | 2 083 |
| Gleichförmig | 2 261 | 348 | 105 | 3 427 | 2 083 |
| **Lokal** | **2 512** | **33** | **41** | **3 366** | **2 262** |
| Alte Eingänge gesperrt | 2 501 | 22 | 19 | 3 218 | 2 167 |
| Direkt mit Wiederholung | 2 321 | 290 | 107 | 3 434 | 2 146 |
| Lokal mit Wiederholung | 2 506 | 43 | 45 | 3 372 | 2 257 |

### Englisch lernen, dann Deutsch

| Verfahren | Englisch von 4 386 | Früher richtig, jetzt falsch | Früher falsch, jetzt richtig | Deutsch von 3 549 | Beide von 3 549 |
|---|---:|---:|---:|---:|---:|
| Vorher | 3 449 | 0 | 0 | 165 | 154 |
| Nur Wörterbuch erweitert | 3 449 | 0 | 0 | 280 | 265 |
| Direkt | 3 150 | 426 | 127 | 2 502 | 2 143 |
| Gleichförmig | 3 150 | 426 | 127 | 2 502 | 2 143 |
| **Lokal** | **3 454** | **18** | **23** | **2 462** | **2 279** |
| Alte Eingänge gesperrt | 3 452 | 7 | 10 | 2 440 | 2 257 |
| Direkt mit Wiederholung | 3 236 | 337 | 124 | 2 505 | 2 192 |
| Lokal mit Wiederholung | 3 444 | 31 | 26 | 2 456 | 2 262 |

### Größe und Unsicherheit des Unterschieds

Verglichen wird lokal gegen direkt, jeweils ohne Wiederholung.
Intervalle in Prozentpunkten aus 4 000 paarweisen Wiederziehungen von
Gruppen gleicher normalisierter Fragen. Bei den Paaren werden die 3 531
deutschen Gruppen gemeinsam mit ihren Übersetzungen gezogen. Die
Intervalle beschreiben die Streuung über Fragen für diese festen
Modelle. Sie erfassen keine anderen Initialisierungen, Lehrfolgen
oder Sprachpaare.

| Richtung | Frühere Sprache | Neue Sprache | Beide richtig | Neu gewonnene / verlorene Paare |
|---|---:|---:|---:|---:|
| DE → EN | +7,07 [5,92 bis 8,17] | −1,39 [−2,19 bis −0,62] | +5,04 [3,90 bis 6,18] | 301 / 122 |
| EN → DE | +6,93 [5,93 bis 7,94] | −1,13 [−1,97 bis −0,25] | +3,83 [2,76 bis 4,93] | 261 / 125 |

Die lokalen Leser lösen mehr alte Aufträge als vor dem Sprachwechsel.
Die Nettozunahmen von 8 bzw. 5 liegen innerhalb der Unsicherheit des
Vergleichs mit dem jeweiligen Startstand. Die einzelnen Verluste
bleiben bestehen. Auf der strengeren Teilmenge kommt jede Wortfolge
nur einmal vor und fehlt in beiden Trainings- und Entwicklungsbeständen.
Deutsch zuerst ergibt dort 2 368 statt 2 118 von 3 399 alten und
3 248 statt 3 309 von 4 259 neuen Treffern. Englisch zuerst ergibt
3 337 statt 3 038 alte und 2 319 statt 2 358 neue Treffer.

## Auswahl, Kontrolle und Aufwand

Jeder Leser lernt im zweiten Abschnitt acht Durchgänge über dieselben
neuen Beispiele. Die Kontrollvarianten mit Wiederholung erhalten jeweils
2 048 zusätzliche Vorlagen pro Stufe. Die Reihenfolge der neuen
Beispiele bleibt erhalten. Die starre Sperre blockiert bei Deutsch als
Start 1 160 Absichts- und 77 Pfadkorrekturen, bei Englisch 56 und 47.
In der direkten, lokalen und gleichförmigen Variante waren alle nötigen
Schritte möglich und keine Kappung wirksam. Daher fällt die
gleichförmige Kontrolle in exakter Rechnung mit der direkten zusammen.
Ihre gespeicherten Gleitkommawerte haben verschiedene Prüfsummen,
ihre Antworten auf Entwicklung und Test sind identisch.

Gewählt wurde die höchste mittlere vollständige Trefferquote der beiden
Sprachen auf Entwicklung. Die Sprachquoten erhalten gleiches Gewicht.

| Lernregel | DE → EN | EN → DE |
|---|---:|---:|
| Direkt und gleichförmig | 68,09 % | 68,75 % |
| Lokal | **70,09 %** | **71,09 %** |
| Gesperrt | 68,48 % | 70,75 % |
| Direkt mit Wiederholung | 69,12 % | 69,43 % |
| Lokal mit Wiederholung | 69,91 % | 70,57 % |

Für die lokale Regel wurden 1 211 deutsche und 1 642 englische
Entwicklungsfragen richtig beantwortet, in Gegenrichtung 1 174 und
1 732. Die Nenner betragen 1 815 und 2 235.

| Größe | Deutsch zuerst | Englisch zuerst |
|---|---:|---:|
| Alte Sätze / Wörter im Unterricht | 13 424 / 106 963 | 15 667 / 119 161 |
| Neue Sätze / Wörter im Unterricht | 15 667 / 119 161 | 13 424 / 106 963 |
| Alte Eingangsadressen für Absicht / Rollen | 72 249 / 187 200 | 63 546 / 187 200 |
| Erweiterte Adressen für Absicht / Rollen | 103 154 / 322 895 | 103 154 / 323 669 |
| Lokale Kontakte für Absicht / Rollen nachher | 1 045 643 / 2 624 270 | 1 029 461 / 2 616 768 |

Die Zählung umfasst gespeicherte vorzeichenbehaftete Kontaktwerte.
Die Zahl tatsächlich belegter Kontakte darf sich beim Lernen ändern.
Gleiche Ausgangslage und Adresskapazität ermöglichen den Vergleich der
Regeln. Dies ist keine Skalierungsreihe über die Zahl der Neuronen.

## Was die Sperre schützt

Die aktive Adressfolge beider Stufen wurde mit der des erweiterten,
noch untrainierten Wörterbuchs verglichen. Die Übergangseingänge
stimmten überein. Verglichen wurden Prüfsummen der Eingangsfolgen,
dazu die höchsten aktiven Adressen. Auf den geschützten Fällen wurde
auch die Eingangsfolge unter der Sperre geprüft.

| Frühere Sprache | Gleiche Eingänge | Davon unter Sperre geändert | Andere Eingänge | Davon unter Sperre geändert | Änderungen trotz bekannter Wörter |
|---|---:|---:|---:|---:|---:|
| Deutsch | 1 720 | 0 | 1 829 | 85 | 42 von 2 532 |
| Englisch | 2 724 | 0 | 1 662 | 31 | 14 von 3 524 |

Wörter können bekannt sein und zusätzliche Kombinationen aktivieren.
Die weiche lokale Regel lässt auch auf den 1 720 bzw. 2 724 identisch
kodierten Fällen Änderungen zu. Dort verliert sie 4 bzw. 5 frühere
Treffer. Der Satz `universal_guard` in NERVA_Math charakterisiert den
Schutz einer linearen Messung unter beliebigen Korrekturrichtungen.
`changed_input_counterexample` widerlegt die Übertragung dieser
Garantie auf beliebig geänderte Eingänge.

## Ergänzende Diagnose nach dem Haupttest

### Tausch der beiden Lesestufen

Die [Kreuzung](CROSS.md) verwendet dieselben gespeicherten Kontakte in
anderer Kombination. Der Rollenleser sieht den tatsächlichen Vorschlag
der jeweils vorgeschalteten Absichtsstufe. Bei identischem Vorschlag
müssen die Angaben mit der jeweiligen ungetauschten Fassung übereinstimmen.

| Absicht | Rollen | DE → EN deutsch / englisch / beide | EN → DE deutsch / englisch / beide |
|---|---|---:|---:|
| Direkt | Direkt | 2 261 / 3 427 / 2 083 | 2 502 / 3 150 / 2 143 |
| Lokal | Direkt | 2 270 / 3 429 / 2 094 | 2 504 / 3 152 / 2 149 |
| Direkt | Lokal | 2 497 / 3 368 / 2 247 | 2 462 / 3 450 / 2 274 |
| Lokal | Lokal | 2 512 / 3 366 / 2 262 | 2 462 / 3 454 / 2 279 |

Bei direkter Absichtsstufe gewinnt die lokale Rollenstufe 164 bzw.
131 Paare. Bei lokaler Absichtsstufe sind es 168 bzw. 130. Die
Wechselwirkung der beiden Änderungen beträgt +4 bzw. −1 Paare.
Der wichtigste Unterschied liegt damit beim Lesen der Angaben.

Mit externer Sprachwahl und zwei getrennten einsprachigen Modellen
sind 2 504 deutsche, 3 449 englische und 2 299 beidseitige Lösungen
möglich. Die gemeinsamen lokalen Leser liegen 37 bzw. 20 Paare
dahinter. Bei der deutschen Aufgabe erreichte das [früher separat
angepasste GELECTRA](../role_feedback/RESULTS.md) 2 622 vollständige
Treffer. Der deutsch gestartete Leser liegt 110 darunter. Der Vergleich
mit GELECTRA enthält keinen Sprachwechsel. Ein Vergleich mit heutigen
universellen Sprachmodellen steht aus.

### Schwächerer Schutz der Rollen

Der [Zusatzversuch](TIMESCALE.md) zählt 16 frühere Aktivierungen
als eine Nutzung. Die Absichtsstufe bleibt gleich. Die mittlere
Entwicklungsquote bevorzugt den gröberen Zähler in beiden Richtungen.
Die ursprüngliche Auswahl und die Standardeinstellung bleiben davon
getrennt.

| Richtung | Deutsche Treffer | Englische Treffer | Beide | Verlorene / gewonnene alte Treffer gegenüber dem Start |
|---|---:|---:|---:|---:|
| DE → EN | 2 497 | 3 404 | 2 272 | 64 / 57 |
| EN → DE | 2 473 | 3 444 | 2 287 | 57 / 52 |

Gegenüber dem stärkeren lokalen Schutz sind das 38 bzw. 11 zusätzliche
Treffer in der neu gelernten Sprache. Darunter sind auch neue Fehler.
Bei Deutsch zuerst werden auf Englisch 91 Aufträge dazugewonnen und
53 verloren. Die Veränderungen der Paarquote um +0,28 Punkte
[−0,25 bis +0,84] und +0,23 Punkte [−0,31 bis +0,76] erlauben keine
sichere Rangfolge. Die alten Verluste steigen in beiden Richtungen
deutlich. Mit `--schwaecher` lässt sich diese Einstellung untersuchen.

### Freie Texteingabe

Das erste Abfrageprogramm trennte Wörter über einen regulären Ausdruck.
Die [ergänzte Eingangsstufe](BOUNDARIES.md) lernt aus Wortgrenzen der
Trainingssätze ohne Absichten oder Rollen. Die Entwicklungswahl
bevorzugte sie in beiden Richtungen vor und nach dem Wechsel.
Bewertet wurden sämtliche 7 935 Testtexte je Stand. Die Angaben müssen
an den gleichen Zeichenpositionen beginnen und enden wie im Original
nach NFC-Normalisierung.

| Nach dem Wechsel | Einfache Trennung, vollständige Wortfolgen | Gelernte Trennung, vollständige Wortfolgen | Einfache Trennung, ganze Aufträge | Gelernte Trennung, ganze Aufträge |
|---|---:|---:|---:|---:|
| DE → EN, Deutsch | 3 533 | 3 549 | 2 509 | 2 512 |
| DE → EN, Englisch | 3 798 | 4 384 | 3 290 | 3 366 |
| EN → DE, Deutsch | 3 533 | 3 549 | 2 459 | 2 462 |
| EN → DE, Englisch | 3 798 | 4 385 | 3 389 | 3 454 |

Auf Englisch gewinnt der Zeichenleser 84 bzw. 70 ganze Aufgaben und
verliert 8 bzw. 5. Mit schwächerem Rollenschutz ergibt freie Eingabe
ebenfalls dieselben Gesamtzahlen wie die vorgegebenen Wortgrenzen.
Übereinstimmende Gesamtzahlen bedeuten keine Garantie für jede Eingabe.
Der Zusatz ist eine Antwort auf bereits beobachtete Fehler. Die
Übertragung auf andere Schreibweisen, Domänen und Dialoge bleibt offen.

## Prüfungen

* Der vollständige Ablauf reproduzierte in jeder Richtung 49 Dateien
  bytegleich, darunter Unterricht, Gewichtszustände, Vorhersagen,
  gewählte Einstellung, SQLite-Index und Auswertungen.
* Der direkte Aufbau beider einsprachiger Modelle aus MTOP unter dem
  neueren Kern 947480fc und der Modellbasis 756d0e17 reproduzierte die
  früheren Zustände, Wortgruppen, Faltungen und Zähler. Die Kernänderung
  zwischen diesen Ständen betrifft eine getrennte sensorische Spur.
* NERVA_Math prüft 30 Sätze in `Research.Model.ContinualReader`.
  Der ausführbare Prüfer bestätigte pro Richtung alle 27 Zeilen der
  Nachzählung. Doppelte Paarungsnummern und veränderte Antworten
  unter der Sperre bei identischen Eingängen wurden in den absichtlich
  beschädigten Dateien zurückgewiesen.
* Diese Versuche belegen eine Fähigkeit beim überwachten Weiterlernen
  in zwei verwandten Auftragsbeständen. Sie reichen weder für einen
  Nachweis verlustfreien Lernens noch für die Behauptung, dass allein
  neuronale Masse oder eine einzelne Regel allgemeine Intelligenz erzeugt.
