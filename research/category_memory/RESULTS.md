# Wann helfen selbst gelernte Wortgruppen?

13. Dezember 2026 · [Anwendung](README.md) · [Wiederholen](REPRODUCE.md)

**Der größere Teil des MTOP-Zuwachses kommt bereits mit dem erweiterten
Wortumfeld.** Von 32 zusätzlichen vollständigen Treffern gegenüber dem
alten Leser bleiben bei gleichem Wortumfeld fünf als Differenz für
die Gruppen. Auf MASSIVE verlieren die Gruppen bei demselben Vergleich
einen Treffer. Die Zahl der verfügbaren Neuronen allein erklärt
diese Unterschiede nicht. Einen allgemeinen Nutzen der Gruppen für
die Ausgabe konnten wir nicht zeigen.

## 1. Ganze Aufträge bei gleicher Gewichtung

Ein vollständiger äußerer Treffer verlangt die richtige Hauptabsicht,
jede Rolle und beide Grenzen jeder Angabe. Für die Zählung ganzer
Bäume gilt die [bisherige Normalisierung](../segment_memory/RESULTS.md)
samt Blattwerten und wiederholten Angaben. Die Reihenfolge zwischen
Geschwistern spielt dabei keine Rolle. Die deutsche MTOP-Auswertung
verwendet zunächst die Wortgrenzen des Datensatzes. MASSIVE hat in
diesem Versuch nur eine äußere Ebene.

[Vor dem Gruppentraining festgelegter Vergleich](PLAN.md).
Der Zusatzleser und die bisherigen beiden Richtungen erhalten
je die Hälfte des Gewichts. Vor der Mischung wird der Kanal
„außerhalb“ im Zusatzleser um 0,125 abgesenkt. Die Hauptabsicht
bleibt für alle NERVA-Varianten gleich. Ganz unten steht die
getrennt trainierte Referenz.

| Leser | MTOP außen von 3 549 | MTOP ganze Bäume | Davon verschachtelt von 264 | MASSIVE außen von 2 974 |
|---|---:|---:|---:|---:|
| Bisher | 2 514 | 2 468 | 129 | 1 856 |
| Zusätzliches Wortumfeld | 2 541 | 2 492 | 131 | 1 850 |
| Wortumfeld und Gruppen | 2 546 | 2 496 | 133 | 1 849 |
| Vertauschung 17011 | 2 528 | 2 481 | 131 | 1 864 |
| Vertauschung 17012 | 2 536 | 2 487 | 132 | 1 852 |
| Vertauschung 17013 | 2 525 | 2 479 | 132 | 1 853 |
| Auswahl auf Entwicklung | 2 519 | 2 473 | 129 | 1 850 |
| GELECTRA außen | 2 622 | 2 574 | 147 | 1 861 |

Die [GELECTRA-Referenz](../role_feedback/REPRODUCE.md) stammt aus den
früheren Läufen. Für ganze Bäume verwendet sie anschließend dieselbe
Verbindung getrennter Angaben und denselben inneren NERVA-Leser.
Das ist ein Vergleich für zwei eng umrissene Aufgaben. Eine Gleichheit
mit heutigen allgemeinen Sprachmodellen lässt sich daraus nicht ableiten.

In den Kontrollen wird jedes Gruppenpaar nur mit einem gleich häufigen
Wort vertauscht. Das erhält die Anzahl der Vorkommen pro Paar und die
Zahl der Eingänge. Auf MTOP haben alle vier Gruppenleser 187 200
Eingänge. Das Modell mit gelernten Gruppen belegt 1 605 110 Kontakte,
die Vertauschungen 1 680 676 bis 1 694 329. Auf MASSIVE sind es bei
186 896 Eingängen 1 427 857 gegenüber 1 495 303 bis 1 497 202.
Der reine Wortleser hat jeweils 36 000 Eingänge weniger. Alle neuen
Leser sehen dieselben acht Durchgänge durch den jeweiligen Korpus.
Die tatsächlich belegten Kontakte hängen von den Beispielen ab.

| Äußerer Vergleich | Gewinne | Verluste | Differenz in Prozentpunkten | 95-%-Intervall |
|---|---:|---:|---:|---:|
| MTOP Gruppen gegen Wortumfeld | 41 | 36 | +0,141 | −0,339 bis +0,621 |
| MTOP Gruppen gegen Mittel der Vertauschungen | 136 | 87 | +0,460 | +0,047 bis +0,875 |
| MASSIVE Gruppen gegen Wortumfeld | 24 | 25 | −0,034 | −0,503 bis +0,404 |
| MASSIVE Gruppen gegen Mittel der Vertauschungen | 69 | 91 | −0,247 | −0,663 bis +0,158 |

Bei den Vertauschungen zählen Gewinne und Verluste über drei Vergleiche
pro Satz. Die Differenz mittelt über die drei festen Vertauschungen.
Für jedes Intervall wurden 4 000-mal ganze Gruppen gleich normalisierter
Fragen mit Zurücklegen gezogen. Alle Versionen einer Frage bleiben
zusammen. Die Intervalle beschreiben die Streuung über Fragen bei
gegebenen Modellen. Sie enthalten keine Streuung über neue Trainingsläufe
oder neue Vertauschungen. Mehrere Vergleiche, schon bekannte Testmengen
und nur drei Vertauschungen begrenzen die Aussagekraft.

Unter Ausschluss schon bekannter normalisierter Fragen und weiterer
Wiederholungen bleiben 3 399 MTOP- und 2 831 MASSIVE-Fragen. Der
bisherige Leser trifft 2 371 und 1 732, das Wortumfeld 2 397 und
1 726, die Gruppen 2 402 und 1 725. Die Mikro-F1 der einzelnen Rollen
auf allen Fragen beträgt bei den Gruppen 84,38 und 75,55 Prozent.

## 2. Auswahl für die Anwendung

* Auf MTOP treffen beide neuen Leser bei ihrer jeweils besten Einstellung
  1 250 von 1 815 Entwicklungsfragen. Der Vorrang des einfacheren Lesers
  wählt das Wortumfeld mit 25 Prozent Anteil und +0,125 Verschiebung.
  Im Test gewinnt diese Wahl gegenüber dem bisherigen Leser 33 Fragen
  und verliert 28. Gegen GELECTRA fehlen 103 vollständige Treffer.
* Auf MASSIVE gewinnt der Gruppenleser mit 1 312 von 2 033 auf Entwicklung,
  25 Prozent Anteil und unverändertem Kanal „außerhalb“. Im Test gewinnt
  diese Wahl 17 Fragen und verliert 23 gegenüber dem bisherigen Leser.
  Zu GELECTRA fehlen elf Treffer. Die ältere Anwendung bleibt verfügbar.

Der Index reproduzierte in allen 6 523 Fällen pro Variante die gesicherten
äußeren Markierungen für `auswahl`, `gruppen` und `situation` sowie auf
MTOP die jeweiligen Bäume. Bei freier Eingabe ändern sich in 16 MTOP-Sätzen
die Wortgrenzen. Die Zahl der exakten Bäume sinkt bei diesen drei
Varianten von 2 473 auf 2 466, von 2 496 auf 2 490 und von 2 482 auf
2 475. Bei MASSIVE bleibt die Worttrennung gleich.

## 3. Neue Wörter vorübergehend einordnen

[Nachversuch](CONTEXT.md) mit der je Korpus auf Entwicklung gewählten
Gewichtung des Gruppenlesers. Auf MTOP beträgt die Verschiebung dabei
−0,25. Verglichen werden hier nur Fragen mit mindestens einem im
Training fehlenden Wort. Für alle übrigen Fragen blieben die äußeren
Antworten gleich.

| Fragen | Fehlende Kennung belassen | Gruppe aus dem Satz | Um die halbe Gruppenanzahl verschoben | Gewinne / Verluste gegen fehlende Kennung |
|---|---:|---:|---:|---:|
| MTOP, 1 017 | 610 | 611 | 608 | 4 / 3 |
| MASSIVE, 838 | 358 | 363 | 361 | 8 / 3 |

Die Intervalle in Prozentpunkten reichen von −0,394 bis +0,591 und
von −0,119 bis +1,432. Auf Entwicklung gewann das Ergänzen neuer
Wörter bei MTOP einen Treffer und verlor bei MASSIVE vier. Das
Ersetzen aller Wörter senkte die Zahl von 1 250 auf 1 233 bzw.
von 1 312 auf 1 296. Der aktuelle Satz allein kann das gesammelte
Umfeld also in diesem Versuch nur eingeschränkt ersetzen.

## 4. Großschreibung im Zusatzleser

[Zusatzkontrolle](CASE.md). Nur die Eingänge für Wortformen des
Zusatzlesers ändern sich. Das betrifft 10 933 Wortpositionen in
3 538 MTOP-Testfragen. Im deutschen MASSIVE-Datensatz änderte sich
in keiner der drei Teilmengen ein Formmerkmal.

| MTOP | Wortumfeld außen | Gruppen außen | Wortumfeld Baum | Gruppen Baum |
|---|---:|---:|---:|---:|
| Originale Schreibung | 2 541 | 2 546 | 2 492 | 2 496 |
| Nur bei Abfrage klein | 2 437 | 2 452 | 2 391 | 2 407 |
| Auch beim Training klein | 2 517 | 2 522 | 2 468 | 2 474 |

Mit Großschreibung gewinnt der Gruppenleser gegenüber dem durchgängig
klein trainierten Leser 35 und verliert elf Anfragen. Der Unterschied
beträgt +0,676 Prozentpunkte mit Intervall +0,310 bis +1,044.
Beim Wortumfeld sind es 47 Gewinne und 23 Verluste. Damit gilt der
Nettoabstand von fünf Treffern zwischen Gruppen und Wortumfeld unter
beiden passenden Trainingsbedingungen. Die Schreibung erklärt einen
Teil des MTOP-Gewinns. Welche weiteren Unterschiede der Korpora
entscheidend sind, bleibt offen.

## 5. Grenze der einzelnen Wortentscheidung

[Diagnoseplan](BOUND.md). Diese Zeilen zählen Wortpositionen.
Ein Ziel ist „außerhalb“, der Beginn oder die Fortsetzung einer
bestimmten Rolle. Wenn der Leser nur einen Eingabeschlüssel sieht,
kann er für diesen Schlüssel höchstens die Häufigkeit des häufigsten
Ziels erreichen. Addiert über alle Schlüssel ist die Schranke exakt
erreichbar. Sie darf alle Testziele kennen. Daneben steht die wirkliche
Übertragung einer nur aus dem Training gebildeten Tabelle. Fehlt ein
Eintrag, antwortet sie „außerhalb“.

| Einziger Schlüssel | MTOP Grenze von 28 070 | MTOP Übertragung | MASSIVE Grenze von 19 490 | MASSIVE Übertragung |
|---|---:|---:|---:|---:|
| Immer gleich | 16 392 | 16 392 | 15 348 | 15 348 |
| Gruppe aus 32 Zellen | 17 362 | 17 352 | 15 382 | 15 380 |
| Gruppe aus 128 Zellen | 18 952 | 18 845 | 15 663 | 15 642 |
| Beide, erste Zuordnung | 20 137 | 19 766 | 16 522 | 16 311 |
| Beide, Schritt 16 | 19 370 | 19 114 | 15 911 | 15 787 |
| Beide, bis zum Stillstand | 19 357 | 19 095 | 16 010 | 15 884 |
| Normalisiertes Wort | 23 437 | 21 535 | 18 119 | 17 243 |
| Wort mit beiden Nachbarn | 27 662 | 20 438 | 19 381 | 16 432 |
| Vollständiger Satz mit Position | 28 070 | 16 525 | 19 490 | 15 410 |

Auf MTOP bleiben allein mit dem Gruppenpaar nach Schritt 16
mindestens 8 700 Fehler. Unter 567 beobachteten Paaren einschließlich
der Kennung für unbekannte Wörter kommen 315 mit unterschiedlichen
Zielen vor. Das Einzelwort lässt mindestens 4 633 Fehler übrig,
mit beiden Nachbarn sind es 408. Doch 13 354 der Dreierfolgen an
Testpositionen haben im Training keinen Eintrag. Auf MASSIVE fehlen
11 018. Ein feinerer Schlüssel kann also mehr unterscheiden und bei
direktem Nachschlagen dennoch weniger übertragen. Bei MTOP fehlte
auch die Zielrolle `RECIPES_TIME_PREPARATION` im Unterricht. Sie
erhielt für die Auswertung eine zusätzliche Nummer.

Diese Rechnung wendet die vorhandenen Lean-Sätze
`Research.Grounding.hits_le_ceiling`, `ceiling_attained` und
`projection_bound` an. Die konkrete Zählung in [Python](bound.py)
prüft das Erreichen der Schranke und die Ordnung unter Verfeinerung.
Sie betrachtet jede Wortposition unabhängig. Die Schranke eines
Einzelschlüssels gilt nicht für die gemeinsame Pfadsuche mit
zusätzlichen Eingängen.

## 6. Was ändert sich während der Gruppenbildung?

Die erste Stufe erhielt 13 424 MTOP- und 11 514 MASSIVE-Trainingssätze
getrennt voneinander. Jeder der 8 950 bzw. 7 274 Worttypen behielt
mindestens einen aktiven Eingang. Insgesamt entstanden 19 216
bzw. 16 553 unterschiedliche Eingänge. Alle 32 und 128 Zellen
blieben am Ende belegt.

| Korpus und Zellen | Interner Wert anfangs | Nach 16 Schritten | Wechsel im nächsten Schritt | Schritte bis Stillstand | Wechsel insgesamt |
|---|---:|---:|---:|---:|---:|
| MTOP 32 | 29 849,6 | 38 549,1 | 7 | 22 | 7 912 |
| MTOP 128 | 34 965,1 | 45 768,0 | 3 | 26 | 7 585 |
| MASSIVE 32 | 27 521,5 | 32 788,4 | 2 | 21 | 5 537 |
| MASSIVE 128 | 30 939,6 | 38 432,1 | 5 | 37 | 5 819 |

Der Wert summiert die Längen der Kontaktvektoren der einzelnen
Gruppen. Unter den [formalen Bedingungen](README.md#formale-reichweite)
steigt er bei jedem Wechsel streng. Lean hat alle vier Verläufe
von den aktiven Eingängen bis zur letzten unveränderten Zuteilung
nachgerechnet. Der Hauptversuch verwendet durchgehend Schritt 16.

Im [Lernzeitvergleich](STAGES.md) lernte der Rollenleser für jeden
Stand erneut aus denselben Beispielen. Die Tabelle zeigt die Zahl
besetzter Paare unter den Trainingswörtern und die belegten Kontakte
im Zusatzleser. Der mittlere Stand reproduzierte in beiden Korpora
die gespeicherten Modelle bytegenau.

| Korpus und Stand | Gruppenpaare | Kontakte | Ganze äußere Aufträge | Ganze Bäume |
|---|---:|---:|---:|---:|
| MTOP anfangs | 1 547 | 1 642 597 | 2 541 | 2 494 |
| MTOP nach 16 | 982 | 1 605 110 | 2 546 | 2 496 |
| MTOP stabil | 982 | 1 597 209 | 2 534 | 2 485 |
| MASSIVE anfangs | 1 451 | 1 457 237 | 1 849 | entfällt |
| MASSIVE nach 16 | 866 | 1 427 857 | 1 849 | entfällt |
| MASSIVE stabil | 862 | 1 426 297 | 1 843 | entfällt |

| Äußerer Vergleich | Gewinne | Verluste | Differenz in Prozentpunkten | 95-%-Intervall |
|---|---:|---:|---:|---:|
| MTOP 16 gegen anfangs | 43 | 38 | +0,141 | −0,367 bis +0,621 |
| MTOP stabil gegen anfangs | 33 | 40 | −0,197 | −0,704 bis +0,282 |
| MTOP stabil gegen 16 | 6 | 18 | −0,338 | −0,619 bis −0,085 |
| MASSIVE 16 gegen anfangs | 21 | 21 | 0,000 | −0,437 bis +0,405 |
| MASSIVE stabil gegen anfangs | 19 | 25 | −0,202 | −0,640 bis +0,235 |
| MASSIVE stabil gegen 16 | 4 | 10 | −0,202 | −0,471 bis +0,034 |

Die stabile Zuordnung erreicht bei MTOP dieselbe Anzahl besetzter
Paare wie Schritt 16 und dennoch zwölf vollständige Aufträge weniger.
Auch der Test der verschachtelten Bäume fällt von 133 auf 131.
Die interne Verbesserung erzwingt somit keine Verbesserung der
Aufgabenausgabe. Ein allgemein optimaler Abbruchzeitpunkt wurde
hier nicht ermittelt.

## 7. Woher kommen die geänderten Antworten?

Beim [Tausch der Wörterbücher](DRIFT.md) steht A für die Zuordnung
nach Schritt 16, B für die stabile Zuordnung. Der erste Buchstabe
bezeichnet das Training des Rollenlesers, der zweite das Wörterbuch
bei der Abfrage. Die 40 veränderten MTOP-Worttypen betreffen 184
Wortpositionen in 177 Fragen. Auf MASSIVE sind es 93 Worttypen
an 394 Positionen in 358 Fragen.

| Ganze äußere Treffer | Fragen | AA | AB | BA | BB | Veränderte Antworten AA zu BB | Gewinne / Verluste |
|---|---:|---:|---:|---:|---:|---:|---:|
| MTOP, alle | 3 549 | 2 546 | 2 544 | 2 538 | 2 534 | 60 | 6 / 18 |
| MTOP, unveränderte Wortgruppen | 3 372 | 2 422 | 2 422 | 2 413 | 2 413 | 56 | 6 / 15 |
| MTOP, neu zugeordnetes Wort | 177 | 124 | 122 | 125 | 121 | 4 | 0 / 3 |
| MASSIVE, alle | 2 974 | 1 849 | 1 849 | 1 842 | 1 843 | 42 | 4 / 10 |
| MASSIVE, unveränderte Wortgruppen | 2 616 | 1 616 | 1 616 | 1 609 | 1 609 | 35 | 3 / 10 |
| MASSIVE, neu zugeordnetes Wort | 358 | 233 | 233 | 233 | 234 | 7 | 1 / 0 |

In Sätzen mit unveränderten Gruppen erzeugt der Wörterbuchtausch
bei gleichem Leser stets genau dieselbe Ausgabe. Trotzdem verändert
sich nach dem erneuten Training in 56 bzw. 35 dieser Sätze die
Markierung. Einige Änderungen führen von einer falschen Antwort
zu einer anderen falschen Antwort. Neun der zwölf netto verlorenen
MTOP-Treffer gehen auf diese Sätze zurück. Auf MASSIVE stehen
sieben verlorene Treffer dort einem gewonnenen Treffer in den
übrigen Sätzen gegenüber.

Das ist eine Wirkung des neu unterrichteten Lesers einschließlich
der ausgewählten Eingangskanäle. Jeder Stand wurde von vorn mit
denselben Sätzen trainiert. Der Versuch misst die Empfindlichkeit
gegenüber veränderten Trainingsmerkmalen. Dass ein laufendes Netz
beim Weiterlernen etwas vergisst, ist damit nicht belegt.

## 8. Was verändert sich im neu trainierten Leser?

Im [Kontaktvergleich](CONTACTS.md) stammen zunächst alle Kontakte
aus A. In jeder Zeile werden die genannten Teile aus B eingesetzt.
Das Wörterbuch bei der Abfrage bleibt A. Für die verwendeten 3 372
MTOP- und 2 616 MASSIVE-Sätze liefern beide Wörterbücher genau
dieselbe Folge von Gruppen. „Wort“ umfasst auch Form-, Häufigkeits-
und Absichtshinweise. „Gruppe“ enthält die Auswahl und die Kontakte
der 36 000 zusätzlichen Gruppenkanäle. „Übergang“ bezeichnet die
Kontakte zwischen aufeinanderfolgenden Rollenmarkierungen.

„Getroffen“ zählt ganze richtige Aufträge. „Wie B“ zählt unter den
56 bzw. 35 geänderten Ausgaben, wie oft eine Mischung exakt die neue
Markierung reproduziert. Die neue Markierung kann selbst falsch sein.

| Aus B übernommen | MTOP getroffen | Wie B von 56 | MASSIVE getroffen | Wie B von 35 |
|---|---:|---:|---:|---:|
| Keine Kontakte | 2 422 | 0 | 1 616 | 0 |
| Übergang | 2 422 | 9 | 1 615 | 8 |
| Gruppe | 2 421 | 24 | 1 615 | 9 |
| Gruppe und Übergang | 2 418 | 25 | 1 615 | 13 |
| Wort | 2 420 | 28 | 1 611 | 22 |
| Wort und Übergang | 2 417 | 30 | 1 612 | 25 |
| Wort und Gruppe | 2 411 | 46 | 1 611 | 32 |
| Alle Kontakte | 2 413 | 56 | 1 609 | 35 |

Für 13 der 56 MTOP- und sieben der 35 MASSIVE-Änderungen reproduziert
kein einzeln übernommener Teil die neue Antwort. Bei drei bzw. einer
Änderung gelingt es unter den acht geprüften Varianten nur mit allen
drei Teilen. Die einzelnen Trefferzahlen überlappen sich. Das
Wortverzeichnis und die Adressen der Übergänge sind in beiden Ständen
gleich. Bei den Gruppen kann auch die Kanalauswahl wechseln.

**Folgerung für das kontinuierliche Lernen.** Ein Test auf Stabilität
sollte auch alte Sätze prüfen, deren Eingangsgruppen unverändert sind.
Es reicht in diesem Versuch nicht, beim Ausbau der ersten Stufe nur
deren Zuordnungen zu kontrollieren. Für einen direkten Vergessenstest
müsste ein gelernter Zustand beim weiteren Unterricht erhalten bleiben.
Die Wirkung einer Schutzregel auf alte und neue Aufträge bleibt offen.

## Prüfstand

Die zwei vollständigen Wiederholungen reproduzierten je 27 Dateien
bytegenau. Der Vergleich der acht Kontaktmischungen stellte an beiden
Enden die zuvor gesicherten Antworten wieder her. 99 Python-Tests
der beteiligten Versuche einschließlich der lokalen Werkzeuge
bestanden. Die 30 neuen Sätze des Lean-Moduls wurden mit
`#print axioms` geprüft. Der vollständige Prüflauf des Mathematikprojekts
und die unabhängige Nachrechnung der vier Gruppierungsfolgen bestanden.
Die Quelltexte der Versuche und die [Befehle](REPRODUCE.md) stehen im
Projekt. Trainingsdaten und gelernte Zustände bleiben lokal.
