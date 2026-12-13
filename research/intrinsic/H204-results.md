# H204 · Warum aus der zweiten Eingabetaste ein m wurde

[Fragestellung](H204.md) · [Nachlauf](switch_evidence.py) · [Motorik](local_motor.py) · [Lean zur lokalen Schwelle](https://github.com/SirGator/NERVA_Math/blob/ce2ad91adb94d9336cce38429c7517d72727fa17/research/validation/CheckLiveProvisional.lean)

**Die Bestätigungsregel hielt in einer Übung 162 aktive Kontakte der
Enter-Zelle zurück. Dadurch entfiel ein Impuls, der zuvor für eine
zweite Eingabetaste gesorgt hatte. Beim Abschalten des gesamten
lokalen Rückwegs für genau dieses Fenster wählten beide Varianten m.**
Auf die Aufgabe passte keine der beiden Handlungen.

## Vom Bildschirm zum Tastendruck

Wir haben die [Kontrolle H199](H199-results.md) und den
[VM-Versuch H203](H203-results.md) nachträglich verglichen.
Alle Indizes beginnen bei null und zählen ab Beginn der jeweiligen
Aufzeichnung. Im Lernlauf belegt view die Fenster 0 bis 135,
reset die Fenster 136 bis 271.

Bei gleicher Vorgeschichte änderte die neue Regel nur die Leitung
von Kontakten mit Gewicht eins. Ein zurückgehaltener Kontakt kostet
16 Einheiten, wenn das zugehörige Merkmal vorliegt. Fehlt es, entfallen
16 Einheiten Abzug. Der Antriebsunterschied ist daher 16 mal die
Zahl der zurückgehaltenen Kontakte ohne Merkmal abzüglich 16 mal
deren Zahl mit Merkmal. Die erstmalige Änderung des Antriebs in
view bei 103 blieb während des gesamten Lernverlaufs ohne Einfluss
auf die lokalen Impulse und die gesendeten Tasten.

In reset unterschieden sich die Leitungen nach Fenster 27 des
Verlaufs und die Antriebe ab Fenster 28. Erst bei 100 im Verlauf
(Gesamtindex 236, Übung 6, zehnte freie Wahl) änderte sich ein Impuls.
Das Netz hatte gerade `qlvusyho` abgeschickt und sah die Folge
dieser eigenen Eingabe. Beide Varianten erhielten dieselbe Kopie
von Enter mit demselben lokalen Abzug von 128.

| Größe im Fenster 236 | H199 | H203 |
|---|---:|---:|
| Antrieb der Enter-Zelle | 96 | −2 496 |
| Lokaler Impuls | ja | nein |
| Motorimpulse für Enter | 10 | 6 |
| Motorimpulse für j und m | je 7 | je 7 |
| Gesendet | Enter | m |
| Ohne lokalen Rückweg | m | m |

Alle 162 zurückgehaltenen Kontakte trafen aktive Merkmale. Bei
Schwelle 8 reichten rechnerisch bereits sechs Abschaltungen aus,
um von 96 auf 0 zu fallen. Von −2 496 aus müssten umgekehrt
157 passende Kontakte hinzukommen, um 16 zu erreichen. Unter
den beiden führenden Motorzellen feuerte m erstmals bei Takt 0
und j bei Takt 1. Die folgenden freien Tasten der Lernläufe
stimmten wieder überein. Das zwischenzeitlich geänderte Bild
und die veränderten Zustände blieben Teil der Lerngeschichte.

## Was sich in den Prüfungen wiederholte

In den Zuständen view4, view8 und reset4 stimmten die bisherigen
eigenen Tasten und die Kernzustände der beiden Reihen überein.
Für 18 Prüfpaare verglichen wir die lokalen Antworten bis einschließlich
der ersten abweichenden eigenen Aktion. Die Tabelle zeigt das erste
abweichende lokale Feuern in jedem betroffenen Paar. Stets war es die
Enter-Zelle unmittelbar nach einer eigenen Eingabetaste. Die Spalte
»mit / ohne« zählt zurückgehaltene Kontakte mit und ohne Merkmal.
Die letzte Spalte gilt für beide Motorrechnungen.

| Zustand und Frage | Index | Antrieb H199 → H203 | mit / ohne | Taste H199 → H203 | Rückweg aus |
|---|---:|---:|---:|---|---|
| view8 Show Inhalt | 107 | −48 → 80 | 0 / 8 | Enter → Enter | Enter |
| view8 Show Ort | 124 | 1 → 65 | 2 / 6 | e → Enter | e |
| view8 Report Inhalt | 145 | 58 → −70 | 8 / 0 | Enter → x | x |
| reset4 Print Inhalt | 280 | 34 → −2 558 | 162 / 0 | Enter → d | d |
| reset4 Print Ort | 297 | 34 → −2 558 | 162 / 0 | Enter → c | c |

In vier dieser fünf Paare wechselte die ausgegebene Taste.
Im ersten Paar reichte der übrige Antrieb für Enter schon aus.
Die sechs Prüfungen von reset8 begannen mit verschiedener Lerngeschichte.
Drei davon änderten ihre Tastenfolge (Show Inhalt und beide Print-Fragen).
Sie bleiben aus der Zuordnung zur unmittelbaren Wirkung des Schalters
ausgeschlossen. Insgesamt änderten sich damit sieben von 24 Folgen.

## Kontrolle und Nachlauf

Der H135-Motornachlauf reproduzierte in beiden Reihen insgesamt
544 Lernfenster und 816 Prüffenster mit 43 520 Takten und 56
motorischen Endzuständen. Die alternative Rechnung unterbrach
nur die lokale Weiterleitung im jeweiligen Fenster und endete
vor dem nächsten Bild. Sie griff weder in den Gast noch in das
Lernen ein. Aussagen über spätere Handlungen mit dauerhaft
unterbrochenem Rückweg lassen sich daraus nicht ableiten.

Ab `research/` mit den privaten Archiven, dem geprüften H135-Bau
und noch freien Zieldateien lässt sich der Vergleich wiederholen.

```sh
python -B -m unittest intrinsic.test_switch_evidence
python -B -m intrinsic.switch_evidence "$INTR" train "$INTR/setup-H204/train.json"
python -B -m intrinsic.switch_evidence "$INTR" tests "$INTR/setup-H204/tests.json"
```

| Ausgabe | SHA-256 |
|---|---|
| train | `cf282d0ad993133810225c0f7ea61e879aca6651f3dda2c0c7470144c6b1356e` |
| tests | `5b1242cd96213bc8592c35b48c9a807e9a1a867d69ffbf27b7bfa241974c8012` |
