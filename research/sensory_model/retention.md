# Wann die gelernte Auswahl wieder zugänglich wird

Nach 96 Übungen gelingen **429 von 432 Fällen**. Weitere 48 Übungen
mit derselben Regel kosten 417 dieser Erfolge. Auf einer Kopie
des gestörten Netzes bringt eine Begrenzung der Eingänge von
32 Vorhersagezellen **403 dieser 417 Fälle** zurück. Die Kopie
erhält weder frühere Gewichte noch weitere Demonstrationen.

Das zeigt für diese Fälle, dass im gestörten Netz noch genügend
Information für einen funktionierenden Abruf vorhanden war.
Nach längerer Übung reicht derselbe Typ von Eingriff in drei
Bereichen nur selten aus. Ob sich die übrigen Fälle mit anderen
Eingriffen wiederherstellen lassen, bleibt offen.

[Vorab veröffentlichter Plan][plan] · [Vorserie](retention_pilot.md) ·
[Messungen](results/preservation.json.gz) · [Auswertung](results/preservation-estimates.json.gz) ·
[Lokales Modell](README.md)

![Wiederherstellung und Erhalt der visuellen Auswahl auf 24 Starts](../sensory_organization/figures/retention.svg)

## Erfolge über die Zeit verfolgen

Die 24 neuen Starts 30700 bis 30723 verwenden dieselben Bilder
wie die Vorserie. Jeder Start umfasst sechs Zeichenpaare in drei
bei der Auswahl ungeübten Ansichten. Ein vollständiger Fall
verlangt alle acht Bewegungen bei zwei Zeichen und weitere 16
Entscheidungen bei einzelnen Zeichen. Liegt das einzelne Zeichen
an der ungefragten Position, muss die Motorik ganz still bleiben.
Beide gegenläufigen Bedeutungen der Fragebilder gehen in jeden Fall ein.

| Eingriff an der Kopie nach Block 3 | Zwei Zeichen richtig | Vollständig | Davon wiederhergestellt | Innen exakt |
|---|---:|---:|---:|---:|
| Keiner | 12 | 12 | 0 | 6 |
| Nur Auswahl | 378 | 24 | 12 | 18 |
| Nur Motorik | 12 | 12 | 0 | 6 |
| Nur Vorhersage | 423 | 418 | 403 | 402 |
| Alle drei | 410 | 404 | 392 | 366 |

Die Spalte „vollständig“ umfasst jeweils 432 mögliche Fälle.
Von den 418 Erfolgen nach dem Eingriff in die Vorhersage waren
12 bereits unmittelbar davor richtig, 403 gingen zuvor verloren
und drei gelangen erstmals. Die innere Übertragung bei den
zusätzlichen Paaren aus h, r und y gelingt nach diesem Eingriff
in allen 216 Fällen. Hier wird allein das ausgewählte innere
Muster bewertet. Für diese Zeichen wurden keine Bewegungen gelehrt.

Bei der Auswahl allein würde eine Messung mit zwei Zeichen einen
großen Teil des Fehlers übersehen. Sie übersieht insbesondere
Bewegungen bei fehlendem Ziel. Alle drei untersuchten Bereiche
besitzen jeweils 4.096 lernende Eingänge. Ihre Grenzen und die
abgetragenen Gewichtssummen unterscheiden sich. Der Vergleich
gilt für die festgelegten Eingriffe.

## Erhalt während der Übung

Die [lokale Begrenzung](../examples/sensory_organization/timed_visual/budget.rs)
verkleinert je Zielzelle die oberhalb des Anfangswerts gelernten
Anteile proportional, soweit es die Grenze erfordert. Wir verwenden
1,075 für die Auswahl, 0,5 für die Motorik und 1,0 für die Vorhersage.
Jeder Block enthält 48 Übungen.

| Gleiche Regel | Ohne Eingriff | Alle drei erst beim Abruf | Alle drei nach jeder Übung |
|---|---:|---:|---:|
| 2 Blöcke | 429 | – | 429 |
| 4 Blöcke | 0 | 237 | 426 |
| 6 Blöcke | 0 | 24 | 403 |

Die **403 erhaltenen Fälle nach sechs Blöcken** gehören zum
eigenen Verlauf mit laufender Begrenzung. Sie waren in diesem
Verlauf bereits nach zwei Blöcken richtig. Die gleiche Zahl bei der
Wiederherstellung nach dem dritten Block betrifft einen anderen
Versuch. Schalten wir das Lernen nach zwei Blöcken aus, bleiben
bei zwei weiteren Blöcken alle Gewichte und Testimpulse gleich.

Nach sechs Blöcken mit spätem Eingriff gelingen auf den bekannten
Ansichten sämtliche 432 Paarentscheidungen. Die drei anderen
Ansichten erreichen nur 59 von 432 und mit der zusätzlichen
Ruheprüfung 24 von 432. Eine Kontrolle auf den Übungsansichten
allein würde diesen Einbruch der Übertragung verfehlen.

## Vorab festgelegte Vergleiche

| Vollständige Fälle, Differenz in Prozentpunkten | Mittel | 98,33-%-Intervall |
|---|---:|---:|
| Vorhersage gegenüber keinem Eingriff nach Block 3 | +94,0 | +86,8 bis +99,3 |
| Vorhersage gegenüber Auswahl nach Block 3 | +91,2 | +80,3 bis +99,3 |
| Laufende gegenüber später Begrenzung nach Block 6 | +87,7 | +78,2 bis +95,8 |

Bei allen drei Vergleichen liegt der Gewinn für jeden der 24
Starts über zehn Punkten. Die einseitige Binomialsumme beträgt
jeweils 5,96 × 10⁻⁸. Die Intervalle beruhen auf 99.999 Ziehungen
ganzer Starts. Alle drei Vergleiche erfüllen beide vorab
festgelegten Kriterien. Die Unsicherheit betrifft die Netzstarts.
Die Bilder und die Zeitabstände wurden dabei konstant gehalten.

## Wenn sich die Aufgabe ändert

Vertauschen wir mit laufender Begrenzung im dritten Block die
Bewegungen innerhalb der Paare i/m und c/x, bleiben **432 von
432 inneren Auswahlen** exakt. Die bisherige Motorik erfüllt
noch 134 vollständige Fälle, die neue keinen. Bei einem Wechsel
der Positionsregel bleiben 308 alte Fälle und 276 exakte innere
Auswahlen. Die Gegenregel gelingt ebenfalls noch in keinem Fall.
Der [längere Wechselversuch](switches.md) und die
[Untersuchung zum Wiederlernen](REACQUISITION_PLAN.md) trennen
die Geschwindigkeit der beiden Lernprozesse.

## Nachrechnung

Die [unabhängige Prüfung](audit_retention_confirmation.py)
rekonstruiert 768 Simulationen mit 357.888 Episoden, 76.897.155
protokollierten Impulsen, 91.713.720 Gewichtsänderungen durch
zeitliche Paarung und 41.472 Begrenzungszeitpunkten im Training.
Sie vergleicht auch 288 Lernverläufe vor Eingriffen an Kopien.
Die [Nachrechnung der Vorhersage](../sensory_organization/temporal_replay.py)
berücksichtigt die verbliebene Membranspannung der letzten
Übung. Eine Rechnung mit ruhendem Anfangszustand hatte auf Start
30704 bei zwei Zellen eine frühere Auslösung vorhergesagt. Nach
der Korrektur stimmen alle protokollierten Impulse überein.

In `research` mit NumPy prüfen die folgenden Befehle die Archive.

~~~sh
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/preservation
python3 -B -m sensory_model.retention_confirmation "$p.json.gz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_retention_confirmation "$p.json.gz" "$p-estimates.json.gz"
python3 -B -m sensory_model.transitions "$p-estimates.json.gz"
~~~

Mit dem [verwendeten Rust-Stand][native] lässt sich die Messung wiederholen.

~~~sh
d=$(mktemp -d)
python3 -B -m sensory_model.retention_confirmation "$d/data.json.gz" --estimates "$d/totals.json.gz" \
    --binary target/release/examples/sensory_organization --folder "$d/cases" --jobs 4
~~~

[plan]: https://github.com/SirGator/NERVA_Modell/blob/de4c8dbcc6e70b92de4e48d78a088bf3982262a6/research/sensory_model/RETENTION_PLAN.md
[native]: https://github.com/SirGator/NERVA_Modell/tree/960cc7c21176487935b6edd7d7cd3e78d3415825/research/examples/sensory_organization
