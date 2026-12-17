# LR-0090-I · Frühe Motorwahl mit Vorhersage

Diese nachträgliche Auswertung berechnet, welche Entscheidungen sich bei
früher Motorwahl nur mit Vorhersage geändert hätten. Sie verwendet die sechs öffentlichen
Kampagnenarchive mit 144 Sitzungen aus sechs Netzstarts und dieselbe
versionierte physische Referenztabelle wie der Hauptversuch. Der [Vorabplan](PLAN.md)
und sein [Ergebnis](results/gates.json) gelten unverändert.

## Externe Wiederwahl

Der native Host ermöglicht pro Kanal eine frühe Stimme 4.000 µs und einen
späten Antrieb 20.000 µs nach der jeweiligen Vorbereitung. In der externen
Auswertung zählt eine frühe Stimme, wenn derselbe Kanal mindestens einen
Vorhersagespike ab seiner Vorbereitung und vor dieser Stimme ausgibt. Die
Polarität der vorhergesagten Rezeptoradresse spielt für diese Bedingung
keine Rolle. Tatsächlich aufgezeichnete späte Stimmen behalten ihren
Zeitpunkt. Die früheste Stimme gewinnt bei einem Vorsprung von mindestens
50 µs. Bei engerem Abstand oder ohne Stimmen ergibt sich Warten.

Im zweiten Rechenarm ersetzt der nominelle Zeitpunkt des späten Antriebs
die gefilterte frühe Stimme. Das ist eine Annahme über eine unbeobachtete
Wiederwahl. Der späte Antrieb liegt nach einer realen frühen Entladung
im Refraktärfenster. Welche Taste wirksam war und wohin sie führte, wird
erst nach der Wiederwahl anhand der physischen Tabelle geprüft. Quellen,
Sitzungsinhalte, Eingabepulsfolgen und Gewichte bleiben unverändert.

## Ergebnisse

Ein exaktes Paar erfordert die gewünschte Fortsetzung bei beiden
Vorgängern desselben Bildes. Mehrere Zentren eines Starts teilen die
motorische Priorität. Die [Ergebnisse](results/eligibility.json) enthalten
deshalb die Paarzahlen je Netzstart sowie die einzelnen Entscheidungen.

| Panel | Native exakte Paare | Externe exakte Paare | Native Fortsetzungen je Richtung | Externe Fortsetzungen je Richtung |
| --- | ---: | ---: | ---: | ---: |
| Zwei wirksame Ausgänge | 1/48 | 48/48 | 15/96 | 96/96 |
| Drei Ausgänge, produktive Wiederholung derselben Taste | 6/24 | 14/24 | 20/48 | 35/48 |

Die frühe Vorhersagebedingung entfernt sämtliche wirkungslosen Tastenwahlen
aus beiden Panels. In allen 144 gelernten Originalrichtungen entsprechen
die vor der frühen Stimme aktiven Vorhersagekanäle genau den physisch
wirksamen Tasten. Nur die Stimme des direkten Rückwegs verschiebt sich
um 16.000 µs. Ohne Sensorspur und bei unterbrochener Motorhemmung bleiben
die ursprünglichen Stimmzeiten gleich. Beide Kontrollen und der eingefrorene
Arm erzielen mit wie ohne Frühwahlbedingung null exakte Paare.

Bei zwei wirksamen Ausgängen bleibt nach der Verzögerung der Rückkehr
genau eine frühe wirksame Alternative. Bei drei Ausgängen führten 13 der
48 extern ausgewerteten Einzelentscheidungen auf den dritten wirksamen Weg.
Ein Paar gelang genau dann, wenn die beiden gewünschten Ausgänge die
ersten beiden Plätze der ungehemmten Vorhersagekanäle belegten. Dasselbe
Prioritätskriterium stimmte auch bei den Zweierpaaren mit allen externen
Entscheidungen überein. Das erklärt den Unterschied auf diesen Archiven.
Ob ein Gewebe eine frühe Vorhersagebedingung selbst umsetzen oder bei
mehreren geeigneten Ausgängen auswählen kann, bleibt empirisch offen.

Die Annahme über den späten Antrieb ändert keine der 144 intakten
Originalentscheidungen. Ohne Vorhersagen entfielen in den eingefrorenen
Vorab- und Warteproben dagegen jeweils alle 72 frühen Entscheidungen.
Unter der Annahme eines weiterhin bedingungslosen späten Antriebs ergäbe
sich dabei wieder in allen Fällen eine Wahl. Der Befund zum Warten
hängt damit von diesem Teil der Schaltung ab.

## Reproduktion

Die Auswertung prüft Quellen, Sitzungsidentitäten, Rückmeldungen und
Fork-Gleichheit mit dem bestehenden Archivprüfer. Der Gegenvergleich
benötigt keinen neuen Hostlauf und keine privaten Bildschirmaufnahmen.
Aus `NERVA_Modell/research` prüfen oder mit `write` neu erzeugen.

```bash
python3 -B -m unittest action_effect.affordance_opponent_probe.test_eligibility_diagnostic
python3 -B -m action_effect.affordance_opponent_probe.eligibility_diagnostic verify
```
