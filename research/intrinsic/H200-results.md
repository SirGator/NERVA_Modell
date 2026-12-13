# H200 · Eine Bestätigung schützt vor Störungen und erschwert den ersten Abruf

[Versuchsplan](H200.md) · [Berechnung](contact_hysteresis.py) · [Tests](test_contact_hysteresis.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/f50f37654695d3e34b600e6b4da6748cac2e184f/research/validation/CheckContactHysteresis.lean)

**Nach zwei gleichen Beobachtungen hielt der neue Schalter in allen
650 künstlichen Zeichenpaaren eine einzelne Störung aus. Nach zwei
abweichenden Beobachtungen wechselte er in allen 650 Fällen. Bei den
wirklich erlebten Folgen sank die Zahl eindeutiger Treffer nach acht
Übungen in jedem der vier Verläufe.**

## Ein zusätzliches Bit pro Kontakt

Ein lokaler Kontakt hat ein Gewicht von null bis vier. Wie in der
Grundregel ändert die Kopie der zugehörigen eigenen Taste das Gewicht
um einen Schritt. Ein vorhandenes visuelles Merkmal hebt es an, ein
fehlendes senkt es. Die Korrektur beruht allein auf Beobachtungen.
Ohne Kopie ändern sich weder Gewicht noch Leitung. Ein fehlender
Erfolg kann das Gewicht nicht von außen herabsetzen.

Die Grundregel leitet ab Gewicht eins. Die Variante mit Hysterese
schaltet bei zwei ein und bei null aus. Bei eins entscheidet der
bisherige Zustand. So kann dieselbe Stärke nach einer ersten
Beobachtung noch stumm sein und nach zwei Treffern mit anschließender
Störung weiter leiten. Das Bit speichert lokale Vorgeschichte.
Bei 29 × 1 024 Musterkontakten wären das dicht gepackt 3 712 Byte.
Die getrennte Nachrechnung benutzt Boolesche Felder.

Die dritte Bedingung ist die [positive Zusatzfestigung aus H195](H195-results.md).
Sie hebt bei passender kurzer Spur das Gewicht zusätzlich an. Alle
drei Regeln erhielten dieselben Bildwechsel und Kopien der wirklich
ausgeführten Tasten einschließlich der letzten Kopie aus H131.
Keine alternative Antwort floss in die Gastversuche zurück.

## Nachrechnung der vier Debian-Verläufe

Die Messung verwendet die 26 Bildwechsel aus H136. Jeder Eintrag
nennt die eindeutigen Antworten nach vier und acht Übungen.
In allen übrigen Fällen blieb die lokale Antwort aus.

| Verlauf | Grundregel | Positive Zusatzfestigung | Hysterese | Leitend nach 8, Basis → Hysterese |
|---|---:|---:|---:|---:|
| [H197](H197-results.md) view | 10 → 10 | 10 → 10 | 4 → 6 | 1 323 → 559 |
| H197 reset | 7 → 11 | 7 → 11 | 3 → 5 | 2 553 → 576 |
| [H199](H199-results.md) view | 13 → 21 | 13 → 21 | 5 → 13 | 2 381 → 1 487 |
| H199 reset | 15 → 18 | 15 → 18 | 7 → 13 | 3 098 → 1 463 |

Die Summe über vier abhängige Verläufe nach acht Übungen sank von
60 auf 37 bei 104 Prüfungen. Bei H197 reset verlor der Schalter
alle elf ursprünglichen Zuordnungen und gewann fünf andere. Die
Gesamtzahl allein verdeckt diesen Austausch.

| Unter l, s, p, w, d | Basis und Zusatz nach 4 → 8 | Hysterese nach 4 → 8 |
|---|---|---|
| H197 view | sw → sw | keine → keine |
| H197 reset | wd → lswd | keine → keine |
| H199 view | w → lspw | keine → pw |
| H199 reset | lw → lspw | l → ls |

Ein einzelnes gemeinsames Auftreten genügt der Hysterese nie, um
einen leeren Kontakt einzuschalten. In H199 view erlebten acht der
21 verschiedenen Buchstaben nur einen passenden Bildwechsel.
Wie oft eine Beobachtung vorkommt, wirkt somit auf die Prüfung
der Schaltregel zurück.

## Echte Zeichenmuster in konstruierten Folgen

A und B bezeichnen zwei verschiedene der 26 H136-Muster, jeweils
an derselben isolierten Bahn. Die Auswertung prüft anschließend
beide Muster einzeln. Die 650 geordneten Paare teilen sich dieselben
26 Vorlagen. Sie sind keine unabhängigen Wiederholungen in der VM.

| Geschichte | Abrufziel | Grundregel | Zusatz | Hysterese |
|---|---|---:|---:|---:|
| A | A einmal je Buchstabe | 26/26 | 26/26 | 0/26 |
| A A | nur A | 650 | 650 | 650 |
| A A B | nur A bei einzelner Störung | 6 | 6 | 650 |
| A A B B | nur B beim Wechsel | 650 | 6 | 650 |
| A B A B | nur B | 650 | 6 | 3 |
| A A B A B A | nur A | 650 | 6 | 650 |

Bei A B A B ergab die Hysterese 642-mal keine Antwort, dreimal nur
A, dreimal nur B und zweimal beide. Bei A A B A B A blieb immer A
abrufbar. Die zuerst wiederholte Beobachtung kann selbst falsch sein.
Die Schaltung kann die Herkunft einer Bestätigung nicht prüfen.

Lean zeigt für beliebige Folgen die Übereinstimmung der Gewichte mit
der Grundregel und die mögliche Abweichung der Leitung nur bei eins.
Für beliebig überlappende Mengen leitet nach A A B genau A, nach
A A B B genau B. Bei disjunkten Mengen führt strikter Wechsel ab
leerem Start dauerhaft zu Stille. Nach zwei anfänglichen A bleibt
stattdessen A bei jedem weiteren Wechsel B A erhalten. Vier eigene
Kopien ohne das betreffende Merkmal löschen auch den stärksten
Kontakt. Passive Fenster haben diese Wirkung nicht. Diese Aussagen
gelten für die Schaltung. Sie zeigen weder aktives Warten noch
Schutz gegen absichtlich irreführende Bestätigung.

## Nachprüfung

Die Nachrechnung bestätigte alle 544 Lernfenster und acht gespeicherten
Zwischen- und Endstände der lokalen Rechnung. Auch die beiden Antriebe
der Grundregel und der Zusatzfestigung in H195 stimmten an allen fünf
Messzeitpunkten der 650 Paare überein. Ab `research/` mit den privaten
H136-, H195-, H197- und H199-Archiven und freiem Ausgabepfad

```sh
python -B -m unittest intrinsic.test_contact_hysteresis
python -B -m intrinsic.contact_hysteresis "$INTR" "$INTR/setup-H200/results.json"
```

SHA-256 der Auswertung
`69db609dedfa740ec9a6bab021a693a4f3a3787089edf9f47aade82202905954`.
Die Anschlussprüfung [H201](H201.md) untersucht vorläufige Leitung
bei einer ersten Erfahrung.
