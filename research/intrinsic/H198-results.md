# H198 · Warum tippt das Netz dieselbe Taste immer wieder?

[Vorab festgelegter Vergleich](H198.md) · [VM-Versuch](H197-results.md) · [Nachrechnung](feedback_motor.py) · [Tests](test_feedback_motor.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/0fd09a5e0a5d76f08639fb8df382165ff7575d84/research/validation/CheckFirstError.lean)

**In 311 von 360 freien Prüffenstern unmittelbar nach einer eigenen
Taste gab der Motor diese Taste erneut aus. Ohne die aktuelle lokale
Bildmeldung wären es 14 gewesen. Keine der 24 falschen ersten
Tasten ließ sich damit korrigieren.**

Für jedes Fenster startete die Rechnung am gemessenen Motorzustand.
Ein Durchgang reproduzierte die vollständige Motorik. Im zweiten
fehlten nur die aktuellen Übertragungen der lokalen visuellen Zellen
an die Motorzellen. Der bisherige Einfluss dieser Verbindung war in
beiden Startzuständen erhalten. Kein alternativer Anschlag gelangte
in die VM. Das nächste Fenster begann wieder beim wirklichen Verlauf.
Eine Vorhersage des vollständigen Verhaltens ohne diese Verbindung
ist damit ausgeschlossen.

| Freie Phase | Nach eigener Taste | Wiederholt | Ohne Übertragung | Zur Wiederholung gewechselt | Davon weg |
|---|---:|---:|---:|---:|---:|
| Übung view | 65 | 52 | 0 | 52 | 0 |
| Übung reset | 65 | 46 | 1 | 45 | 0 |
| Test view 4 | 90 | 72 | 3 | 69 | 0 |
| Test reset 4 | 90 | 82 | 1 | 81 | 0 |
| Test view 8 | 90 | 81 | 3 | 78 | 0 |
| Test reset 8 | 90 | 90 | 7 | 83 | 0 |

Die beiden letzten Spalten zählen die Wirkung beim Zuschalten des
visuellen Wegs. In diesen Fenstern änderte er die Wahl ausschließlich
hin zur Wiederholung. Eine Pause unterbricht die Folge. Die
360 Prüffenster gehören zu 24 Aufgaben ab vier gespeicherten
Zuständen derselben Entwicklung. Sie sind keine unabhängigen
Wiederholungen des Versuchs.

## Wann die Kopplung nützlich erscheint

Während der Vorführung sah das Netz je Verlauf 20 neu getippte
Buchstaben. Der interne Vorschlag stimmte in view achtmal und in
reset neunmal mit diesem Buchstaben überein. Ohne den lokalen Weg
traf er jeweils einmal zu. Die passenden zusätzlichen Vorschläge
fielen in gesperrte Beobachtungsfenster. Das Labor tippte dort selbst.

In allen 16 Übungen und allen 24 Prüfungen lag der erste Fehler
beim ersten eigenen Anschlag. In diesem Fenster feuerte jeweils
keine lokale visuelle Zelle. Die beiden Rechnungen ergaben dieselbe
Taste. Eine Abschwächung der Wiederholung im Folgefenster kann
diese erste Auswahl nicht nachträglich ändern. Die Beobachtung
begründet den Vergleich mit früher einsetzender Eigenhemmung in
[H199](H199.md). Ein Erfolgssignal oder eine Vorgabe der nächsten
Taste wurde nirgends verwendet.

## Reichweite und Nachprüfung

Lean formalisiert den Rang aus Impulszahl, Zeitpunkt des ersten
Impulses und Ankünften aus dem Kern. Ändert sich nur der Rang einer
Bahn, muss bei einem Wechsel zwischen zwei eindeutigen Siegern diese
Bahn einer von beiden sein. Damit beim Abschalten einer Wiederholung
die richtige andere Taste gewinnt, muss sie die übrigen unveränderten
Bahnen bereits eindeutig anführen und die veränderte Bahn schlagen.
Ein Gleichstand unter den verbleibenden Spitzen genügt nicht.

Die Nachrechnung prüfte alle 21 760 Takte der 680 Fenster und die
Motorzustände an 28 Abschnittsenden. Die Auswertung verglich die
tatsächlichen Anschläge erst im Anschluss mit dem Auftrag. Ab
`research/` werden die privaten H197-Aufzeichnungen und der geprüfte
H135-Motor benötigt. Die Ausgabedateien müssen neu sein.

```sh
python -B -m unittest intrinsic.test_feedback_motor
python -B -m intrinsic.feedback_motor "$INTR/H197" train "$INTR/check-H198/train.json"
python -B -m intrinsic.feedback_motor "$INTR/H197" tests "$INTR/check-H198/tests.json"
```

SHA-256 der Lern- und Prüfberechnung in dieser Reihenfolge

- `50b9e5966f2e81b768dda76988486d1a6d0e170d14a9265e09ba2dcd453d9e0b`
- `14adaebd3cf3bc4da634f1e3648ec53335f8e43aa29c7f3b42fb9c40835cf7e6`
