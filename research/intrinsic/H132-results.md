# H132 · Ein gemeinsamer Treffer beim S

In 28 von 40 Gegenproben änderte das sichtbare Ergebnis eines
vorgeführten Anschlags die unmittelbar folgende Motorwahl. Viermal
entsprach die Wahl dem Buchstaben auf dem Bildschirm. **Alle vier
Treffer betreffen dasselbe S in Übung 37**, einmal je Verlauf.
Beim letzten Auftreten desselben Bildes in Übung 40 wählte kein
Verlauf S. Während der Vorführung war die Tastatur für das Netz
gesperrt. Kein solcher Treffer erzeugte einen Anschlag im Gast.

## Was hat der Bildwechsel bewirkt?

Der [vorher festgelegte Vergleich](H132.md) umfasst die Übungen
33, 34, 37 und 38 der vier Fortsetzungen aus [H131](H131.md).
Das Netz mit einer Million verbundenen Kernzellen sah die Folgen
von L, S, P, W und D je achtmal. Der [Nachlauf](phase_imitation.py)
prüfte 256 Originalfenster und 72 wiederholt durchlaufene
Fenster vor dem Eingriff. Alle stimmten mit der Aufzeichnung
überein. Für jede Gegenprobe blieb genau beim ersten Sichtkontakt
mit dem Ergebnis des Tastendrucks das vorherige Sensorbild stehen.
Danach endete die Gegenprobe. Die sichtbare Änderung umfasst
auch den Cursor. Der Eingriff fand ausschließlich in einer Kopie
außerhalb des Gasts statt.

| Messung in den 40 Fenstern | Neues Bild | Voriges Bild | Paare mit Unterschied |
|---|---:|---:|---:|
| Motorwahl entspricht gezeigter Taste | 4 | 0 | 4 |
| Impulse an allen Motorzellen | 827 | 369 | 37 |
| Ankünfte an der jeweils passenden Motorzelle | 18.183 | 16.301 | 39 |
| Eigene Impulse dieser Motorzelle | 36 | 13 | 13 |

Mit dem neuen Bild blieben zwei Entscheidungen still, mit dem
vorigen neun. Die Gesamtzahl der Kernimpulse änderte sich bei
allen 40 Eingriffen. Jeder Verlauf änderte sieben von zehn
Motorwahlen. Für das S in Übung 37 ergab sich folgendes Bild.
Die Fenster sind im Übungsjournal ab null gezählt.

| Verlauf | Fenster | Motorwahl neu / vorher | Impulse der S-Zelle neu / vorher | Alle Motorimpulse neu / vorher |
|---|---:|---|---:|---:|
| Poisson | 66 | S / H | 3 / 1 | 30 / 5 |
| Poisson ¼ | 194 | S / U | 3 / 0 | 37 / 7 |
| Regelmäßig | 322 | S / H | 3 / 0 | 34 / 3 |
| Regelmäßig ¼ | 450 | S / U | 3 / 0 | 41 / 6 |

## Wie ungewöhnlich ist die Differenz?

Für die feste Tabelle der 40 Wahlpaare gibt es 14.250.600
Möglichkeiten, den fünf Zielbuchstaben fünf verschiedene der
29 Ausgänge zuzuordnen. Dieselbe Zuordnung gilt für alle Paare.
559.345 davon erreichen eine Trefferdifferenz von mindestens
vier zugunsten des neuen Bildes. Das entspricht 3,93 Prozent
dieser Zuordnungen. Die physischen Tasten blieben im Versuch
unverändert.

[Lean](https://github.com/SirGator/NERVA_Math/blob/b73f2013d8d4724c321434c8fce8b80b52352220/research/validation/CheckMotorImitation.lean)
beweist die Anzahl der Zuordnungen, eine Schranke durch die
Wechselzahl und die Summenidentität für das Histogramm. Der
Mittelwert der Differenz über alle Zuordnungen ist hier 7/29,
weil mit neuem Bild sieben zusätzliche Wahlen vorliegen.
Ein Gegenbeispiel erreicht sogar eine Differenz von acht durch
eine einheitliche Reaktion auf jede Bildänderung.

Die 3,93 Prozent sind eine Eigenschaft der gespeicherten
Entscheidungen. Die Ausgänge haben verschiedene Vorgeschichten.
Alle vier Verläufe teilen sich einen Startzustand und dieselben
Vorführbilder. Der Vergleich liefert keine Irrtumswahrscheinlichkeit
für die Hypothese, dass NERVA Nachahmung gelernt hat.

## Prüfung an den übrigen Vorführungen

Ergänzend haben wir alle bereits aufgezeichneten Wahlen nach
einem S betrachtet. Das Sensorbild nach S war in allen 16 Fällen
bytegleich. Die Reihenfolge der Spalten entspricht der Tabelle oben.

| Übung | Poisson | Poisson ¼ | Regelmäßig | Regelmäßig ¼ |
|---|---|---|---|---|
| 33 | N | N | J | B |
| 36 | Q | Q | Q | S |
| 37 | S | S | S | S |
| 40 | C | C | R | C |

In Übung 39 wählten sogar alle vier Verläufe S nach **P**.
In den 40 zusätzlichen Beobachtungen stimmte nur eine Wahl
mit dem gezeigten Buchstaben überein. Für diese Zusatzbeobachtungen
gab es keine Gegenprobe. Das gemeinsame S bleibt ein zeitlich
begrenzter Befund. Ob die Buchstabenform, eine andere sichtbare
Änderung oder die zeitliche Abfolge den Ausschlag gab, ist offen.

## Reproduktion

Aus `NERVA_Modell/research` mit dem abgeschlossenen H131-Archiv
in DATA und einem privaten Zielordner SETUP außerhalb des Archivs.
Die Videopositionen der Übungen stehen im lokalen H131-Film.

```bash
umask 077
python3 -B -m unittest intrinsic.test_phase_imitation
python3 -B -m intrinsic.phase_imitation "$DATA" "$SETUP/imitation.json"
python3 -B - "$DATA/train/journal.jsonl" <<'PY'
import json, sys
from collections import defaultdict
with open(sys.argv[1]) as f:
    rows = list(map(json.loads, f))
choices = defaultdict(list)
for a, b in zip(rows, rows[1:]):
    if a["external"] and a["external"] != ["ret"]:
        assert a["after"] == b["image"] and not b["sent"]
        key, = a["external"]
        choices[a["episode"]+33, key].append((b["sensor"], b["net"]["keys"] or ["-"]))
for when, group in choices.items():
    print(when, {h for h, _ in group}, [v[0] for _, v in group])
PY
```
