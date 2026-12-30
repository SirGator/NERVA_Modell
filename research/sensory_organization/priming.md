# Wenn beim Üben zu viele motorische Zellen antworten

**Die Reihenfolge erklärt einen Teil des Problems.** In der
[ersten Serie](development.md) war `i/m` immer zuerst an der Reihe.
Diesmal üben dieselben acht neuen Starts 29010 bis 29017 beide
Reihenfolgen auf getrennten Netzen. Wir vertauschen die kompletten
Blöcke, einschließlich ihrer intern gemischten Bildfolge und ihrer
motorischen Zuordnung. `i/m` erreicht in der bisherigen Einstellung
nach beiden Übungen 46,9 % Wechsel als erstes Paar und 3,1 % als
zweites. `c/x` erreicht 49,0 % als erstes und 15,6 % als zweites.

## Was während einer Übung passiert

Der neue Versuch erregt alle 32 motorischen Zellen einmal 2,4 ms
vor dem Bild. Die Refraktärzeit dieser Zellen beträgt 4,9 ms.
Die meisten bildbedingten Ankünfte treffen damit noch in die
Ruhephase. Die Übung der gewünschten Gruppe folgt 2,6 ms nach
dem Bild, also 5,0 ms nach dem gemeinsamen Impuls. In den
Prüfungen gibt es weder den gemeinsamen Impuls noch die
Zielanregung. Es gibt keine Rückkontakte zum inneren Netz.

Wir zählen auf jeder Übung, wie viele Zellen außerhalb der
gewünschten Gruppe feuern. Der gemeinsame Impuls ist davon
ausgenommen. Ohne Vorimpuls (`unprimed`) feuern im ersten
Übungsblock im Mittel 1,23 solcher Zellen je Bild, im zweiten
12,80 von 24. Mit Vorimpuls (`pulse`) sind es in beiden Blöcken
null. Jeweils alle acht Zellen der gewünschten Gruppe feuern
beim Unterrichtsimpuls. Auch die zeitliche Abfolge der für
`PairStdp` wirksamen Ereignisse ändert sich. Der Vergleich allein
trennt die Wirkung der Refraktärzeit und der Paarplastizität
noch nicht.

## Ergebnisse auf Bildern mit ruhendem Cursor

Alle Angaben in Prozent. Ein [Wechsel](development.md) erfordert
die richtige Antwort auf dasselbe Bild unter zwei gegensätzlichen
Zuordnungen. Wir mitteln beide Übungsreihenfolgen je Start.
„Vorher“ ist das erste Paar unmittelbar nach seiner Übung.
„Erstes“ und „Zweites“ sind die Werte nach beiden Blöcken.
„Erhalten“ zählt vorher und nachher richtige Wechsel geteilt
durch **alle** Fälle des ersten Paars. Die letzte Spalte misst
einzelne richtige Wahlen nach beiden Blöcken.

| Bedingung | Vorher | Erstes | Zweites | Erhalten | Treffer |
|---|---:|---:|---:|---:|---:|
| old | 59,4 | 47,9 | 9,4 | 39,6 | 40,0 |
| short_pause | 59,4 | 47,9 | 9,4 | 39,6 | 40,0 |
| pulse_only | 9,4 | 0,0 | 0,0 | 0,0 | 3,4 |
| unprimed | 60,4 | 25,5 | 3,6 | 19,3 | 29,7 |
| pulse | 79,2 | 41,1 | 47,4 | 39,6 | 59,2 |
| no_depression | 89,6 | 77,1 | 77,1 | 77,1 | 83,3 |
| motor_only | 80,2 | 39,1 | 49,0 | 37,5 | 59,0 |
| no_motor | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 |
| frozen | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 |
| strong | 86,5 | 52,6 | 76,0 | 51,6 | 74,7 |
| mild | 74,0 | 43,8 | 41,7 | 41,1 | 58,9 |
| local | 85,4 | 29,7 | 76,6 | 27,1 | 62,8 |
| deep | 85,4 | 28,1 | 85,9 | 27,1 | 62,9 |
| weak | 76,0 | 43,2 | 49,5 | 40,1 | 65,0 |
| narrow | 86,5 | 54,2 | 71,9 | 53,1 | 74,3 |
| plastic | 75,0 | 0,0 | 75,0 | 0,0 | 41,9 |

Mit der alten Lernrate verstummt das Netz nach dem Vorimpuls
weitgehend (`pulse_only`). Mit neuer Lernrate und ohne Abschwächung
(`no_depression`) behält es 148 von 172 zunächst gelungenen Wechseln,
86,0 %. Im letzten Zustand gelingen 296 von 384 Wechseln und 640 von
768 einzelnen Wahlen. Das gilt für diese Bildauswahl und diese acht
Starts. Bei abgeschalteter motorischer Plastizität und im vollständig
eingefrorenen Netz bleiben die Antworten stumm.

In `no_depression` feuern je neuem Bild im Mittel nur 1,45 innere
Zellen nach der ersten direkten Eingangswelle. In `deep` sind es
37,19. Hohe Genauigkeit kann bei sehr wenig rekurrenter Aktivität
entstehen. Deshalb vergleichen wir im nächsten Schritt mehrere
innere Kontaktstärken und eine Variante ohne rekurrentes Signal.

## Reproduktion

[Parameter](priming.py) · [Einzelantworten](results/priming.json.gz) ·
[Auswertung](measures.py) · [Schaltung zum Lauf][native]

1.024 Netzläufe mit sechs parallelen Prozessen benötigten 77,41 s
Wandzeit, 452,95 CPU-Sekunden der Kindprozesse und im größten
Kindprozess 39.856 KiB. Die erste Zeile prüft die Versuchszuordnung
und gibt jede Reihenfolge einzeln aus. Die zweite fasst die beiden
Reihenfolgen pro Start zusammen. Für einen neuen Lauf können beim
ersten Befehl analog zur [ersten Serie](development.md) der Zielpfad,
`--binary`, `--folder` und `--jobs` gesetzt werden.

~~~sh
python3 -B -m sensory_organization.priming sensory_organization/results/priming.json.gz
python3 -B -m sensory_organization.measures sensory_organization/results/priming.json.gz
~~~

[native]: https://github.com/SirGator/NERVA_Modell/tree/4ca6153bb5567339c9febce9f8fcf4db8100f035/research/examples/sensory_organization
