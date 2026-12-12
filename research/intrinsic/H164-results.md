# H164 · Eine feste Grenze verfehlt mindestens zwei Ansichten

[Plan](H164.md) · [Messung](context_threshold.py) · [Tests](test_context_threshold.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/ae79e1abb0496943fb7742d5eb1c48af9a228684/research/validation/CheckContextThreshold.lean) · [Wiederholung](H161-reproduction.md)

**Jedes der sieben Bildpaare ist nach passendem Unterricht
einzeln trennbar. Eine einzige ganzzahlige Schwelle je Zelle
trennt höchstens fünf davon.** Die Grenze gilt für die lokale
Abklingrate beim Erscheinen von w oder x. Sie sagt weder
die endgültige Motorwahl voraus noch begrenzt sie andere
Lernregeln. Wir änderten keine Schwelle im Modell.

## Gemessene Ströme

Wir verwenden die fünf Ansichten aus [H159](H159-results.md)
und die beiden neuen kurzen Formen aus [H161](H161-results.md).
In allen 84 zusätzlichen Vergleichen mit Wiederholungen war
der Strom der jeweiligen Vorlagenzelle beim Einsetzen der
Vorlage exakt gleich. Wegen der Verzögerung stammt das
verwendete Muster aus der letzten Vorschau. Die Werte sind
ganzzahlige Modelleinheiten aus der passenden Unterrichtsgruppe.

| Ansicht | w kopieren | w still | x kopieren | x still |
|---|---:|---:|---:|---:|
| Vertraut | 1 540 746 016 | −3 861 434 336 | 1 527 793 392 | −3 631 453 584 |
| Einzug | 815 021 344 | −2 082 711 008 | 836 526 576 | −1 935 251 088 |
| Klein | −5 460 125 408 | −5 749 159 136 | −4 922 980 368 | −5 196 725 520 |
| Kindly | 1 455 697 696 | −2 563 733 984 | 1 429 490 928 | −2 404 875 408 |
| Handlung am Ende | 1 445 364 256 | 460 617 760 | 1 379 439 984 | 433 106 544 |
| Now | −539 372 000 | −2 451 696 608 | −427 776 144 | −2 251 463 568 |
| and do not | 1 294 539 808 | −2 050 900 448 | 1 299 396 720 | −1 890 051 216 |

## Mathematische Bedingung

Sei p der Strom für langsame Abnahme und q der für schnelle
Abnahme. Beides gelingt genau für `q < θ ≤ p`. Ein gemeinsames
θ existiert genau dann, wenn `max q < min p`. Um zu bestimmen,
wie viele Ansichten gleichzeitig trennbar sind, genügt es, die
rechten Endpunkte p zu prüfen. Der kleinste rechte Rand der
bereits getroffenen Intervalle erhält sämtliche Treffer. Lean
beweist diese Aussagen sowie die obere Schranke fünf für sieben
Ansichten mit zwei Konflikten ohne gemeinsamen Index.

Hier scheitert die Kombination „Klein“ und „Vertraut“, da der
Kopierstrom der kleinen Schrift unter dem Stillestrom der vertrauten
Ansicht liegt. Dasselbe gilt für „Now“ und „Handlung am Ende“.
Die Konflikte betreffen vier verschiedene Ansichten und gelten
jeweils bei w und x. Also fallen mindestens zwei Ansichten aus.
Als rein rechnerisches Beispiel trifft −600 000 000 bei beiden
Zellen die übrigen fünf mit Ausnahme von „Klein“ und „Handlung
am Ende“. Damit ist fünf erreichbar. Die Messwerte stammen
aus dem Archiv. Der Beweis setzt die genannten Ungleichungen voraus.

| Unterricht und gewünschte Richtung | Zelle | Einzeln | Bei null | Gemeinsam höchstens |
|---|---|---:|---:|---:|
| Passend | w | 7 | 4 | 5 |
| Passend | x | 7 | 4 | 5 |
| Umgekehrt, Gegenrichtung | w | 7 | 2 | 5 |
| Umgekehrt, Gegenrichtung | x | 7 | 2 | 6 |
| Gemischt, Auftragsrichtung | w und x jeweils | 6 | 0 | 3 |
| Gemischt, Gegenrichtung | w und x jeweils | 1 | 0 | 1 |

Die Schwelle null hatte das Netz bereits vor diesen Tests.
Die gemischte Gruppe zeigt, dass selbst eine häufig passende
Reihenfolge der Ströme keinen eindeutigen Unterricht voraussetzt.
Das spricht dafür, die zeitliche Zuordnung beim Lernen
[gesondert zu prüfen](H162-results.md).
