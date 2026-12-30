# Wenn eine weitere Übung die gelernte Auswahl stört

Nach zwei Blöcken lösen sechs Netze **108 von 108 Fällen**, nach
einem dritten Block mit derselben Regel **keinen**. Auf einer
Kopie des dritten Stands reicht eine Begrenzung der Eingänge von
32 Vorhersagezellen, um alle 108 Fälle wiederherzustellen. Die Kopie
erhält weder die alten Gewichte noch eine weitere Übung. Dieses
Ergebnis spricht für ein Problem beim Abruf. Es betrifft die sechs
Starts der offenen Suche.

[Modell](README.md) · [Untersuchung](retention.py) ·
[Einzelmessungen](results/visual-caps.json.gz) ·
[Auswertung](results/visual-caps-estimates.json.gz) ·
[Plan für weitere Starts](RETENTION_PLAN.md) · [Prüfung auf 24 neuen Starts](retention.md)

## Eingriff erst auf einer Kopie

Die [neuronale Auswahl](regulation.md) erhält vor jeder Folge ein
Fragebild. Jede Übung zeigt danach ein Einzelzeichen an einer von
zwei Positionen. Nur wenn das Zeichen an der gefragten Position
steht, folgt ein motorischer Lehrimpuls. Ein Block enthält 48 solcher
Übungen. Jeder Test beginnt auf einer eingefrorenen Kopie. Die
18 Fälle je Start verteilen sich auf sechs Paare und drei Ansichten,
die beim Üben der Auswahl fehlen.

Die [Begrenzung][caps] wirkt je Zelle getrennt. Sie schützt den
Anfangswert von 0,0001 und verkleinert darüberliegende Anteile
proportional, falls die eingehenden lernenden Gewichte in Summe
die vorgesehene Grenze überschreiten. Die Werte 1,075 für die
Auswahl, 1,0 für die Vorhersage und 0,5 für die Motorik orientieren
sich an den beobachteten Summen nach zwei Übungsblöcken auf einem
vorangegangenen Start. Es sind vorgewählte Parameter.

| Begrenzter Eingang nach drei Blöcken | Zwei Zeichen richtig / 108 | Bewegungen und Ruhe / 108 | Innen vollständig / 108 | h, r und y innen exakt / 54 |
|---|---:|---:|---:|---:|
| Keiner | 0 | 0 | 0 | 0 |
| Auswahl | 96 | 0 | 0 | 36 |
| Motorik | 0 | 0 | 0 | 0 |
| Vorhersage | 108 | 108 | 108 | 54 |
| Auswahl und Motorik | 96 | 0 | 0 | 36 |
| Auswahl und Vorhersage | 99 | 96 | 90 | 48 |
| Vorhersage und Motorik | 108 | 108 | 108 | 54 |
| Alle drei | 99 | 99 | 90 | 48 |

Die erste Spalte verlangt bei einem Zeichenpaar alle acht Bewegungen.
Die zweite verlangt zusätzlich bei jedem einzelnen Zeichen richtiges
Handeln und vollständige Ruhe bei leerem Ziel. Die dritte prüft die
internen Muster der 24 Folgen. Der reine Eingriff an der Auswahl
würde bei einer Auswertung allein nach Bewegungen zwischen zwei
Zeichen sehr gut aussehen. Seine Leistung bei leeren Positionen
zeigt den Unterschied. Die drei Bereiche besitzen gleich viele
Lernkontakte, die tatsächlich entfernten Gewichtssummen variieren.

## Vergleich mit einer Begrenzung während des Lernens

| Blöcke mit derselben Regel | Ohne Eingriff | Alle drei erst beim Abruf | Alle drei nach jeder Übung |
|---|---:|---:|---:|
| 3 | 0 | 99 | 108 |
| 4 | 0 | 54 | 108 |
| 6 | 0 | 6 | 102 |

Die Zahlen geben vollständige Fälle mit Bewegung und Ruhe von
jeweils 108 an. Nach vier Blöcken erreicht eine Begrenzung nach
je zwölf Übungen 84, nach je 48 Übungen 48. Bleibt das Lernen
nach dem zweiten Block aus, bleiben alle 108 Fälle auch nach
zwei weiteren Blöcken erhalten. Die vollständigen Prüfspuren
und Gewichte gleichen dann dem Stand nach zwei Blöcken.

Nach sechs Blöcken und später gemeinsamer Begrenzung gelingen
in den **Übungsansichten** weiterhin alle 108 Entscheidungen
zwischen zwei Zeichen. In den **anderen Ansichten** gelingen nur
15 von 108. Die inneren Muster der beiden Zeichen sind in acht
Fällen vollständig richtig. Übertragung kann also früher ausfallen
als Erfolg auf den bereits gesehenen Ansichten. Ob ein anderer
Eingriff die übrigen Fälle wiederherstellt, bleibt offen.

## Bewegungsziel und Positionsregel getrennt ändern

Bei fortlaufender Begrenzung und einer Vertauschung der vier
Bewegungsziele innerhalb zweier Paare im dritten Block bleibt die
innere Auswahl in sämtlichen 108 Fällen exakt. Die bisherige
Bewegungszuordnung stimmt nur noch in 29 vollständigen Fällen, die
neue in keinem. Wenn stattdessen nur die Bedeutung der Fragebilder
wechselt, stimmen noch 72 Fälle mit der bisherigen Regel überein.
Auch hier gelingt die neue Regel nach einem Block in keinem
vollständigen Fall. Ein einzelner Block genügt bereits beim
untrainierten Netz für keinen vollständigen Erfolg.

Der [Versuch zum Umlernen](switches.md) folgt beiden Arten des
Wechsels über längere Zeiträume.

## Nachrechnung

Die Vorserie verwendet die Starts 30671 bis 30676, 26 Bedingungen
und zwei Bedeutungen. Die [unabhängige Auswertung](audit_retention.py)
prüft 132 übereinstimmende Lernverläufe vor Eingriffen beim Abruf.
Sie berechnet mit der [lokalen Lernregel](budget_replay.py)
30.656.938 protokollierte Impulse, 34.134.784 Änderungen durch
zeitliche Paarung und 11.184 Grenzen während der Übung nach.
Die Grenzen werden anhand der Zahl betroffener Zellen und Kontakte
und der entfernten Gewichtssumme geprüft. Der Einzelabgleich der
Gewichte erfolgt am Endstand und auf den 132 behandelten Kopien.

In `research` mit NumPy lassen sich die Archive prüfen.

~~~sh
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/visual-caps
python3 -B -m sensory_model.retention "$p.json.gz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_retention "$p.json.gz" "$p-estimates.json.gz"
~~~

Mit dem [verwendeten Rust-Stand][native] kann man die Messung
wiederholen. Dafür genügt ein neues Arbeitsverzeichnis.

~~~sh
d=$(mktemp -d)
python3 -B -m sensory_model.retention "$d/data.json.gz" --estimates "$d/totals.json.gz" \
    --binary target/release/examples/sensory_organization --folder "$d/cases" --jobs 4
~~~

[caps]: ../examples/sensory_organization/timed_visual/budget.rs
[native]: https://github.com/SirGator/NERVA_Modell/tree/960cc7c21176487935b6edd7d7cd3e78d3415825/research/examples/sensory_organization
