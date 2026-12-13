# H228 · Zwei Gruppen hemmender Muster blockieren die zweite Vorhersage

[Plan](H228.md) · [Nachrechnung](shifted_effect.py) · [Tests](test_shifted_effect.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/499d9aca7d46b1ff2174dfca74546ec05ba2ddab/research/validation/CheckShiftedEffect.lean)

**In fünf Fällen sagte das Netz nach der ersten Taste bei
zurückgesetztem Terminal eine weitere Taste voraus. Bei sichtbarer
alter Ausgabe entfielen alle fünf Vorhersagen.** Sowohl die
erhaltenen als auch die neu belegten Felder lieferten jeweils
allein mehr als die insgesamt acht zulässigen Hemmungen.

## Gleiche erste Taste zwei Zeilen tiefer

Wir prüften die Aufnahmen aus [H227](H227.md) und die Bedingung
mit äußerem Zurücksetzen aus [H223](H223-results.md). Beide
verwendeten den eingefrorenen Lernstand von [H220](H220-results.md).
Beim ersten Blick auf den Folgeauftrag stimmten in allen acht
Paaren die durch die lokalen Spuren ausgelesenen Feldwerte in
H227 mit den Feldwerten des zurückgesetzten Bilds überein.

Sechsmal sandte das Netz auch dieselbe erste Taste. Bei 20
unterschieden sich die Tasten `h` und `p`, bei 25 `e` und `h`.
Diese beiden Paare entfielen für den Vergleich der Tastenwirkung.

In jedem der sechs Paare änderten sich auf beiden Seiten je
702 überlappende 8 × 8-Felder im Sensorbild vor der Projektion.
Die Menge ihrer Positionen lag in H227 genau 38 Pixel tiefer.
Das entspricht zwei Terminalzeilen. Vergleicht man die Werte
an den so zugeordneten Orten, unterscheiden sich die beiden
Wertfolgen in allen sechs Paaren sowohl vor als auch nach dem
Anschlag. Wir haben für die Auslese kein Bild verschoben.

## Woher die Hemmung kommt

Die Vorhersage einer Taste verlangt mindestens eine Erregung
und höchstens acht Hemmungen. Jedes vertraute Muster zählt pro
Bahn einmal über alle Orte. Die Tabelle zeigt für jede nach dem
Zurücksetzen aktive Bahn die Beiträge in H227. Bei 23 blieb
nach `e` die Vorhersage auf beiden Seiten aus.

| Auftrag | Taste gesendet | Vorhersage nach Reset | Erregungen | Hemmungen gemeinsam | Nur H227 erhalten | Nur H227 neu belegt | Hemmungen gesamt |
|---|---|---|---:|---:|---:|---:|---:|
| 18 | l | s | 17 545 | 0 | 19 | 60 | 79 |
| 19 | p | w | 17 906 | 4 | 10 | 32 | 46 |
| 21 | p | w | 18 358 | 0 | 10 | 58 | 68 |
| 22 | p | w | 17 395 | 8 | 10 | 58 | 76 |
| 24 | p | w | 16 888 | 4 | 10 | 32 | 46 |

Erhalten bedeutet, dass der **projizierte Wert** am selben Ort
vor und nach dem Anschlag gleich war. Der Rohwert kann dabei
wechseln. Neu belegt bedeutet, dass sich der projizierte Wert
am Ort änderte. Dieselbe Kennung kann schon vorher anderswo
vorgekommen sein. In diesen sechs Paaren erschien kein nur in
H227 vorhandenes Muster in beiden Gruppen. Schon ohne die
gemeinsamen Hemmungen überschritt jede Gruppe in jeder der
fünf Zeilen die Toleranz.

## Gegenrechnung und Grenzen

Mit der Schnittmenge der Muster beider Bilder ergaben sich in
allen sechs Fällen dieselben feuernden Vorhersagebahnen wie
nach dem Zurücksetzen. Die Vereinigung ergab keine Vorhersage.
Nur bei 18 fehlten in H227 überhaupt Muster der Vergleichsansicht.
Alle 31 ergänzten Muster erregten die Bahn für `s`. Die 79
Hemmungen blieben bestehen. Lean zeigt, weshalb bei vorhandener
Erregung ein Überschreiten der Toleranz durch Hinzufügen weiterer
Muster bestehen bleibt.

Beide Rechnungen verwenden Wissen aus der Kontrollgruppe und
dienten allein der Diagnose. Keine ging ins Modell oder an den
Gast. Die Prüfung endet vor der zweiten Motorwahl. Gleiche
Feldwerte garantieren keinen gleichen Motorzustand. Auch die
Vergleichsbahn kann zum falschen Befehl führen. Bei 22 und 24
begann nach dem Zurücksetzen `pwd`, obwohl `ls` gefragt war.

## Wiederholung

Ab `research/` mit den privaten H220-, H223- und H227-Archiven
in einer auf 8 GiB begrenzten Prozessgruppe ohne Swap. Für die
Ergebnisdatei einen freien Pfad verwenden.

```sh
python -B -m unittest intrinsic.test_shifted_effect
python -B -m intrinsic.shifted_effect "$INTR" "$INTR/setup-H228/results.json"
```

SHA-256 der Auswertung
`e4e70311c8144f9a03c648faf2f6de86f8c71449f74b5e741922be6f5be9958a`.
