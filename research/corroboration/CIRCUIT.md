# Vorabfestlegung · An welcher Stelle lohnt eine Beobachtung?

Ausgangspunkt ist die [bisherige Schaltung](../capability_lab/CHOICE.md).
Wiederum kehrt der erste Unterricht bei 16 von 128 gelernten
Reizpaaren die Zuordnung um. Je Welt sind acht der Änderungen
tatsächlich gültig und acht Lehrfehler. Welche davon zutreffen,
entscheidet das Los erst nach Festlegung der bisherigen Eingaben.
Eine identische zweite Welt mit vertauschten Gültigkeiten prüft
die Informationsgrenze. Ungesehene Kombinationen bleiben unverändert.

## Was zusätzlich beobachtbar wird

In einer getrennten früheren Folge von 64 zweifelsfrei bestätigten
binären Ereignissen geben acht Beobachter ihren Bericht ab.
Ihre Trefferraten sind 0,97, 0,91, 0,80, 0,69, 0,60, 0,48,
0,37 und 0,28. Diese Zuordnung zu den Eingängen wird pro Welt
permutiert. Die Bestätigung erfolgt erst im Anschluss als
Lehrerimpuls. Es gibt keinen globalen Reward. In der Testzeit
dürfen Beobachter ihren Bericht nur auf Anfrage abgeben. Bei
gleicher Welt und Reiz sind diese potentiellen Antworten für
alle Regeln identisch. Nur die Auswertung hat Zugriff auf alle.
Die Unabhängigkeit der Fehler im Hauptversuch ist erzeugt.

Je Quelle und gemeldetem Bit führt ein Eingang zu zwei Ausgängen.
Die Richtung der Paarregel bestimmt, ob eine lokale Spur
für oder gegen einen Kontakt zählt. Seine Stärke ist
`(1 + positive Spuren) / (2 + alle Spuren)`. Gegenprobe
mit gewöhnlicher Paarregel. Pro Fenster sendet derselbe Kanal
wegen der Refraktärzeit höchstens einmal. Es müssen bereits
die Herkunft und die Zuordnung zu solchen Kanälen vorliegen.
Bei widersprüchlichen Werten für denselben Ursprung wird die
Eingabe zurückgewiesen. Die Regel schließt versteckte Abhängigkeit
zwischen unterschiedlich benannten Quellen nicht aus.

## Ablauf und Grenzen

* Der bisherige hemmende Ausgang ist die Vorgabe. Bei gegensätzlichen
  eindeutigen Spannungsabständen der frühen und der späten Stufe
  löst eine Koinzidenzzelle die Rückfrage aus. Sie bekommt weder
  den Reiz noch die Zielantwort. Die Behauptung, eine zusätzliche
  Beobachtung helfe, wird auf allen 256 Fällen je Welt bewertet.
* Die zwei größten Beträge des Unterschieds zwischen den nach
  Meldung 0 und 1 erlernten Gewichten zum Ja-Ausgang bestimmen,
  welche Beobachter abgefragt werden. Die Auswahl ist vorgegeben,
  die Gewichte werden gelernt. Die Entscheidung folgt der größeren
  Summenspannung, bei Abstand bis 0,00001 bleibt die Vorgabe.
* Hauptvergleich mit der bisherigen Hemmung auf den 16 Streitfällen.
  Getrennt richtige Ausnahmen, abgewiesene Fehler, alle 256 Fälle,
  neue Reize und Anfragen zählen. Vergleich mit der unteren Stufe,
  mit zufällig gewählten Quellen, mit der gleichen Zahl zufällig
  platzierter Anfragen, mit zwei Wiederholungen derselben Quelle
  und mit allen acht. Kosten zählen einzeln angefragte Berichte.
  Stille und Doppelimpulse der bisherigen Schaltung sind Fehler.
* Zusätzlich stammen bei gleicher Schaltung alle befragten Quellen
  von einem Abschreiber des ersten Unterrichts, oder die zwei
  ausgewählten Quellen sind nach dem Unterricht systematisch
  invertiert. Damit prüfen wir, was ein Bruch der Annahmen kostet.
* 32 bisher unbenutzte Lose 12451 bis 12482, zwei komplementäre
  Wahrheitsbelegungen pro Los. 4 000 gepaarte Ziehungen ganzer
  Lose mit Start 12484, beide Belegungen bleiben zusammen.
  Alle Verfahren werden auf genau denselben ersten Unterricht
  angewandt. Eine zusätzliche Abfrage kostet Information. Ein
  kostenloser Gewinn gegenüber einem Modell ohne Abfrage lässt
  sich daraus nicht ableiten.
