# Wie lange hilft eine frühere Übung beim Wiederlernen?

Nach 192 Gegenübungen ist kein ursprünglicher Fall vollständig
richtig. Nach 96 erneuten Übungen löst das Netz mit Vorerfahrung
**64 Regelfälle und 66 Bewegungsfälle mehr** als die jeweilige
Kontrolle. Nach 576 Gegenübungen ist die Zahl der gelösten Fälle
an diesem Messpunkt gleich. Bei der Regel taucht nach 768
Gegenübungen auf einem Start erneut ein kleiner Vorsprung auf.
Ein einzelner Gleichstand trennt die beiden Verläufe also
nicht zuverlässig.

[Plan vor der Messung][plan] · [Versuch](return_curve.py) ·
[Archiv](results/visual-return.jsonl.xz) · [Einzelwerte](results/visual-return-estimates.json.gz) ·
[Unabhängige Prüfung](audit_return_curve.py)

![Vorsprung und Unterschiede in den Impulsfolgen nach 96 erneuten Übungen](../sensory_organization/figures/visual-return.svg)

## Was in jeder Verzweigung gleich bleibt

Wir übernehmen die zwölf Starts 31050 bis 31061, die Bilder
und die Reihenfolge der [Langzeitmessung](persistence.md). Die
erste Gruppe lernt die ursprüngliche Zuordnung 96 Mal. Die
Kontrolle übt von Anfang an die Gegenzuordnung. Ab Übung 97
sehen beide dieselben Bilder mit denselben Rückmeldungen.

An neun Zwischenständen speichern wir das ganze Netz. Jeder
Rückkehrversuch beginnt an einer Kopie des jeweiligen Stands
und verwendet dieselben 120 Übungen der ersten Zuordnung in
gleicher Reihenfolge. Die nächste Gegenübung setzt am Stand
vor dem Rückkehrversuch an. Die Zeit im Modell läuft beim
Laden jeweils vom gespeicherten Wert aus weiter.

Jeder Fall verlangt 24 richtige Entscheidungen bei beiden
Bedeutungen und einschließlich leerer Zielpositionen. Die
216 Fälle verteilen sich auf zwölf Starts. Pro Wechsel gibt
es 24 Netzpaare für den Vergleich der Impulse und je 157
Prüfungen einschließlich einer Leerprobe. Ein anderer
Zeitpunkt oder eine andere Zelle genügt, damit die
Prüfung als abweichend zählt.

## Hauptvergleich nach 96 erneuten Übungen

Gewinn und Verlust beziehen sich auf dieselben einzelnen Fälle.
Die Spalte **Starts** zählt Starts mit mehr richtigen Fällen in
der Gruppe mit Vorerfahrung. Bei keinem dieser Vergleiche
schneidet ein ganzer Start schlechter ab als die Kontrolle.

### Umkehr der Bedeutung der Fragebilder

| Gegenübungen | Vorerfahrung / 216 | Kontrolle / 216 | Gewinn | Verlust | Starts / 12 | Andere Impulsfolgen / 3.768 |
|---:|---:|---:|---:|---:|---:|---:|
| 96 | 181 | 78 | 103 | 0 | 12 | 3.414 |
| 192 | 142 | 78 | 64 | 0 | 11 | 2.494 |
| 288 | 90 | 72 | 18 | 0 | 3 | 1.493 |
| 384 | 84 | 78 | 6 | 0 | 1 | 726 |
| 480 | 78 | 72 | 6 | 0 | 1 | 350 |
| 576 | 78 | 78 | 0 | 0 | 0 | 59 |
| 768 | 78 | 72 | 6 | 0 | 1 | 86 |
| 1.152 | 78 | 78 | 0 | 0 | 0 | 0 |
| 1.344 | 72 | 72 | 0 | 0 | 0 | 0 |

### Tausch der Bewegungen von i und m sowie c und x

| Gegenübungen | Vorerfahrung / 216 | Kontrolle / 216 | Gewinn | Verlust | Starts / 12 | Andere Impulsfolgen / 3.768 |
|---:|---:|---:|---:|---:|---:|---:|
| 96 | 175 | 57 | 120 | 2 | 12 | 2.364 |
| 192 | 122 | 56 | 66 | 0 | 12 | 1.196 |
| 288 | 96 | 60 | 36 | 0 | 9 | 588 |
| 384 | 72 | 59 | 13 | 0 | 4 | 296 |
| 480 | 64 | 59 | 5 | 0 | 2 | 88 |
| 576 | 60 | 60 | 0 | 0 | 0 | 8 |
| 768 | 58 | 58 | 0 | 0 | 0 | 20 |
| 1.152 | 59 | 59 | 0 | 0 | 0 | 0 |
| 1.344 | 59 | 59 | 0 | 0 | 0 | 0 |

## Was eine einzelne Messung übersieht

Die Tabelle zeigt den Vorsprung in vollständig gelösten Fällen
über die übrigen Rückkehrzeiten. In jeder Zelle steht zuerst
der Regelwechsel, danach der Bewegungstausch. Unmittelbar vor
der Rückkehr lösen beide Gruppen bei allen neun Ständen keinen
ursprünglichen Fall vollständig.

| Gegenübungen | Nach 72 | Nach 84 | Nach 96 | Nach 108 | Nach 120 |
|---:|---:|---:|---:|---:|---:|
| 96 | 157 / 123 | 166 / 139 | 103 / 118 | 86 / 94 | 53 / 60 |
| 192 | 18 / 10 | 30 / 55 | 64 / 66 | 58 / 39 | 22 / 17 |
| 288 | 0 / 3 | 6 / 10 | 18 / 36 | 28 / 16 | 13 / 8 |
| 384 | 0 / 0 | 6 / 3 | 6 / 13 | 15 / 13 | 4 / 10 |
| 480 | 0 / 0 | 0 / 1 | 6 / 5 | 6 / 2 | 0 / 0 |
| 576 | 0 / 0 | 0 / 2 | 0 / 0 | 0 / 0 | 0 / 0 |
| 768 | 0 / 0 | 0 / 0 | 6 / 0 | 0 / 0 | 0 / 0 |
| 1.152 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| 1.344 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |

Nach 576 Gegenübungen zeigt sich bei den Bewegungen noch auf
zwei Starts je ein zusätzlicher Fall nach 84 erneuten Übungen.
Zwölf Übungen später fällt dieser Unterschied weg. Die sechs
zusätzlichen Regelfälle nach 768 Gegenübungen gehen alle auf
Start 31058 zurück. Vor dem Wiederlernen unterscheiden sich
dort über alle Starts nur vier von 3.768 Prüfungen im
Impulsverlauf. Nach 96 erneuten Übungen sind es 86.

Bei den beiden letzten Rückkehrversuchen sind alle gelösten
Fälle und alle Prüfimpulse paarweise identisch. Zugleich waren
bei 1.152 Gegenübungen in der [ursprünglichen Reihe](persistence.md)
noch in jedem Paar Gewichte verschieden. Die Impulse zeigen,
wann der gewählte Versuch keinen Unterschied mehr auflöst.
Das ist kein Nachweis einer vollständigen Zerstörung der
erlernten Zusammenhänge. Die Messung vergleicht eine
durchgehende Gegenübung, ein [frisches Netz](reacquisition.md)
ist ein eigener Vergleich.

## Reproduktion

Die Rekonstruktion kontrolliert 672 gemeinsame Zwischenstände
gegen das frühere Archiv und 864 Rückkehrverläufe mit 5.184
Prüfständen. Einschließlich der wiederholt rekonstruierten
Vorgeschichten erfasst sie 307.714.550 Impulse, 332.881.920
lokale Gewichtsänderungen und 63.700.992 gespeicherte Gewichte.

~~~sh
cd research
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/visual-return
python3 -B -m sensory_model.return_curve "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_return_curve "$p.jsonl.xz" "$p-estimates.json.gz"
python3 -B -m sensory_organization.return_curve_figure
~~~

[plan]: https://github.com/SirGator/NERVA_Modell/blob/f1d565f207a71f99c415f15f0b4cb13d2eff0a43/research/sensory_model/RETURN_PLAN.md
