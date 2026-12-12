# H115 · Aus T wird eine Pause

**In allen sechs aktiven Vergleichen änderte sich die erste freie
Entscheidung von T zu Stille.** Dazu wurden die beiden Änderungsebenen
für das erste eigene Fenster nach der leeren Vorschau unterbrochen.
In den 22 Kontrollvergleichen stimmten sämtliche beobachteten
Entscheidungen und Messungen sowie die vollständigen Endzustände überein.

[Vorab festgelegter Eingriff](H115.md) · [H114 im Gast](H114-results.md) ·
[Programm des Nachlaufs](pool_preview.py)

| Zustand | Auftrag im ersten eigenen Fenster | ON | OFF | Original | Ohne Änderung |
|---|---|---:|---:|---|---|
| Vor Unterricht | contents | 0 | 3.414 | T | Pause |
| Vor Unterricht | location | 0 | 3.422 | T | Pause |
| Plastisch geübt | contents | 0 | 3.425 | T | Pause |
| Plastisch geübt | location | 0 | 3.426 | T | Pause |
| Mit festen Gewichten geübt | contents | 0 | 3.425 | T | Pause |
| Mit festen Gewichten geübt | location | 0 | 3.426 | T | Pause |

Die Entscheidung umfasst jeweils 32 Takte. Schon im ersten 10-ms-Takt
änderten sich Rezeptorimpulse, regionale Impulszahlen und Ankünfte an
Motorzellen. Die Helligkeitsimpulse blieben in jedem Takt gleich.
Der Nachlauf endete bei dieser ersten abweichenden Entscheidung.
Es wurde kein anderes Zeichen in die VM eingegeben. Die weiteren
Bildfolgen nach einer ausgebliebenen Taste sind unbekannt.

Die 22 Kontrollen setzen sich aus 14 Fällen mit bereits sichtbarer
Zeile und acht weiteren Fällen ohne aktivierte Änderungsebenen
zusammen. Der Vergleich nutzt Zustände vor und nach den Übungen,
darunter zweimalige Verwendung derselben Endstände mit einem anderen
Auftrag. Die sechs aktiven Fälle unterscheiden sich im Auftrag
oder in der Vorgeschichte. Sie liefern keine unabhängigen Wiederholungen.

### Was ist an der Änderung beteiligt?

Die Zeile verlangte je nach Wort einen Befehl für den Inhalt oder
den Pfad des Ordners. T war für keine dieser beiden Lösungen der
richtige Anfang. Die gleiche Reaktion vor dem Unterricht und nach
Übungen mit festen Gewichten spricht gegen die Interpretation als
erlernte Antwort.

Zwischen beiden Aufträgen ist der übrige Bildschirm bis zum ersten
Tastendruck gleich. **Zwischen leerem Blatt und Auftrag** wechseln
zusätzlich 198 Pixel bei y = 26 und x = 105 bis 302. Der Eingriff
von H115 umfasst beides. Für eine Zuordnung zur Zeile selbst ist
ein weiterer räumlich getrennter Eingriff nötig. [H118](H118.md)
prüft beide Bereiche getrennt. Das Vorgehen entspricht
der Unterscheidung im [Lean-Modell](https://github.com/SirGator/NERVA_Math/blob/62b10425612776fd916a2358383275a5fe6723ee/research/validation/CheckTerminalPreview.lean).

### Wiederholung

Im selben Umfeld wie H114 nach Prüfung der Originale. ARC enthält
beide Aufnahmen, J ist ein neuer privater Ordner. Der Bau kontrolliert
die Quellstände des Originalversuchs. Der Nachlauf prüft die Identität
von Vorschau, Ausgangszustand und nicht betroffenen Kanälen.

```bash
umask 077
python3 -B -m intrinsic.pool_preview "$ARC" "$J/programs"
python3 -B -m intrinsic.pool_preview "$ARC" "$J/programs" "$J/preview.json"
```
