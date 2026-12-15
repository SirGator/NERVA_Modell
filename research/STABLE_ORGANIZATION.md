# LR-0079 · Lokale Entwicklung an festen Zellorten

**Die Umstellung auf feste Zellorte ist abgeschlossen. Das gemeinsame
Lernkriterium bleibt offen.** Verschiedene Reize können schon ohne
Lernen getrennte Populationen anregen. Für den nächsten Schritt muss
das Netz eine zusätzliche Unterscheidung erwerben, während die
ursprünglichen Träger der ersten Unterscheidung erhalten bleiben.

[Framework](framework/README.md) · [Kern](https://github.com/SirGator/NERVA/blob/main/docs/aesm.md) ·
[Mathematischer Bericht](https://github.com/SirGator/NERVA_Math/blob/main/research/investigations/LR-0079.md) ·
[78 geprüfte Sätze und ihre Grenzen](https://github.com/SirGator/NERVA_Math/blob/main/research/validation/Regulation.md)

## Was die Versuche zeigen

| Phase | Befund | Status |
|---|---|---|
| 1 · [Orte und historische Daten](stationary/README.md) | 4920 stationäre Referenzen unverändert. 468 frühere Wachstumsaufträge mit festen Zellorten neu gemessen und reproduziert. | Technische Prüfung bestanden |
| 2 · [PS-01 bis PS-06](separation/REPORT.md) | In zwei Serien änderte lokale Hemmung den Trennwert um +0,0065 und −0,0013. Ziel waren jeweils mindestens +0,03 mit positiver Untergrenze und gemeinsamem Erwerb. | Kriterium verfehlt |
| 3 · [Plastizität und Zeit](separation/TIMING.md) | Schutz nach 16 lokalen Bestätigungen verbesserte die Trennung auf frischen Starts. Die gemeinsame Erfolgsdifferenz blieb unsicher. Eine Pause schwächte den Trennvorteil ab. | [Nachprüfung](separation/CHECKS.md) ohne Freigabe |
| 4 und 5 · [Sensorik, Rückwege und Übertragung](fixed_vision/README.md) | Verschiebung änderte Stromvektoren und sensorische Codes. Bei dreifacher Eingangsstärke waren 25/36 Basispaarungen in der tieferen Population selektiv. Bei Verschiebung bzw. zwei konkurrierenden Zeichen bestanden jeweils 2/36. | Rückwege verändern Antworten, funktionale Selektion bleibt offen |
| 6 · [Reifung](maturation/README.md) | Die frühe Schwelle 0,6 erhöhte die Zahl früh feuernder neuer Zellen gegenüber 1,0 von 21 auf 138 und von 38 auf 154 je 288. Das trat auch ohne Gewichtsanpassung auf. | Frühe Aktivierung belegt, Mehrerwerb offen |
| 7 · [Fernwege und Kosten](separation/REPORT.md#leitungszeiten-und-ressourcen) | Bei Suchradius 0,9 und Nachschub 29 erreichte adaptive Leitung in beiden Serien drei weitere robuste Sitzungen. Bei Radius 2,4 wechselte die Effektrichtung. | Explorativ, abhängig vom Versuchsaufbau |
| 8 · [Regionale Größen](relay_scaling/README.md) | 17 Aufteilungen mit vier optionalen Potenzmodellen und Kontrollen. Alle bestanden die Empfangsprüfung. Keine erreichte vier erfolgreiche Übertragungen je 36. | Keine ausreichende Aufteilung im Raster gefunden |
| 9 · Zeitliche Organisation und Handlungsplanung | Gegenläufige Impulsfolgen und Zeitcodes wurden geprüft. Die gemeinsame Stabilitätsbedingung für selbstständige Handlungsfolgen bleibt offen. | Planung, Warten und Unterbrechen zurückgestellt |
| 10 · [Debian](fixed_vision/README.md#physische-debian-reize) | 60 frische Bildpaare aus einem temporären Gast der unveränderten Debian-Vorlage. 48 Differenzbilder waren gegenüber den geprüften Archiven neu. | Visuelle Teilprüfungen der Stufen 1–3. Stufen 4–7 mit Aktionen und neuen Aufgaben stehen aus |

## Was die Zahlen bedeuten

Die PS-Reihen umfassen 4900 Sitzungen einschließlich 100 historischer
Referenzsitzungen. Hinzu kommen eigenständige Reihen zur Wahrnehmung
(2160), zur kontrollierten Reifung (792) und zu regionalen Aufteilungen
(612). Der letzte Vergleich verwendet dieselben Bildpaare und
Projektionen wie die Belastungsdiagnose. Die Stichproben dürfen nicht
zu einer gemeinsamen Erfolgsquote zusammengezogen werden.

Die Netzwerkregeln erhalten weder Antwortgüte noch Klassen oder
vorgegebene optimale Wege. Das Labor wählt Anschlüsse, physische
Reize, zeitliche Eingriffe und Vergleichsbedingungen. Die PS-Studie
verwendet Zellmengen, die Bildstudie zellbezogene Zeitbins, die
Reifungsstudie unter anderem Erstankunftszeiten. Keine dieser Messungen
zeigt bereits semantisches Benennen oder eine selbst entwickelte
Handlungsstrategie. Die Lean-Beweise gelten im jeweiligen Modell.
Die Prüfung der Tabellen in Lean ist ein weiterer, getrennter Test.

**Nächster Versuch** soll die Verstärkung lokaler Hemmung beim Erwerb
und beim späteren Abruf unabhängig variieren. Kopien nach jedem
B-Fenster sollen zeigen, ob A durch Stille, gemeinsame Aktivierung oder
einen Richtungswechsel verloren geht. Erst ein stabiler gemeinsamer
Erwerb rechtfertigt den nächsten Versuch mit selbst gewählten Aktionen.

## Reproduktion

Befehle ab `NERVA_Modell/research`. Benachbarte Repositories, Python mit
NumPy, Rust und lokal zwischengespeicherte Cargo-Pakete vorausgesetzt.
Die Bildreihen enthalten die geprüften Differenzsignale für ein Replay
ohne erneute Gaständerung. Die einzelnen Berichte verlinken Pläne,
Manifeste, Rohzähler, Auswertungen und Anweisungen zur Archivprüfung.

```bash
export PYTHON=python3 WORKERS=6
bash aesm/verify.sh --full /tmp/nerva-stationary-main
bash aesm_paths/verify.sh
bash child_integration/verify.sh
bash selectivity/verify.sh
bash separation/verify.sh
bash fixed_vision/verify.sh
bash maturation/verify.sh
bash relay_scaling/verify.sh
cd ../../NERVA_Math
LEAN_NUM_THREADS=5 bash check.sh
LEAN_NUM_THREADS=5 python3 research/validation/check_regulation.py
```
