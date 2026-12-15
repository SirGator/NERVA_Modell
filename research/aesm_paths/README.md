# LR-0077 · Neue Fernkontakte und die ersten Spikes einer Zelle
> **Archivstand vor LR-0079.** Die ursprünglichen Messdaten bleiben hier
> erhalten. Für die damalige Simulation mit Bewegung die
> [archivierten Revisionen](../stationary/README.md) verwenden.
> Auf dem aktuellen Arbeitsstand prüfen die folgenden Skripte die
> stationären Fälle und gegebenenfalls die neuen Geburtstabellen.

Die [Hauptstudie](../aesm/REPORT.md) fand keinen gemeinsamen Vorteil
der Kontakt- und Laufzeitänderung. Zwei explorative Folgeversuche prüfen
konkrete Engpässe. Die Versuchspläne wurden vor den jeweiligen neuen
Messungen festgehalten. Sie sind unabhängig vom primären Erfolgskriterium.

## Wie viel bewirken neue Fernkontakte?

[Plan](PLAN.md) · [Rust-Versuch](../examples/aesm_paths.rs) ·
[Alle Bedingungen](results/summary.csv)

Im Hauptversuch begrenzt ein Radius von 0,9 die Bildung neuer Kontakte.
Bei feststehenden Zellen kann dadurch kein neuer Fernkontakt ab Länge 1,4
entstehen. Für den Folgeversuch haben wir das Suchgebiet auf 2,4 erweitert.
Der Startgraph ist lokal. In 432 Sitzungen mit 128 Zellen variieren
Reichweite, Leitungsplastizität und Nachschub unabhängig voneinander.

Die folgende Tabelle zeigt die vorab ausgewählte Diagnose mit Radius 2,4,
lernbaren Leitungszeiten und 29 Einheiten Nachschub je Zelle und Fenster.
Jede Serie kreuzt sechs Netzstarts mit drei Reizfamilien. Die Eingriffe
verwenden dieselben Zustände, jeweils eine neue Nah- und Fernverbindung
desselben Senders. Messgröße ist die Anzahl der Zellen außerhalb der
Eingänge, die bei der Unterbrechung zusätzlich oder nicht mehr feuerten.
Wir summieren beide Reizfolgen XY und YX pro Sitzung.

| Beobachtung | Serie 1 | Serie 2 |
|---|---:|---:|
| Neue Fernkontakte nach XY | 903 | 864 |
| Davon nach YX und sechs leeren Fenstern noch vorhanden | 900 | 853 |
| Vergleichbare Paare über je 18 Sitzungen | 268 | 263 |
| Antwortänderungen nach Fernunterbrechung | 100 | 113 |
| Antwortänderungen nach Nahunterbrechung | 78 | 157 |
| Differenz je Sitzung, fern minus nah | +1,22 | −2,44 |
| Gekreuztes 95-%-Bootstrapintervall | [−2,56, 5,78] | [−7,28, 3,83] |

**Die neuen Fernkontakte wirkten auf die Antwort. Ein stärkerer Einfluss
gegenüber neuen Nahkontakten ließ sich nicht belegen.** Beide Intervalle
enthalten null. Der Vergleich betrifft die paarbaren Kontakte und die
gemeinsame Unterbrechung der jeweiligen Gruppe. Er misst weder den
Informationsgehalt noch die Nützlichkeit jeder einzelnen Verbindung.

Die mittleren Gewichte fern/nah lagen in Serie 1 bei 0,396/0,397,
in Serie 2 bei 0,395/0,397. Die mittleren Leitungszeiten betrugen
1440/1457 und 1438/1457 µs. Trotz der Paarung blieben nach räumlicher
Dämpfung im Mittel nur 0,282/0,347 und 0,280/0,347 Impulseinheiten.
Zielzellen, lokale Schwellennähe und spätere Rekurrenz können ebenfalls
abweichen. Der hohe Erhalt umfasst nur 18 weitere Fenster. Die sechs
abschließenden leeren Fenster sind kürzer als die Abbaufrist von zwölf.

### Zeitliche Abstimmung und Kosten

Auf denselben zu beiden Zeitpunkten beobachtbaren ursprünglichen
Kontakt-Reiz-Paaren sank der mittlere Betrag des Abstands zwischen erster
positiver Ankunft und nächstem Zielspike von 2675 auf 2225 µs
(6663 Paare) und von 2678 auf 2178 µs (6787 Paare). Auch bei festen
Laufzeiten, gleichem Radius und Nachschub sank er von 2681 auf 2240
und von 2680 auf 2190 µs. Die beobachtbaren Teilmengen unterscheiden
sich je Variante. Eine engere zeitliche Kopplung kann auch durch mehr
Spikes oder direkte Auslösung entstehen.

Die Zahl der aktiven Nicht-Eingabezellen in 36 Proben stieg von 706
auf 1591 und von 737 auf 1692. Die erste solche Entladung lag im Mittel
bei 3,56 bzw. 3,50 ms nach Fensterbeginn und am Ende bei 2,74 bzw.
2,80 ms. Der erste Eingang liegt bei 1 ms. Frühere Entladung allein
belegt weder eine kausale Übertragung noch eine effizientere Lösung.
In den 540 fortgesetzten Fenstern pro Serie betrug die bezahlte Summe
1.579.636 von 2.052.251 bzw. 1.633.405 von 2.179.836 angeforderten
Modelleinheiten. Das Budget begrenzt die Entwicklung. Ungedeckter
Betrieb verhindert die elektrische Zustellung nicht.

## Warum blieben alle 240 neuen Zellen der Hauptstudie still?

[Plan](BIRTH.md) · [Rust-Versuch](../examples/aesm_birth.rs) ·
[Alle Bedingungen](results/birth.csv) · [Verläufe je Kind](results/children.csv.gz)

Ein Kind beginnt bei Ruhepotenzial null mit genau einem Kontakt vom
Gründer. Es bekommt keinen äußeren Puls. Weitere Eingänge durch die
getestete Koaktivitätsregel und die Verstärkung des einzigen Kontakts
setzen bereits eine Entladung voraus. In dieser Situation kann ein zu
schwacher Startkontakt den Eintritt in das Lernen verhindern.

Wir haben den Betrag des Startgewichts bei 36 weiteren Kombinationen
aus Netzstart und Quelle variiert. Die Spalte mit positiver Zustellung
zählt nur erregend versorgte Kinder. Hemmende Gründer werden weiterhin
in den Geburten gezählt. Die Zellzahlen sind deskriptiv und hängen
innerhalb jeder Sitzung voneinander ab.

| Startgewicht | STDP-Obergrenze | Geburten | Positive Zustellung | Davon mit Spike | Mit ausgehender Kante am Ende |
|---:|---:|---:|---:|---:|---:|
| 0,4 | 1,0 | 321 | 241 | 0 | 0 |
| 0,4 | 1,5 | 321 | 241 | 0 | 0 |
| 0,8 | 1,5 | 321 | 241 | 0 | 0 |
| 1,4 | 1,5 | 314 | 236 | 236 | 170 |

Die Kontrollserie mit 1,4 hatte 158 und 156 Geburten. Alle 117 und 119
Kinder mit erregendem Eingang feuerten. Das ist bei einer Schwelle von
1 eine erwartbare direkte Auslösung. Auf getrennten Kopien sperrten wir
nach der Entwicklung alle verbliebenen Startkontakte. Dabei blieben
135 von 234 bzw. 107 von 238 zuvor beobachteten Zell-Reiz-Antworten
erhalten. Keine noch laufende Zustellung über die gesperrten Kontakte
wurde während der Proben registriert. Vorzustand und alternative
Verbindungen können weiterwirken. Eine eigenständige Funktion oder ein
Lernvorteil wurde damit nicht nachgewiesen. Die höhere Impulsstärke
kostet in dieser Preisregel nichts zusätzlich. Die starke Kontrolle ist
keine Empfehlung für einen neuen Standardwert.

### Bedingte mathematische Erklärung

Vor der ersten Entladung sei nach jedem Impuls das Potenzial höchstens
der abgeklungene vorherige Wert plus die Impulsobergrenze. Bei 4 ms
Zeitkonstante und mindestens 6 ms Abstand bleibt höchstens ein Viertel
des positiven Anteils übrig. Dann ist 8/15 bei einem Impuls bis 0,4
eine invariante Obergrenze. Die Schwelle 1 bleibt unerreichbar.
Für 0,8 benötigt die nachträgliche Erklärung einen stärkeren Zeitabstand.
Bei mindestens 8 ms bleiben höchstens 1/6 und das Potenzial höchstens
24/25. Der kleinste gemessene Abstand vor dem ersten Spike betrug in
den schwächeren Armen 8,4 ms. Die höchste positive Ladung lag unter
0,398 bzw. 0,796. Diese Schranken sind Modellresultate aus
`Research.AESM.PathSelfOrganization`. Die Messwerte wurden separat geprüft.
Eine andere Eingangszahl oder spontane Aktivität ändert die Voraussetzung.

## Reproduktion und Daten

Ab `NERVA_Modell/research` mit benachbartem `NERVA`, lokalem Cargo-Cache
und Python mit NumPy. Der optionale Zielordner muss neu sein. Ohne
Zielordner werden temporäre Rohdaten nach dem Vergleich entfernt.

```bash
PYTHON=python3 WORKERS=5 bash aesm_paths/verify.sh /tmp/nerva-aesm-pfade
cd ../../NERVA_Math
python3 research/validation/check_aesm.py ../NERVA_Modell/research/aesm/results \
  --children ../NERVA_Modell/research/aesm_paths/results
```

Der [gemeinsame Rust-Aufbau](../examples/aesm_paths/protocol.rs)
bestimmt physische Reize, Zeitbasis und STDP. Der [Versuchsplaner](study.py)
liefert die Reizorte. Die Auswertungen für [Pfade](analyze.py) und
[Geburten](birth.py) lesen die fertigen Ausgaben. Die Ergebnisse wirken
nicht auf den fortgesetzten Simulationszustand zurück.

Die Dateien unter [results](results/) verwenden UTF-8 und gzip.
`manifest.json.gz` und `birth_manifest.json.gz` enthalten Arbeitsbasis,
Quellhashes, Binärhash, Aufträge und Grenzen. Die Experimente verwenden
die neuen lokalen Dateien zusätzlich zu den Basiscommits. `runs` und
`birth_runs` enthalten die Sitzungswerte, Startgraph- und Ausgabehashes.
`windows` und `birth_windows` umfassen 12.960 und 7.200 fortgesetzte
Fenster. Alle Kontostände beziehen sich auf das ganze Gewebe.
`children` enthält auch stumme Kinder. Leere Felder bedeuten fehlende
Beobachtung. `resources` und `birth_resources` geben pro Sitzung CPU- und
reale Dauer in µs sowie maximalen Speicher in KiB an.

In `summary.csv` sind Rohwerte über Sitzungen summiert. Für Laufzeiten
durch `pairs`, für Abstände durch `common`, für Erstlatenzen durch
`*_latency_n` teilen. Die Differenz und ihre Intervallgrenzen gelten pro
Sitzung. `*_silent` und `*_saturated` beziehen sich auf 36 Proben je Zeile.
In `birth.csv` zählen `probe_fired` und `muted_fired` Zell-Reiz-Paare
und `fired` während des Lernens mindestens einmal aktive Kinder.
Die Wiederholung prüft alle 576 Ausgabehashes und die daraus
rekonstruierten Tabellen. Laufzeiten, Speicherbedarf und Buildmetadaten
sind vom Gleichheitsvergleich ausgenommen. Das lokale Roharchiv der
letzten Wiederholung liegt in
`Messungen/Beobachtung/20261212/DebianEntwicklung/AESM-Core/followups`.
