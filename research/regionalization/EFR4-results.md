# EFR4 · Eine Zellgruppe beeinflusst acht Antworten auf neue Listen

[Plan](EFR4.md) · [Nachlauf](https://github.com/SirGator/NERVA_Modell/blob/98c8cf2ef76ca4c462210cb58d636ed6ddd5cdf2/research/intrinsic/regional_transfer.py) · [Tests](../intrinsic/test_regional_transfer.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/6212c583c878a3e99a03534230f5a13f709f67f1/research/validation/CheckRegionalEvidence.lean)

**In einem von 36 Netzen fiel die Antwort auf eine bestimmte
Frage bei allen acht neuen Listen aus, während fünf vergleichbare
Unterbrechungen sie erhielten.** Der direkte Anschluss der
Rezeptoren lieferte zugleich alle 16 vollständigen Motorfolgen.
Die Schaltung nutzt diese Gruppe. Ihre Aufgabe lässt sich hier
auch ohne die rekurrente Erweiterung erfüllen.

## Was aus dem Gast stammt

[H277](../intrinsic/H277-results.md) lieferte 16 erfolgreiche
Folgen mit jeweils 17 Fenstern, darunter die selbst erzeugte
Ordnerliste und eine Antwort auf eine der beiden „symbol“-Fragen.
Das Labor hatte die Ordner und die geöffnete Aufgabe vorbereitet.
Die frühen Ergebnisse des Gasts waren bei der Versuchsplanung
bereits bekannt. Nur die Schaltung B mit 1 024 Zellen und Startwert
71 bediente diesen Gast. Alle weiteren Ergebnisse sind Nachläufe
auf denselben 272 Sensorbildern mit 43 verschiedenen Bildinhalten.

Die 36 Schaltungen aus [EFR3](EFR3-results.md) lernten erneut
an denselben 192 Darbietungen aus H268. Die Prüfung bestätigte
die ursprünglichen Impulsantworten und Endzustände, die Kontakte
des Bildvergleichs und die früheren Ausfallmasken. In jedem Netz
gab es ein intaktes Modell und sechs Unterbrechungen. Hinzu kamen
der direkte Anschluss derselben 256 Rezeptoren mit eigenen
gelernten Kontakten und der unveränderte exakte Vorlagenvergleich
ohne Ergänzung. Kein Lernschritt verwendete H277.

## Der Ausfall in der tatsächlich eingesetzten Schaltung

Die Gruppe aus 63 Zellen war vor H277 bestimmt worden. Ihre
466 abgehenden rekurrenten Kontakte wurden unterbrochen. Die
erste Kontrollgruppe hatte die gleiche Verteilung der Rezeptoren
und 558 abgehende Kontakte. Vier weitere Schnitte glichen zusätzlich
die Verteilung der Ausgangsgrade je Rezeptor ab, jeweils mit
466 Kontakten. Diese Kontrollen können sich überschneiden.

* Bei „Give the last symbol of the first folder name.“ waren
  intakt alle 55 Kontakte der optischen Fragevariante aktiv.
  Bei den kurzen Namen blieben nach dem Gruppenausfall 39,
  bei den langen 41. Für die Ergänzung sind mindestens 42 nötig.
  Ohne Ergänzung gewann in Fenster 9 jeweils c anstelle von
  viermal x und viermal y.
* Die erste Kontrollunterbrechung ließ 47 bis 49 Kontakte aktiv,
  die vier weiteren je 42 bis 43. Alle fünf bewahrten jede der
  16 erfolgreichen Folgen.
* Bei „Give the first symbol of the last folder name.“ blieben
  alle acht Folgen auch nach dem gezielten Eingriff erhalten.

Der Effekt folgte in diesem Netz der Fragevariante. Er betraf
beide Zielzeichen und jeweils vier übereinstimmende und vier
widersprechende Randbuchstaben. In den übrigen 35 Netzen gab
es keinen Fall, in dem ausschließlich die Zielunterbrechung eine
sonst durch alle fünf Kontrollen erhaltene erfolgreiche Folge
veränderte. Der umgekehrte Fall trat in keinem Netz auf.

## Alle Schaltungen

Die Zahl gibt an, wie oft eine vollständige erfolgreiche
Gastfolge einschließlich Pausen und Hemmung erhalten blieb.
Je Arm gibt es drei Startwerte pro Größe. Die vier Gradkontrollen
werden in der letzten Spalte zusammengezählt. Es sind wiederholte
Vergleiche derselben Aufnahmen.

| Arm | Intakt | Gruppenausfall | Gleiche Rezeptoren | Auch gleiche Ausgangsgrade |
|---|---:|---:|---:|---:|
| A, feste Kanten | 0/144 | 7/144 | 7/144 | 28/576 |
| B, Quellenaustausch | 133/144 | 119/144 | 140/144 | 508/576 |
| C, zusätzlich Konkurrenz und Feld | 144/144 | 128/144 | 144/144 | 512/576 |
| D, zusätzlich Schwelle, Schutz und Fernkontakte | 144/144 | 72/144 | 72/144 | 288/576 |

| Intakt | 1 024 Zellen | 4 096 Zellen | 16 384 Zellen | Nur verschiedene Randzeichen, alle Größen |
|---|---:|---:|---:|---:|
| A | 0/48 | 0/48 | 0/48 | 0/72 |
| B | 38/48 | 47/48 | 48/48 | 66/72 |
| C | 48/48 | 48/48 | 48/48 | 72/72 |
| D | 48/48 | 48/48 | 48/48 | 72/72 |

Für die acht Konflikte pro Netz erhielten die Gruppenschnitte
in A bis D jeweils 4, 59, 64 und 36 von 72 Folgen. Die
Eingangskontrollen erhielten 4, 70, 72 und 36 von 72, die
Gradkontrollen 14, 252, 256 und 144 von 288. Der starke Einbruch
in D trat auch bei den Kontrollschnitten auf. In B kann eine
Unterbrechung sogar mehr Folgen erhalten als das intakte Netz.

## Was die Rechnung erlaubt

Von 4 064 Vergleichen endeten 140 bereits in Fenster 4 und
1 462 in Fenster 9. Die 32 frühen Abbrüche der intakten Varianten
betrafen alle A mit 16 384 Zellen. Abbrüche zählen im Nenner.
Alle 2 462 passenden ersten Antworten in Fenster 9 blieben bis
zum Ende erhalten. Der nächste Bildschirm nach einer abweichenden
Ausgabe ist unbekannt. Die Rechnung prüft die Reproduktion der
aufgezeichneten Handlung. Eine spätere Korrektur oder ein anderer
erfolgreicher Weg bleibt möglich.

Wir übernahmen für jeden Takt die gemessenen Ankünfte aus dem
Millionenkern. Die Motoren liefen ab demselben Anfangszustand
bis einschließlich zur ersten Änderung der Ausgabe oder der
Hemmung. Die eingesetzte Schaltung reproduzierte alle Impulszeiten
der 29 Motoren. Ohne Ergänzung der Vorlage blieben 0/16
Folgen erhalten. Die direkte Rezeptorvariante ergab in allen
272 Fenstern dieselben optischen Vorschläge und Motorimpulse
wie das eingesetzte Netz. Der direkte Weg behält die übrigen
gelernten Bildfelder, die Konkurrenzregel und die motorische
Auslese bei.

Lean zeigt, wann identische wirksame Vorschläge über die
beobachtete Geschichte bei gemeinsamem Anfangszustand zu
identischem Verhalten führen. Ein endliches Gegenbeispiel
vereinbart einen selektiven Ausfall mit einer gleich starken
direkten Alternative. Dass eine solche Alternative auf diesen
Daten tatsächlich ausreicht, ergibt sich aus der Messung.
Eine Sprachregion, einen allgemeinen Vorteil der Selbstorganisation
oder eine kognitive Schwelle belegt diese Reihe nicht.

## Wiederholung

Ab research mit den privaten Archiven H274, H277 und EFR1b bis
EFR3, dem geprüften EFR1b-Programm und einem freien Ziel EFR4.
Die Messung verwendete drei Arbeitsprozesse, höchstens 8 GiB
ohne Swap und etwa 1 GiB in der Spitze. Fünf Tests bestanden.

```sh
python -B -m unittest intrinsic.test_regional_transfer
python -B -m intrinsic.regional_transfer "$INTR" "$OUT/Regionalization" "$PROGRAM" "$OUT/Regionalization/EFR4"
```

Die lokale Übersicht verzeichnet die Prüfsummen der Bildorte,
Eingänge, Zellantworten, Vorschläge und Motorprotokolle.
SHA-256 von `summary.json` in diesem Lauf
`7f3445578a77910485f65033d636bc988bedbaf2feebeaf717e94aec802804d4`.
