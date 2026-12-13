# H208 · Eine Pause trotz 50 Motorimpulsen

[Fragestellung](H208.md) · [Nachlauf](copy_pause.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/11bd717a6f3a17f669120cdc745459f344056a49/research/validation/CheckCopyPause.lean)

**In allen fünf freien Prüfpausen hätte das Netz ohne den lokalen
Abzug für die eigene Tastenkopie den letzten Buchstaben wiederholt.
In vier Pausen blieben alle Motorzellen stumm. In der fünften gab es
50 Motorimpulse und einen Gleichstand.** Die Ergebnisse stimmten
für die [Grundregel H199](H199-results.md) und die [vorläufige
Leitung H203](H203-results.md) bei jeder Pause überein.

## Woran wir eine gehemmte Handlung erkennen

Wir trennten die vom Labor gesperrten Beobachtungsfenster von
freien Entscheidungen. In jeder freien Pause prüften wir dieselbe
Motorik mit allen bisherigen Eingängen und demselben Anfangszustand
noch einmal. Nur beim aktuellen visuellen Rückweg entfiel der Abzug
von 128 für die eigene Taste. Die Kopie selbst blieb erhalten.
Der Vergleich endete jeweils vor dem nächsten Bild.

| Je Reihe | Freie Entscheidungen | Pausen | Stille / Gleichstand | Mit eigener Kopie | Ohne Abzug eine Taste |
|---|---:|---:|---:|---:|---:|
| Lernen | 160 | 26 | 25 / 1 | 9 | 7 |
| Prüfungen | 384 | 5 | 4 / 1 | 5 | 5 |

In 17 Lernpausen fehlte die Kopie. In zwei weiteren lag der
Antrieb von b selbst ohne Abzug bei −1 605. Die übrigen sieben
Lernpausen wurden im Nachlauf zu vier b, zwei z und einem o.
Das o betrifft Fenster 95, in dem unter neun Impulsen h und n
an der Spitze gleich lagen. Die beiden Reihen haben denselben
Ursprung. Ihre identischen Pausen sind keine unabhängigen Belege.

## Die fünf Prüfpausen im H203-Vollfilm

Die Indizes beginnen bei null in der Prüfaufzeichnung. Die Zeiten
bezeichnen das erste angezeigte Bild der Entscheidung im gesamten
Film bei zehn Bildern pro Sekunde. Die eingeblendete Messuhr
beginnt beim Übergang von Übungen zu Prüfungen erneut bei null.

| Index | Filmzeit | Eigene Kopie | Lokaler Antrieb mit → ohne Abzug | Alle Motorimpulse zuvor | Impulse der kopierten Taste zuvor → danach | Alternative |
|---|---|---|---:|---:|---:|---|
| 44 | 03:13,4 | g | −4 → 124 | 0 | 0 → 4 | g |
| 61 | 03:23,4 | g | −4 → 124 | 0 | 0 → 5 | g |
| 143 | 04:11,6 | y | −28 → 100 | 50 | 2 → 7 | y |
| 278 | 05:22,4 | h | −46 → 82 | 0 | 0 → 5 | h |
| 295 | 05:31,3 | h | −46 → 82 | 0 | 0 → 5 | h |

Bei 04:11,6 stand im Terminal `nwppiy`. Die Motorzellen für f und u
lagen in allen drei Kriterien gleichauf. Beide feuerten dreimal,
erstmals bei Takt null, mit je 507 Ankünften aus dem Kern. Der
externe Ausleser sendete bei diesem Gleichstand keine Taste.
Ohne den Abzug stieg der Antrieb für y über die lokale Schwelle
acht. Die sieben Motorimpulse für y hätten die Wahl entschieden.
Die Aufzeichnung zeigt ausschließlich die tatsächlich eingetretene
Pause. Das zusätzliche y wurde nie an die VM geschickt.

## Was die Rechnung erlaubt

Lean beweist für diesen Abzug, dass ein neuer lokaler Impuls eine
Kopie und einen gemessenen Antrieb von −120 bis einschließlich 7
voraussetzt und dann eintritt. Ob daraus eine Taste folgt, hängt
vom Motor ab. Ändert sich nur ein Rang, kann nach völliger Stille
nur diese Bahn gewinnen. Bei einem Gleichstand kann auch eine
unveränderte Bahn gewinnen, falls die andere von genau zwei
führenden Bahnen zurückfällt. Das Gegenbeispiel ist in Lean
geprüft. In den gemessenen Übergängen stieg der Rang der
kopierten Taste jedes Mal.

Die beiden Mechanismen für das Ausbleiben einer Taste müssen
getrennt bleiben. In vier Prüfpausen fehlten Motorimpulse, obwohl
der Verzicht auf die Hemmung eine Taste ermöglicht hätte. Eine
stille Motorik allein belegt daher keine Handlungsunfähigkeit.
Bei den anderen 19 Lernpausen bleibt die Ursache unter diesem
Eingriff offen. In diesen Terminalaufgaben war kein Warten gefordert.
Eine absichtlich gewählte oder richtige Wartehandlung ist hier
nicht nachgewiesen. Es wurde keine Stille als fiktive Taste
bestätigt oder zum Lernen zurückgemeldet.

## Reproduktion

Der Nachlauf prüfte in beiden Reihen zusammen 1 360 Fenster,
43 520 Motortakte und 56 Abschnittsenden. Die zusätzlichen
62 Gegenrechnungen begannen jeweils am zugehörigen ursprünglichen
Zustand. Ab `research/` mit den privaten Aufnahmen, dem geprüften
H135-Motor und einer freien Zieldatei.

```sh
python -B -m unittest intrinsic.test_copy_pause
python -B -m intrinsic.copy_pause "$INTR" "$INTR/setup-H208/results.json"
```

SHA-256 der Auswertung
`ea9cf8985c9aa3f608ec7b86694adf8d78714edd05468e4c7e0056f569f77b4d`.
