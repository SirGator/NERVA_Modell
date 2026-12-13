# Jede Adresse einmal. Stimmt auch der Satz?

13. Dezember 2026 · [Anwendung](README.md) · [Nachbau](REPRODUCE.md) ·
[Plan](PLAN.md) · [Vergleichsbedingungen](PROTOCOL.md)

**Die lange Hemmspur verhinderte Wiederwahlen in allen 8 081
Mehrwertfällen.** Die gleiche Leistung erzielte eine explizite
Ausschlussliste. Für eine gute Antwort braucht der Schreiber zusätzlich
passende Verbindungen zwischen den Werten. Von 2 387 neuen
Auftragsstrukturen bei den englischen Systemantworten konnte er 895
ausformulieren. Selbst bei vollständiger Kopie blieben falsche
Zuordnungen möglich.

## Was kam beim Schreiber an?

Die [GEM-SGD-Aufgabe](https://gem-benchmark.com/data_cards/schema_guided_dialog)
untersucht englische Systemantworten auf strukturierte Dialoghandlungen.
Wir verwenden eine Teilmenge mit mindestens einem Wert und ohne abstrakte
Wahrheitswerte oder Absichtsfelder. Von 164 982 / 10 000 / 10 000 Zeilen
bleiben 81 486 / 5 018 / 4 691 für Training, Entwicklung und Test.
Der Schreiber erhält Dienst, Handlungen und Werte. Er braucht weder
eine Benutzerfrage noch frühere Gesprächszüge.

Bei [MTOP](https://aclanthology.org/2021.eacl-main.257/) sind es die
äußerste Absicht und ihre Angaben. Gemessen wird die Formulierung
eines Auftrags in der vorgegebenen Sprache. Deutsch umfasst
13 424 / 1 815 / 3 549 Fälle, Englisch 15 667 / 2 235 / 4 386.
Hier sind die Rollen vorgegeben. Der Versuch mit frei eingelesenem
Text folgt separat.

Bei 81 310 GEM-Trainingsfällen konnten die Werte auf verschiedene
Textstellen abgebildet werden. Fünf Durchgänge über insgesamt
82 303 Beispiele mit mindestens zwei Werten trainierten den
Reihenfolgevergleich. Die statische Variante hat 16 577 Eingänge,
die dynamische 34 599. Die Formensammlung verwendet 109 726
geeignete Lehrsätze für 7 162 Einträge für ganze Formen und
9 610 für Verbindungen, einschließlich dienstübergreifender Einträge.

Auf Entwicklung gewann bei GEM die statische Variante mit 2 399
gegen 2 373 exakte Reihenfolgen, auf Deutsch die dynamische mit
710 gegen 697 und auf Englisch die dynamische mit 1 034 gegen
1 020. Überall gewann die Kombination aus ganzen Formen und
Verbindungen. Auf dem GEM-Test hätte die dynamische Variante
2 128 statt 2 104 erreicht. Wir behalten die vorherige Auswahl bei.

## Wirkung des Gedächtnisses

Die ersten fünf Ergebniszeilen zählen Reihenfolgen mit jeder Adresse
genau einmal. Die Zuordnung der Adressen bleibt über die Varianten
gleich. Pro Schritt vergeht 1 ms. Die nächste Wahl berücksichtigt
bei der dynamischen Variante auch den vorigen Gewinner.

| Verfahren | GEM, 3 707 | Deutsch, 1 880 | Englisch, 2 494 |
|---|---:|---:|---:|
| Ohne Spur | 0 | 452 | 280 |
| Vertauschte Hemmung, 16 ms | 0 | 0 | 0 |
| Spur mit 2 ms | 1 921 | 1 393 | 1 845 |
| Spur mit 4 ms | 2 995 | 1 792 | 2 415 |
| Spur mit 16 ms | 3 707 | 1 880 | 2 494 |
| Fester Ausschluss | 3 707 | 1 880 | 2 494 |

Beim statischen Antrieb gewinnt ohne Eingriff immer dieselbe
Adresse. Die Null bei GEM folgt daher aus der Konstruktion.
Die lange Spur wählte in allen Fällen dieselbe Folge wie der
Ausschluss. Zeitkonstante und Kopplung lassen sich hier bei
gleichbleibenden Gewichten gezielt verändern. Über die Notwendigkeit
einer bestimmten Zellzahl im großen Modell sagt der Versuch wenig.

**Lean** liefert für eine Adresse pro Wert, begrenzte Antriebe in
[−e,1+e], nichtnegative Verstärkung g, einen Restfaktor r zwischen
null und eins und n ≥ 1 frühere Wahlen die scharfe Bedingung
g·rⁿ > 1+2e. Sie gilt für alle zulässigen Antriebe und alle
Gleichstände. Bei r ≥ 15/16, g = 2 und e = 0,09 reichen acht
frühere Wahlen für eine Garantie über neun Ausgabeschritte.
Der Prüfer rechnete in zwei Modi je 1 474 verschiedene Strukturen
mit 3 001 Wahlen und 8 021 Kandidaten nach. Der maximale Abstand
des effektiven Antriebs zur direkten Normierung blieb unter 0,0183.
Größte Teststruktur waren acht Werte. Neun wurden zusätzlich
synthetisch geprüft. Details stehen in LR-0062 im Schwesterprojekt
NERVA_Math.

## Reihenfolge gegenüber dem einen Referenzsatz

| Verfahren | GEM | Deutsch | Englisch |
|---|---:|---:|---:|
| Sortierung nach Rolle und Wert | 1 346 | 721 | 871 |
| Häufigste bekannte Folge, sonst Sortierung | 1 685 | 1 349 | 2 005 |
| Gelernte Folge mit langer Spur | 2 104 | 1 365 | 2 025 |
| Vorteil in Prozentpunkten | 11,30 | 0,85 | 0,80 |
| 95-%-Intervall | 9,62 bis 12,99 | −0,16 bis 1,90 | 0,16 bis 1,48 |

Die Intervalle stammen aus 4 000 gepaarten Wiederziehungen von
Dialogen oder Gruppen normierter Aufträge, Startwert 15001.
Auf Deutsch umfasst das Intervall auch null. Bei neuen GEM-Strukturen
waren 1 064 von 2 145 Mehrwertfolgen exakt, gegenüber 645 bei der
Sortierung. Andere Reihenfolgen können sprachlich genauso richtig sein.

## Formulierung und sichtbare Werte

| Kennzahl | GEM | Deutsch | Englisch |
|---|---:|---:|---:|
| Alle Fälle | 4 691 | 3 549 | 4 386 |
| Häufigste Reihenfolge, nur ganze Formen | 2 304 | 3 472 | 4 297 |
| Häufigste Reihenfolge mit Ergänzung | 3 208 | 3 517 | 4 342 |
| Gelernte Reihenfolge mit Ergänzung | 3 199 | 3 529 | 4 360 |
| Davon neu zusammengesetzte Formen | 904 | 66 | 88 |
| Antwort bei neuer Struktur | 895 / 2 387 | 55 / 75 | 63 / 89 |
| Exakter Referenzsatz | 50 | 238 | 362 |
| BLEU | 16,24 | 38,32 | 43,20 |
| chrF2 | 36,69 | 60,11 | 62,77 |

Neue Struktur bedeutet eine im Training der jeweiligen Quelle
fehlende Kombination aus Handlungen, Rollen und Anzahlen. Die
Dienstnummer geht in diese Gruppierung nicht ein. Neu zusammengesetzt
heißt, dass Struktur, Reihenfolge und feste Textteile gemeinsam in
keinem zugelassenen Trainingssatz vorkamen. Bei GEM ergab die häufigste
Reihenfolge mit Ergänzung neun Antworten mehr und einen niedrigeren
chrF2 von 36,05. Das meiste an zusätzlicher Abdeckung stammt aus den
Verbindungen. Der Wechsel der Reihenfolge allein erklärt sie kaum.

Alle erzeugten Ausgaben haben für jede kopierte Adresse einen
geprüften Zeichenbereich. Die Textsuche ohne Kenntnis der Bereiche
fand bei 3 199 / 3 529 / 4 359 Ausgaben alle Werte in der gleichen
Schreibweise. Der fehlende englische Treffer enthielt „how many
How many“. Die Suche wählte zunächst den kleingeschriebenen
Ausdruck. Eine zusätzliche Suche ohne Beachtung der Großschreibung
mit Wortgrenzen außerhalb aller Kopien fand weitere Wertvorkommen
bei 0 von 3 199 GEM-, 23 von 3 281 deutschen und 11 von 4 089
englischen Ausgaben mit Feldern. Ein identisches Wort kann auch
zufällig eine andere Funktion haben.

BLEU und chrF2 berücksichtigen ausgebliebene Ausgaben als leere Sätze.
Wir verwenden SacreBLEU 2.6.0 mit einer Referenz, gemischter
Großschreibung, BLEU-Tokenisierung 13a und exponentieller Glättung
sowie chrF mit maximal sechs Zeichen, β=2, ohne Wortanteil und
ohne Leerraum. [Post](https://aclanthology.org/W18-6319/) erläutert,
warum diese Angaben für einen Vergleich relevant sind.

## Lokales Vergleichsmodell

Qwen2.5-Coder 7B bekam ohne Demonstrationen dieselben strukturierten
GEM-Eingaben. NERVA hatte zuvor auf der Aufgabe gelernt. Die Auswahl
enthält 96 verschiedene Dialoge, je 48 mit bekannter und unbekannter
Struktur. Die Bewertungsfunktion sucht die Werte ohne Einblick in das
System, nach Möglichkeit an Wortgrenzen und an nicht überlappenden
Stellen. Sie prüft anschließend die exakte Schreibweise. Sie fordert
keine korrekte Bedeutung und schließt zusätzliche Kopien nicht aus.

| Gruppe | System | Ausgabe | Alle Werte wörtlich | chrF2 |
|---|---|---:|---:|---:|
| Bekannt | NERVA | 48 | 48 | 48,65 |
| Bekannt | Qwen | 48 | 28 | 32,30 |
| Neu | NERVA | 22 | 22 | 28,59 |
| Neu | Qwen | 48 | 24 | 39,32 |
| Gesamt | NERVA | 70 | 70 | 37,81 |
| Gesamt | Qwen | 96 | 52 | 36,17 |

Eine nachträgliche striktere Zählung mit Wortgrenzen, diesmal ohne
Beachtung der Großschreibung, ergab bei NERVA in 68 und bei Qwen
in 53 Fällen für jeden Wert genau die geforderte Anzahl. Sie zählt
auch kurze Werte innerhalb längerer Werte. Keine der beiden Suchen
erkennt zuverlässig, welcher Rolle ein Wert zugeordnet ist.

Die [verdeckte Durchsicht](RUBRIC.md) durch den bearbeitenden
KI-Assistenten ergab bei NERVA 12 lesbare und 10 inhaltstreue
Ausgaben, bei Qwen 13 und 8. Beide Kriterien erfüllten 10 gegenüber
6 von 16. Bei den acht neuen Kombinationen waren es nur 2 gegenüber
4. Ein Beispiel für eine misslungene Verbindung war ein Personenname,
den NERVA wie einen Ort in eine Ortsangabe stellte. Stil und leere
Antworten können die Quelle verraten. Es gab keine unabhängigen
menschlichen Urteile. Die Auswahl eines einzelnen Codemodells, die
unterschiedliche Vorbereitung und der kleine Vergleich erlauben
keine Rangfolge allgemeiner Sprachfähigkeiten.

## Zusatzversuch mit frei eingelesenen Aufträgen

Nach Sichtung der Hauptmessung. Der [zweisprachige Leser](../continual_reader/README.md)
erhielt nach den Kursen Deutsch und Englisch die rohen MTOP-Testtexte.
Er setzte die Wortgrenzen selbst. Der Schreiber verwendete seine
vorhergesagten Rollen. Die Sprache des Tests war vorgegeben.
Gezählt wird die gemeinsame Übereinstimmung von Absicht, Rollen und
Werten ohne Großschreibung, mit Wiederholungen und unabhängig von
der Reihenfolge. Die [Rückprüfung](RETURN.md) sucht bei Bedarf in
drei Varianten nach einer übereinstimmenden Lesung.

| Prüfung | Deutsch, 3 549 | Englisch, 4 386 |
|---|---:|---:|
| Erste Lesung entspricht Annotation | 2 512 | 3 368 |
| Erste Form wieder gelesen, korrekt | 2 401 | 3 242 |
| Mit Rückprüfung wieder gelesen, korrekt | 2 450 | 3 273 |
| Davon schon beim ersten Lesen richtig | 2 418 | 3 241 |
| Variante gewechselt | 139 | 69 |
| Gleiche falsche Lesung bei erster Form | 680 | 692 |
| Gleiche falsche Lesung nach Rückprüfung | 764 | 723 |

Insgesamt sind es nach dem Wiederlesen 5 723 richtige Fälle gegenüber
5 643 bei der ersten Form und 5 880 beim ursprünglichen Lesen. Die
zusätzlichen 80 Treffer gehen mit 115 zusätzlichen Bestätigungen
falscher Erstlesungen einher. Der Vergleich mit sich selbst reicht als
Wahrheitstest nicht aus. Bei 64 Treffern nach der Rückprüfung war die
Erstlesung falsch. Diesen zufälligen Ausgleich weisen wir getrennt aus.

Für die 1 487 übereinstimmenden Fehlinterpretationen nach der Rückprüfung
haben wir nachträglich die erste Abweichung zur Annotation gezählt.

| Erste Abweichung | Deutsch | Englisch |
|---|---:|---:|
| Andere Absicht | 185 | 168 |
| Gleiche Absicht, andere Rollen oder Anzahl | 416 | 443 |
| Gleiche Absicht und Rollen, abweichende Werte | 163 | 112 |

Damit betrifft die größte Gruppe die Rollen. Die Zerlegung lokalisiert
den sichtbaren Unterschied, seine Ursache kann bereits in einer
früheren Verarbeitungsstufe liegen. In einem Fall verstand der Leser
eine Nachrichtensuche als Musikwunsch. Nach dem Wechsel der
Formulierung las er wiederum einen Musikwunsch.

## Zusatzversuch mit einem Lehrsatz

Der [Unterricht](LESSON.md) verwendet die bereits ausgewertete
GEM-Testpartition als neuen Datenstrom. 1 544 Fälle stehen zum Lernen
zur Verfügung, 3 147 aus 1 886 anderen Dialogen zur erneuten Prüfung.
Die Hauptmessung bleibt unverändert. Dieses Ergebnis ist explorativ.

Bei einer Lücke wird pro exakter Struktur einschließlich Dienst eine
einzige geeignete Form gespeichert. Die Sätze werden in Zwischenstücke
und Adressfolge zerlegt. Der neue Speicher wird nur bei Stille
angesprochen. Damit ist der Erhalt der bisherigen Antworten konstruktiv
vorgegeben. Das ist eine Ergänzung des Beispielgedächtnisses und kein
Nachweis stabiler Änderungen gemeinsamer Gewichte.

| Merkmal | Ergebnis |
|---|---:|
| Gespeicherte Formen | 79 |
| Wiederverwendete Formen | 58 |
| Vorherige Antworten unverändert | 2 154 / 2 154 |
| Zusätzliche Antworten | 925 / 993 |
| Davon mit geänderter Wertliste | 909 |
| Davon ohne gemeinsamen Wert mit dem Lehrsatz | 697 |
| Reihenfolge wie in der Referenz | 670 / 925 |
| Antworten danach | 3 079 / 3 147 |
| chrF2 vor und nach Unterricht | 36,96 → 50,02 |

Bei den 79 Formen fand die Suche nach vollständigen Wörtern keinen
Lehrwert erneut im festen Text. Sie findet keine sinngleichen Zusätze.
In der nachträglichen Sichtung von 20 Beispielen fanden sich etwa
eine Einzahl nach mehreren Tickets und ein unbelegtes Qualitätsurteil
über ein Restaurant. Eine feste Form kann solche Fehler weitertragen.

Für den [Rollentausch](audit.py) blieben 764 zusätzliche Fälle mit
mindestens zwei unterschiedlichen Rollen und sämtlich verschiedenen
Werten. Wir rotierten die Werte um einen Platz und ließen die
Zwischentexte unverändert. Damit wechselte jede Adresszuordnung
gegenüber der Demonstration. Die Wortprüfung meldete in beiden
Bedingungen 764 vollständige Ausgaben. BLEU fiel von 30,74 auf
17,76 und chrF2 von 52,13 auf 46,29. Auch ein Satz mit hoher
Zeichenähnlichkeit kann die falsche Bindung ausdrücken.

## Konsequenz für die Forschung

Eine zu kurze Spur ist ein nachweisbarer Engpass bei gleichbleibender
Netzgröße. Sie zu verlängern löst die Wiederwahl, lässt aber die
Bedeutung des ausgegebenen Satzes offen. Die Lücken bei neuen
Strukturen reagieren stark auf passende Erfahrung. Für die nächste
Untersuchung sollte ein unabhängiger Empfänger aus der Formulierung
die Rollen rekonstruieren, auch wenn Start und Ziel denselben
Wertetyp haben. Das würde eine korrekte Zuordnung von einer bloßen
Wiedererkennung der eigenen Ausgabe trennen.
