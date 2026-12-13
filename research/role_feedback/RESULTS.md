# Wo die zweite Sicht hilft und wo die Auswahl scheitert

13. Dezember 2026 · [Werkzeug](README.md) · [Wiederholung](REPRODUCE.md)

**Die erste Rückmeldung verbessert auf dem deutschen MTOP-Test zwölf
vollständige Antworten netto.** Die spätere Suche findet in vielen
weiteren Fällen eine richtige Rollenfolge. Die versuchte zweite Wahl
zwischen diesen Folgen nutzt diesen Spielraum bisher nicht zuverlässig.

## Was als Treffer gilt

Die oberste Absicht, jede Rolle und jeweils beide Grenzen müssen
übereinstimmen. Auch Anfragen mit verschachtelter Bedeutung bleiben
enthalten. Gewertet werden dabei nur die flachen äußeren Angaben.
Vollständige MTOP-Bäume, Wissen über die Welt und ausgeführte Handlungen
sind andere Aufgaben. F1 ist der Mikro-F1 in Prozent für exakte
Argumente unabhängig von der Absicht.

| Deutsch | Lernmenge | Entwicklung | Test | Absichten im Unterricht | Rollen im Unterricht |
| --- | ---: | ---: | ---: | ---: | ---: |
| [MTOP](https://aclanthology.org/2021.eacl-main.257/) | 13 424 | 1 815 | 3 549 | 113 | 74 |
| [MASSIVE](https://aclanthology.org/2023.acl-long.235/) | 11 514 | 2 033 | 2 974 | 60 | 55 |

Alle Testabsichten kommen in der jeweiligen Lernmenge vor.
Genau eine MTOP-Testanfrage enthält eine neue Rolle,
`RECIPES_TIME_PREPARATION`. Bei beiden verglichenen Systemen
fehlt ihr ein Ausgangskanal. Diese Anfrage zählt als Fehler.
Das zeigt eine konkrete Grenze des festgelegten Alphabets.
Bei MASSIVE sind alle Testrollen im Unterricht vertreten.

Der [Hauptplan](PLAN.md) und die [Stabilitätskontrolle](STABILITY.md)
gingen der ersten MTOP-Auswertung voraus. MASSIVE war durch den
[früheren Versuch](../role_memory/RESULTS.md) bekannt. Bei dessen
Wiederverwendung stimmen alle 2 974 ursprünglichen Antworten überein.
Die Absichten für das Lernen der Rollen stammen aus acht Teilungen.
Die eigene normalisierte Wortgruppe fehlt im jeweiligen Lernmaterial
des Absichtslesers. Beim Lernen der Rückleser sind die markierten
Argumente bekannt. Im Test erhalten sie nur geschätzte Markierungen.

Intervalle betreffen Unterschiede in Prozentpunkten vollständiger
Treffer. 4 000 paarweise Wiederziehungen ganzer Gruppen gleicher
normalisierter Wortfolge, Startwert 15001, 2,5- und 97,5-Perzentil.
Es gibt 3 531 Gruppen bei MTOP und 2 955 bei MASSIVE. Die Intervalle
erfassen die Variation über diese Anfragen bei festen Modellen. Die
Unsicherheit durch neue Trainingsläufe oder eine andere Umgebung
bleibt offen. Die vielen Nebenvergleiche sind deskriptiv.

## 1. Vorab festgelegter Rückweg

Die erste Absicht legt zunächst eine Rollenfolge nahe. Der Rückleser
ersetzt markierte Textteile durch Symbole für ihre Art und bewertet
die beiden ursprünglichen Absichten erneut. Die Hauptbedingung
`typed` darf einmal wechseln. Dafür muss der gewichtete Vorsprung
der zweiten Wahl den achtfachen ersten Abstand plus Hemmung
**streng** übersteigen. MTOP wählt auf Entwicklung Verstärkung 32
und Hemmung 4 096. Bei MASSIVE ergeben sich 2 und 0.

| MTOP | Vollständig | Absicht | Alle Angaben | F1 | Wechsel | Gewinne | Verluste |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Stummer Rückweg | 2 461 | 3 282 | 2 582 | 82,75 | 0 | 0 | 0 |
| Hauptbedingung | 2 473 | 3 298 | 2 585 | 82,86 | 62 | 20 | 8 |
| Zustimmung beider Lesarten | 2 473 | 3 299 | 2 585 | 82,85 | 59 | 20 | 8 |
| Absichtsunabhängige Markierung, eigene Schwelle | 2 469 | 3 291 | 2 581 | 82,76 | 74 | 21 | 13 |
| Einheitlicher Platzhalter | 2 463 | 3 283 | 2 584 | 82,77 | 89 | 25 | 23 |
| Nur Rollenfolge | 2 465 | 3 285 | 2 584 | 82,77 | 15 | 8 | 4 |
| Festes Paar 8 und 0 | 2 474 | 3 302 | 2 584 | 82,83 | 63 | 22 | 9 |
| Angepasstes GELECTRA | 2 622 | 3 347 | 2 729 | 85,84 | – | – | – |

Die Hauptbedingung steigt von 69,34 auf 69,68 Prozent. Der Unterschied
beträgt **+0,338 Prozentpunkte** mit Intervall **[+0,056, +0,648]**.
Bei 34 der 62 Wechsel ist keine der beiden Antworten vollständig.
Behält man beim Absichtswechsel die ursprünglichen Argumente,
bleiben 2 469 Treffer. Die neue Rollenfolge gewinnt hier vier Fälle
ohne zusätzlichen Verlust. Bei drei Anfragen würde die erneute
Auswertung beider Richtungen endlos zwischen den Absichten wechseln.
Die Zustimmung beider Lesarten verhindert genau diese Wechsel.
Beide Sichtweisen verwenden dieselben Gewichte.

Auf Entwicklung liefern die Hauptbedingung und die beidseitige
Zustimmung jeweils 1 219 vollständige Antworten gegenüber 1 212 ohne
Rückweg. Die Zustimmung wird mit 16 statt 17 Wechseln für die Anwendung
gewählt. Die leicht höhere Testzahl der festen Einstellung 8 und 0
ändert diese Wahl nicht.

| Weitere MTOP-Kontrollen an der Hauptschwelle | Vollständig | Gewinne | Verluste |
| --- | ---: | ---: | ---: |
| Ohne Absicht markiert | 2 465 | 29 | 25 |
| Markierung der zweiten Absicht | 2 299 | 40 | 202 |
| Rollennamen zyklisch verschoben | 2 411 | 21 | 71 |
| Rückwerte zwischen Anfragen verschoben | 2 001 | 36 | 496 |

Die richtige Zuordnung zum Satz und zu seinen Angaben hat deutlichen
Einfluss. Gegenüber der absichtsunabhängigen Markierung an gleicher
Schwelle liegt das Intervall bei [−0,084, +0,536]. Der spezifische
Beitrag der Kontextabhängigkeit bleibt damit unsicher.

| Prüfung | Anzahl | Ohne Rückweg | Hauptbedingung | Entwicklungswahl | GELECTRA |
| --- | ---: | ---: | ---: | ---: | ---: |
| MTOP, neue Wortgruppen | 3 399 | 2 317 | 2 329 | 2 329 | 2 480 |
| MTOP, verschachtelt, außen bewertet | 264 | 163 | 164 | 164 | 193 |
| MTOP, übrige | 3 285 | 2 298 | 2 309 | 2 309 | 2 429 |
| MASSIVE, alle | 2 974 | 1 839 | 1 845 | 1 848 | 1 861 |
| MASSIVE, neue Wortgruppen | 2 831 | 1 714 | 1 720 | 1 723 | 1 739 |

Neue Gruppen zählen nur die erste Anfrage einer normalisierten
Wortfolge, die weder in Lernmenge noch Entwicklung vorkommt.
Auf MASSIVE gewinnt `typed` 14 und verliert acht Fälle, Intervall
[−0,101, +0,505]. Die abgesicherte Variante erreicht 1 844.
Die feste Einstellung 8 und 0 liefert 1 852, die vor Test gewählte
reine Rollenfolge mit Verstärkung 1 und Hemmung 0 liefert 1 848.
Diese Wahl wechselt 28-mal, mit zwölf Gewinnen und drei Verlusten.
Die Rollenfolge, die Hauptbedingung und die abgesicherte Variante
liegen in der Entwicklung bei 1 299 von 2 033. Es entscheidet die
geringere Zahl der Wechsel.

## 2. Welche Grenze setzt die Schaltung?

Bei unveränderten vollständigen Angeboten kann nur eine der beiden
Antworten richtig sein. Die Summe der Trefferzahlen beider Vorschläge
ist daher eine nachträglich berechenbare Obergrenze.

| Hauptversuch | Erste richtig | Zweite richtig | Höchstens | GELECTRA | Zusätzliche Treffer ohne Verlust mit einer Schwelle |
| --- | ---: | ---: | ---: | ---: | ---: |
| MTOP | 2 461 | 90 | 2 551 | 2 622 | 6 |
| MASSIVE | 1 839 | 176 | 2 015 | 1 861 | 3 |

Für jede ganzzahlige Verstärkung von 0 bis 32 wurde nachträglich
die kleinste nichtnegative Hemmung bestimmt, die alle ursprünglich
richtigen Antworten schützt. Bei MTOP liefert etwa Verstärkung 4 mit
Hemmung 3 332 sechs zusätzliche Treffer. Dies nutzt die Lösungen
und ist kein Vorschlag zur Einstellung im Betrieb.

Die [formale Rechnung](../../../NERVA_Math/research/investigations/RoleFeedback.md)
erklärt die notwendige Trennung zwischen gefährdeten und gewinnbaren
Fällen. Lean berechnet für alle 6 523 Zeilen die Entscheidungen aus
den gemessenen Differenzen neu, prüft die Statistiken bei 33
Verstärkungen je Datensatz und verwirft jeweils ein absichtlich
verkehrtes Wechselbit. Die Grenze von 2 551 gilt unabhängig von der
Größe eines nachgeschalteten Entscheiders, solange er ausschließlich
diese beiden Antworten auswählen darf.

## 3. Ganze Rollenfolgen lernen

Die folgenden Versuche entstanden nach Kenntnis der ersten Ergebnisse.
Der [Plan zum Folgenlernen](PATHS.md) ersetzt die wortweise Konkurrenz
mit richtigem Vorgänger durch einen Wettbewerb vollständiger Pfade.
Eine falsche Position erhält beim Suchen des Konkurrenten einen
Zuschlag von eins. Differenzen gleicher Kontakte werden vor dem
Normieren addiert. Beide Varianten sehen die gleichen Wortmerkmale,
acht Durchgänge und dieselben ersten Absichtsschätzungen.

| MTOP | Entwicklung | Test | Test-F1 |
| --- | ---: | ---: | ---: |
| Bisherige Kombination | 1 219 | 2 473 | 82,85 |
| Nur neue Sequenzstufe, gleiche Mischung | 1 208 | 2 471 | 82,73 |
| Alte Stufe, Mischung neu gewählt, Absicht fest | 1 223 | 2 471 | 82,93 |
| Alte Stufe, Mischung neu gewählt, Rückweg erneut | 1 223 | 2 472 | 82,93 |
| Neue Stufe, Mischung neu gewählt, Absicht fest | 1 229 | 2 491 | 83,47 |
| Neue Stufe, Mischung neu gewählt, Rückweg erneut | 1 231 | 2 494 | 83,44 |

Mit 75 Prozent Sequenzanteil und Verschiebung −0,125 werden 77 vorher
falsche Aufträge richtig und 56 richtige falsch. Der Saldo gegenüber
der bisherigen Kombination beträgt +0,592 Prozentpunkte mit Intervall
[−0,028, +1,214]. Die bessere Punktzahl kann nicht eindeutig der neuen
Lernregel zugerechnet werden. Bei unveränderter Mischung beträgt
der Saldo sogar −2. Bei MASSIVE bleibt die ursprüngliche Stufe mit
25 Prozent Sequenzanteil ausgewählt. Die neue Stufe mit eigener
Mischung und erneuter Rückmeldung fällt von 1 848 auf 1 835.

**Kontaktbelegung.** Eine Zahl zählt einen adressierten Eingang und
Ausgang mit seinem Paar erregender und hemmender Synapsen.
Abweichende Belegung entsteht durch den Unterricht. Ein
Parametervergleich mit Transformergewichten wäre irreführend.

| Leser | MTOP Eingänge | Kontaktpaare | MASSIVE Eingänge | Kontaktpaare |
| --- | ---: | ---: | ---: | ---: |
| Absicht | 72 249 | 663 982 | 59 978 | 642 515 |
| Wort mit Kontext | 131 698 | 923 548 | 111 096 | 746 766 |
| Sequenz bisher | 132 298 | 749 081 | 111 544 | 639 098 |
| Sequenz neu | 132 298 | 891 369 | 111 544 | 715 809 |
| Ohne Absicht | 92 396 | 840 414 | 74 614 | 618 651 |
| Typisierte Lücken | 23 669 | 292 360 | 39 594 | 451 018 |
| Einheitliche Lücken | 22 047 | 313 682 | 38 355 | 478 546 |
| Reine Rollenfolge | 626 | 10 535 | 498 | 9 346 |

Die neue Stufe belegt auf beiden Datensätzen mehr Kontakte.
[PathUpdate](../../../NERVA_Math/research/investigations/PathUpdate.md)
zeigt für exakte rationale Zahlen, wann ein Schritt minimal ist und
wann er einen alten Abstand vermindert. Die Aussage gilt für einen
festen Konkurrenten. Sie garantiert keinen dauerhaften Wissenserhalt.

## 4. Mehr Absichten oder mehrere Folgen pro Absicht?

Die [Diagnose](OFFERS.md) verwendet die Gewichte der ausgewählten
Anwendung. Bei beiden Anordnungen stehen vier Antworten zur Wahl.
Verglichen wird, ob eine richtige dabei ist. Die Entscheidung mit
Kenntnis der Lösung dient nur der Diagnose.

| Test | Zwei Absichten, je eine Folge | Vier Absichten, je eine Folge | Zwei Absichten, je zwei Folgen | Unterschied in Prozentpunkten |
| --- | ---: | ---: | ---: | ---: |
| MTOP | 2 571 | 2 605 | 2 831 | +6,37 [5,43, 7,29] |
| MTOP, neue Gruppen | 2 428 | 2 461 | 2 683 | +6,53 [5,62, 7,50] |
| MASSIVE | 2 015 | 2 095 | 2 223 | +4,30 [3,18, 5,41] |
| MASSIVE, neue Gruppen | 1 886 | 1 966 | 2 089 | +4,34 [3,18, 5,51] |

Auf MTOP fehlen bei den ersten beiden Angeboten 978 Lösungen.
132-mal fehlt die richtige Absicht. In **846** Fällen ist sie
vorhanden, die Markierung scheitert aber an der Anzahl der Angaben
(478), bei gleicher Anzahl an den Grenzen (262) oder bei gleichen
Grenzen an den Rollenarten (106). Die jeweils zweite Rollenfolge
deckt davon 141, 82 und 37 weitere Fälle ab. Die beiden nächsten
Absichten gewinnen insgesamt 34 Fälle. Auch ihre Obergrenze liegt
mit 2 605 noch unter der gemessenen Referenz von 2 622.

Auf MASSIVE fehlen 293 Absichten und 666 passende Markierungen.
Darunter sind 467 Fehler der Anzahl, 145 der Grenzen und 54 der
Rollenart. Die zweite Rollenfolge deckt 155, 32 und 21 davon ab.
Die beiden zusätzlichen Absichten liefern 80 weitere Lösungen.
Der Vergleich hält die gelernte Belegung konstant. Der Rechenaufwand
für die beiden Anordnungen kann unterschiedlich sein.

## 5. Kann die Rückmeldung die bessere Folge wählen?

Im [Nachversuch](CHOICE.md) bleibt die ausgewählte Absicht fest.
Die alternative Folge wird übernommen, wenn der Zuwachs im Abstand
zum stärksten Absichtskonkurrenten den Nachteil im Pfadwert ausreichend
übertrifft. Die Einstellungen stammen wieder aus der Entwicklung.

| Test | Bisher | Typisierte Lücken | Einheitliche Lücken | Reine Rollen | Entwicklungswahl | Höchstens bei fester Absicht |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| MTOP | 2 494 | 2 497 | 2 493 | 2 494 | 2 493 | 2 743 |
| MASSIVE | 1 848 | 1 836 | 1 845 | 1 845 | 1 845 | 2 023 |

Auf MTOP gewinnt die einheitliche Markierung auf Entwicklung drei
Fälle. Im Test korrigiert sie zwei und beschädigt drei bei elf
Wechseln. Intervall [−0,141, +0,085]. Auf MASSIVE gewinnt die reine
Rollenfolge auf Entwicklung neun Fälle, auf dem Test korrigiert sie
14 und beschädigt 17 bei 85 Wechseln. Intervall [−0,470, +0,269].
Eine höhere Sicherheit über die Absicht genügt damit in diesen
Versuchen nicht als zuverlässiges Kriterium für die genauere
Markierung. Die zusätzliche Rollenwahl bleibt ein getrennter Versuch.

## 6. Was das Werkzeug tatsächlich ausgibt

| System | Vollständig | Absicht | Alle Angaben | F1 |
| --- | ---: | ---: | ---: | ---: |
| MTOP mit vorgegebenen Wörtern | 2 494 | 3 299 | 2 607 | 83,44 |
| MTOP mit freier Texteingabe | 2 492 | 3 299 | 2 605 | 83,40 |
| GELECTRA mit MTOP-Wortgrenzen | 2 622 | 3 347 | 2 729 | 85,84 |
| MASSIVE mit freier Texteingabe | 1 848 | 2 434 | 2 152 | 74,95 |
| GELECTRA auf MASSIVE | 1 861 | 2 520 | 2 129 | 73,45 |

Der Anwendungscode reproduziert bei vorgegebenen Wörtern alle
6 523 gesicherten Antworten. Die freie Worttrennung weicht bei MTOP
16-mal ab. Fünf Ausgaben ändern sich gemessen an den Zeichenpositionen.
Ein Fall wird richtig, drei werden falsch. Auf MASSIVE ändern sich
keine Wortgrenzen.

Bei gleichen MTOP-Eingaben gewinnt das Werkzeug gegenüber GELECTRA
206 Fälle und verliert 334. Der Abstand von −3,61 Prozentpunkten
hat das Intervall [−4,873, −2,363]. Bei MASSIVE stehen 246 Gewinnen
259 Verluste gegenüber, Intervall [−1,886, +1,076]. Die Ergebnisse
vergleichen jeweils einen spezialisierten deutschsprachigen
[Encoder](https://huggingface.co/deepset/gelectra-base) mit der
beschriebenen NERVA-Schaltung. Andere Modellfamilien und freies
Antworten wurden nicht geprüft.

**Konsequenz für den nächsten Versuch.** Bei festen Gewichten liegt
die größere Reserve in der Auswahl genauer Argumente. Eine passende
Prüfung wäre, lokal die erwarteten Grenzen und Rollen selbst zu
bewerten, etwa aus voneinander getrennten Vorhersagen für Anfang
und Ende. Dafür braucht es einen neuen unabhängigen Test.
Mehr vollständige Kandidaten oder ein Plateau allein belegen keine
allgemeine Grenze des Lernens.
