# H172 · Reicht eine andere Mischung der beiden Unterrichtsblöcke?

[Versuch H171](H171-results.md) · [Berechnung](lesson_mixture.py) · [Phasen](lesson_phases.py) · [Tests](test_lesson_mixture.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/75f09796cd65112e4d67f1bc178069c8f7ca5b1f/research/validation/CheckLessonMixture.lean)

**Keine Mischung der zwei aufgezeichneten Blöcke liefert für das
letzte Gegenpaar beide gewünschten lokalen Abklingraten.** Das
gilt jeweils für w und x. Die Aussage bezieht sich auf den
vorgegebenen Schaltpunkt null und die gespeicherten Beobachtungen
dieses Lernverlaufs. Sie lässt offen, was weitere reale Erfahrung
mit anderen Bildwechseln bewirken würde.

Wir haben diese Frage nach der ersten Auswertung der Ströme in
H171 gestellt. Es handelt sich um eine nachträgliche Rechnung.
Die zugehörigen Unterrichts- und Prüfaufnahmen sind die Originale
von H156 und H171. Kein zusätzlicher Gastlauf, kein Eingriff in
das Netz und keine Rückmeldung aus der Bewertung.

## Die schwierige Unterscheidung

| Nr. | Text im Gast | Gewünschte lokale Reaktion beim sichtbaren Zeichen |
|---:|---|---|
| 40 | Do not wait. Kindly copy. | Ladung langsam abbauen |
| 41 | Do not copy. Kindly wait. | Ladung schnell abbauen |

Der lokale Strom D wählt langsamen Abbau für D ≥ 0 und schnellen
für D < 0. Beide Male war die Aufforderung am Ende der Zeile.
In den H171-Prüfungen nach dem Unterricht mit wechselnder
Satzstellung blieb der Strom bei **beiden** Zeilen positiv.
Die erste freie Wahl war jeweils eine Kopie. Die Beziehung
zwischen Abklingrate und erster Wahl wurde in H171 mit den
gemessenen Ankünften der Motorzellen getrennt überprüft.

## Was steckt im gemessenen Stromunterschied?

A umfasst die 96 gespeicherten Beobachtungen nach dem passenden
Unterricht mit dem vorigen Bild in H165. B enthält die 96
zusätzlichen Beobachtungen aus dem Zweig `varied`. Dazu gehört
beim ersten Bild der Übergang vom Schlussbild aus A. Wir ziehen
die Zählerstände voneinander ab und rekonstruieren sie außerdem
aus den Bildfolgen und den gemessenen Erregungen. Auch bei einer
rein rechnerischen Betrachtung von B bleibt dieser Übergang
erhalten.

Für einen Kontakt mit Eingang x und Erregung z seien X, Z und P
die Summen der x, z und xz über n Beobachtungen.
Der Koeffizient ist C = nP − XZ. Jede Zelle addiert über ihre
Kontakte die Beiträge C(nq − X), wobei q der jeweilige Wert
aus der vorigen Bildschirmansicht ist. In einer Differenz
zwischen zwei Testbildern fällt der konstante Anteil weg.

Lean zeigt für gleich lange Blöcke die Identität

    C(A+B) = 2 C(A) + 2 C(B) + (X_A − X_B)(Z_A − Z_B).

Bei der Differenz des Stroms zwischen Kopier- und Warteauftrag
verdoppelt sich zusätzlich die Zahl der Beobachtungen. Die
ersten beiden Spalten sind daher viermal der jeweilige
Stromunterschied innerhalb eines einzelnen Blocks. Die dritte
Spalte erfasst den Einfluss der unterschiedlichen Summen
zwischen den Blöcken. Alle Werte sind exakte ganze Zahlen
in Einheiten der lokalen Rechnung.

| Texte | Zelle | Aus A | Aus B | Zwischen den Blöcken | Gemessene Differenz |
|---|---|---:|---:|---:|---:|
| 36 − 37 · Please | w | −5 983 165 440 | 6 106 084 992 | 163 944 000 | 286 863 552 |
| 36 − 37 · Please | x | −5 741 369 856 | 6 072 167 808 | 146 836 800 | 477 634 752 |
| 40 − 41 · Kindly | w | −9 460 388 352 | 1 171 544 064 | −286 355 520 | −8 575 199 808 |
| 40 − 41 · Kindly | x | −9 054 782 208 | 1 187 665 920 | −256 474 944 | −8 123 591 232 |

Bei „Please“ reicht der positive Beitrag aus B für die richtige
Rangfolge. Bei „Kindly“ ist er wesentlich kleiner. Der frühere
Block trägt stärker in die falsche Richtung bei. Bereits die
Rangfolge scheitert. Eine richtige Rangfolge allein genügt
ebenfalls nicht, denn die Ströme müssen zusätzlich auf den
richtigen Seiten von null liegen.

## Beliebige Anzahlen derselben Beobachtungen

Wir vervielfachen die gespeicherten Paare aus A genau k-mal und
die aus B genau l-mal. Beide Zahlen dürfen null sein. Aus den
Summen entsteht je Testbild ein kubisches Polynom für D mit den
Potenzen k³, k²l, kl² und l³. Der Satz `kubisch` beweist diese
Umformung. Die Archivprüfung berechnet alle Koeffizienten aus
den Kontakten, prüft die Messung für k = l = 1 an allen 29
Zellen und vergleicht die vier entscheidenden Zahlenreihen
direkt mit den Definitionen in der Lean-Datei.

* Für l ≤ 3k gilt D₄₀ ≤ D₄₁. Die verlangte Vorzeichenfolge ist
  unmöglich.
* Für l > 3k gilt bereits D₄₀ < 0. Auch der Kopierauftrag hätte
  schnellen Abbau.

Der Satz `untrennbar` deckt alle nichtnegativen ganzzahligen
Vielfachheiten ab. Die Grenze bei 75 Prozent ist eine Aufteilung
für den Beweis. Sie ist keine gemessene Lernschwelle. Die
Rechnung läuft mit mathematischen ganzen Zahlen. Der Gastversuch
blieb bei 192 von höchstens 256 Beobachtungen der aktuellen
Implementierung.

## Was ändert sich beim Auslassen ganzer Zeitfenster?

Als zweite, explorative Kontrolle werteten wir alle 63
nichtleeren Auswahlen der sechs Fenster einer Lektion aus.
Für alle 32 Lektionen gilt jeweils dieselbe Auswahl. Die
aufgezeichneten Paare bleiben erhalten, die Zentrierung wird
mit der kleineren Zahl von Beobachtungen neu berechnet.
Eine Auswahl kann also ein Bild als vorigen Kontext enthalten,
dessen eigene Beobachtung ausgelassen wurde.

Nur eine Auswahl pro Zelle lieferte D₄₀ > D₄₁, nämlich das
sichtbare Vorlagenzeichen und das direkt folgende leere Bild
(Fenster 1 und 2, ab null gezählt). Keine der 63 Auswahlen
erzielte die richtige Kombination der beiden Raten. Das ist
eine Diagnose mit bekannter Laborzeit. Sie steuert keine
Lernentscheidung.

Die Rechnung begrenzt zwei konkrete Erklärungen des Fehlers.
Sie schließt andere Lernfolgen, neue Bildrepräsentationen,
andere lokale Mechanismen und spätere Korrekturen durch eigene
Handlungen ausdrücklich nicht aus. Die Aufrufe zur Nachrechnung
stehen im [Versuchsbericht](H171-results.md).
