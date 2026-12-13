# H210 · Die erste vorhergesagte andere Taste

[Plan](H210.md) · [Bau](evidence_build.py) · [Nachlauf](evidence_replay.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/d578fb5454ba87a89155dd7367da723c6dcd0660/research/validation/CheckEvidenceGate.lean)

**Wenn eine eigene Taste beim nächsten Blick keinerlei lokales
Änderungsmerkmal hinterlässt, genügt es, die Aktualisierung dieser
einen Musterzelle auszusetzen. Im Nachlauf von [H209](H209-results.md)
ergibt sich daraus bei Index 200 die Vorhersage Leerzeichen statt l.**

## Was erhalten bleibt

Der unveränderte H203-Anfang enthält den vollständigen Zustand
nach acht Übungen. Jede eigene ausgeführte Taste erzeugt weiterhin
eine Kopie. Auch bei einer leeren Änderung wird der lokale Antrieb
vor dem Lernen berechnet und die Kopie zieht 128 Einheiten ab.
Bei leerer Menge bleiben jetzt die bisherigen Gewichte und
Leitungen der betroffenen Zelle erhalten. Ohne eigene Kopie
lernt die Musterzelle ohnehin nichts dazu. Der rekurrente Kern,
die Homöostase, die Motorik und der Ausleser bleiben unverändert.

Ob die Eingabe richtig war, ob das Labor eine Taste betätigt
hat und welche Wirkung erwartet wurde, geht in diese Entscheidung
nicht ein. Beide Vorzeichen eines Bildwechsels zählen. Die Regel
liefert keinen positiven Wert für das Ausbleiben einer Handlung.

## Vorhersagegrenze

Wir führten das Netz mit den 272 Lernbildern und 408 Prüfbildern
aus H209 sowie den zugehörigen Eigenkopien aus. Der unabhängige
lokale Nachlauf bestätigte die Gewichte und die Leitung an den
vier Lernenden. In clean waren beide Lernzustände und alle zwölf
Prüfendzustände bytegleich mit den Originalen. In erase unterbrachen
wir die Rechnung auch nach dem achten Fenster, direkt nach der
ersten ausgesetzten Aktualisierung. Nach erneutem Laden stimmten
alle Aufzeichnungen und der gesamte Zustand nach 68 Fenstern
mit der durchgehenden Rechnung überein.

| Index ab null | Beobachtung im gestörten Verlauf |
|---:|---|
| 143 | Erste eigene Kopie ohne Änderungsmerkmale |
| 163 | Die frühere Regel verliert die Zuordnung für l |
| 188 | Bei der Vorführung feuert die l-Musterzelle nur mit der neuen Regel. Der gesperrte Vorschlag wechselt von r zu l |
| 190 und 193 | Andere Motorimpulse bei gleicher Auswahl |
| 200 | Erste andere freie Wahl. Bei beiden Regeln bleibt das lokale Feld in diesem Fenster stumm |

Bis einschließlich 200 liegen zehn ausgesetzte Aktualisierungen
vor. Im gesamten **festgehaltenen** Lernverlauf sind es 22.
Die zwei weiteren Änderungen gesperrter Vorschläge bei 238 und
257 liegen außerhalb der Vorhersagegrenze. In den eingefrorenen
Prüfungen ändern sich bei vorgegebenen Eingaben keine Vorschläge.
Die zwölf gestörten Prüfungen beruhen aber schon auf einem erzwungenen
Lernverlauf. Die Übereinstimmung der rekurrenten Zustandsbytes an
allen 28 Endpunkten gilt ebenfalls für diese festen Eingaben.
[H211](H211.md) prüft den Wechsel mit neuen Gastbildern.

## Mathematische Grenze

Lean zeigt, dass sich bei fester Eingabefolge exakt dieselbe
lokale Kontaktentwicklung ergibt, wenn man alle leeren Lernkopien
entfernt und die alte Regel auf die übrige Folge anwendet.
Das erlaubt kein Überspringen von Zeit oder Motorschritten.
Wiederholt man ein falsches **nichtleeres** Muster viermal mit
eigener Kopie, bleiben genau dessen Kontakte auf Stufe vier.
Alle anderen fallen auf null. Bei zwei disjunkten Mustern mit
mindestens acht Merkmalen kann dadurch die lokale Schwellenaussage
vollständig umkehren. Die Regel schützt gegen fehlende Evidenz.
Die Herkunft tatsächlich vorhandener Merkmale bleibt offen.

## Nachvollziehen

Ab `research/` in einer separaten Kopie der privaten Eingaben
einschließlich H209 und dessen Kontaktprüfung, mit freiem Ziel H210.

```sh
python -B -m intrinsic.evidence_build "$INTR/H210"
python -B -m intrinsic.evidence_replay "$INTR/H210" train
python -B -m intrinsic.evidence_replay "$INTR/H210" tests
```

SHA-256 der beiden Nachläufe in dieser Reihenfolge

- `203e7161a3627622a5940c22936c033af0f08d85a80912e0379dc3186d009059`
- `723fffe2f60556ddf13e227e9cd15481d1ed6fa2f94b5db63116054733b2ca02`
