# NERVA-Testserie vom 11. Dezember 2026

Die Testserie prüft kontextabhängigen Abruf, eindeutige Kombinationen überlappender Eingaben und Abruf unter begrenzter Kapazität. Pro Szenario liefen drei Größen, zwei Seeds und drei Eingriffe, also 18 Fälle mit je einer vollständigen Wiederholung. Die neun Varianten (54 Fälle, 108 Ausführungen pro Umgebung) bestanden unter WSL und Debian. Die Prüfsummen aller 54 fachlichen Datensätze und die drei vollständigen Zusammenfassungen stimmten überein. Bewertet wurden diese drei endlichen Aufgaben. Freies Programmieren, Sprache, Mathematik und Zeichnen brauchen eigene Aufgaben und Auswertungen.

## Komplexitätsfälle

| Szenario | WSL · Varianten und Fallzeiten | Debian · Fallzeiten | Übereinstimmung WSL und Debian |
| --- | ---: | ---: | --- |
| [Kontextabhängiger Abruf](contextual.json) | 3/3 (11,7 s) | 190,1 s | 18/18 · Zusammenfassung ja |
| [Überlappende Muster](overlapping.json) | 3/3 (13,3 s) | 238,6 s | 18/18 · Zusammenfassung ja |
| [Kapazitätsgrenze](saturated.json) | 3/3 (12,3 s) | 211,0 s | 18/18 · Zusammenfassung ja |

- **Kontext.** Bei 64 Eingangsneuronen traf die vollständige Regel pro Seed 192 von 192 gültigen Anfragen. Bei blockiertem Relay waren es 0 von 192. Die vollständige Regel unterdrückte alle 192 ungültigen Anfragen.
- **Überlappung.** Bei 64 Eingangsneuronen lieferte die Regel zur eindeutigen Kombination 64 von 64 Treffern für Überlappungen und 16 von 16 für die Brückenfälle. Alle 32 mehrdeutigen Eingaben blieben stumm. Die beiden Kontrollarme lieferten jeweils null Treffer für Überlappungen.
- **Kapazität.** Im vollen Speicher mit 64 Plätzen bestätigte die Regel nach drei Beobachtungen pro Seed 16 Wechsel und 16 Rückkehrvorgänge. Mit nur einer nötigen Beobachtung lösten 16 Einzel-Ausreißer einen Wechsel aus. Die feste Kapazitätskontrolle führte keinen Wechsel durch.

Beim Vergleich verwenden Gast und WSL dieselbe Rust-Programmdatei. Pro Fall gehen Kennzahlen, Detaildaten, Fallparameter und die bestätigte vollständige Wiederholung in den SHA-256-Vergleich ein. Die separat gemessene Laufzeit bleibt dabei außen vor. Die drei [Konfigurationen für Kontext](../../config/recruited_contextual_recombination_validation.toml), [Überlappung](../../config/recruited_overlapping_recombination_validation.toml) und [Kapazität](../../config/recruited_saturated_recombination_validation.toml) legen Größen, Seeds und Kontrollen fest. Die getrennten Sensormotorik-Tests des Harness verwendeten bis zu 1.025 Verarbeitungsneuronen.

## Lauf- und Fehlerprotokoll

| Prüfung | Ergebnis | Dauer | Maximaler RSS laut `time -v` |
| --- | --- | ---: | ---: |
| Rust-Bibliothek | 412 bestanden, 0 fehlgeschlagen, 0 übersprungen | 11,0 s | 996 MiB |
| Lean-Prüfung | Build und Beweistests bestanden. Wissenskarte meldet einen Zählfehler. | 59,4 s | 6465 MiB |
| QEMU-Adapter unter WSL | 15 bestanden, 5 fehlgeschlagen, 0 übersprungen | 0,2 s | 78 MiB |
| WSL · Kontext | Erfolgreich | 12,3 s | 33 MiB |
| WSL · Überlappung | Erfolgreich | 13,9 s | 33 MiB |
| WSL · Kapazität | Erfolgreich | 12,9 s | 34 MiB |
| VM · erster Start | Timeout beim Warten auf die Gastantwort | 116,0 s | 1160 MiB |
| Rust-Modell | 45 bestanden, 0 fehlgeschlagen, 1 übersprungen | 131,1 s | 786 MiB |
| Forschungsharness | 54 bestanden, 0 fehlgeschlagen, 0 übersprungen | 241,5 s | 1373 MiB |
| VM · Wiederholung | [54 Fälle vollständig auf dem Gastdatenträger geprüft. Rückmeldung über die serielle Konsole fehlt.](vergleich-wsl-debian.json) | 5 min 21,0 s | 1361 MiB |

1. **Lean-Wissenskarte.** Der Gesamtcheck meldete zum Messzeitpunkt 415 eingetragene gegenüber 419 vorhandenen Forschungssätzen. Der Lean-Build und die Beweistests liefen durch. Alle 467 zitierten Lean-Namen und 498 internen Verweise wurden aufgelöst. Der lokale Lean-Stand enthält bereits Änderungen am Paddle-Modul.
2. **Unix-Sockets.** Fünf Adaptertests brachen unter WSL beim Aufruf von `UnixStream::pair()` mit `PermissionDenied` ab. Die Wiederholung derselben Testdatei in Debian ergab 15 bestandene und 0 fehlgeschlagene Tests.
3. **Serielle Testübergabe.** Debian bootete beim ersten VM-Versuch, das Startskript erhielt aber keine Antwort für den ersten Testfall. QEMUs automatischer Snapshot scheiterte danach am schreibgeschützten Verzeichnis `/var/tmp`. Die separate QCOW2-Schreibschicht unter `/tmp` behob das Startproblem. Bei zwei vCPUs überschritt das erste Szenario das Wartefenster von 165 Sekunden. Der abschließende Lauf nutzte vier vCPUs und prüfte die Szenarien parallel. Die Konsole lieferte die Adapterergebnisse, danach fehlte die serielle Schlussmeldung. Die 54 Fallberichte und drei Zusammenfassungen wurden aus einer Kopie des Gastdatenträgers gewonnen und vollständig geprüft.
4. **Übersprungener Test.** Der integrierte VGA-Test für Tastatur und neuronale Pixelrückkopplung ist in der Modell-Suite als `ignored` markiert.

## Hardware im Zeitverlauf

AMD Ryzen 9 7900X, 12 Kerne und 24 logische CPUs, rund 30,9 GiB RAM für WSL. Die Debian-VM lief unter QEMU-TCG mit 3 GiB Gast-RAM. Der abschließende Lauf nutzte vier vCPUs und führte die drei Szenarien parallel aus. Die Szenariozeiten summieren die gemessenen Zeiten der 18 Fälle je Szenario. Die Fallzeiten schließen Gaststart und Berichterstellung aus. Die angegebenen Zeiten der drei VM-Szenarien überlappen sich. Die Messung erfasst alle Prozesse und I/O innerhalb von WSL im Abstand von etwa zwei Sekunden. RSS in der Tabelle oben ist der Spitzenwert, den das Betriebssystem dem jeweiligen Lauf zuordnet. Gast-RAM und WSL-RSS sind verschiedene Größen.

| Phase | Erste und letzte Probe (MEZ) | CPU gesamt / aktivster logischer Kern, Spitze | Verfügbarer RAM, Minimum | Lesen / Schreiben, Spitze |
| --- | --- | ---: | ---: | ---: |
| Leerlauf (WSL) | 09:06:55–09:06:57 | 3,1 % / 23,0 % | 24,23 GiB | 4,3 / 0,3 MiB/s |
| Rust-Bibliothek | 09:06:59–09:07:07 | 78,4 % / 100,0 % | 22,82 GiB | 68,5 / 41,1 MiB/s |
| Lean-Prüfung | 09:07:09–09:08:03 | 17,1 % / 96,5 % | 23,46 GiB | 83,6 / 293,0 MiB/s |
| WSL · Kontext | 09:08:05–09:08:15 | 10,7 % / 99,5 % | 24,19 GiB | 8,6 / 0,8 MiB/s |
| WSL · Überlappung | 09:08:17–09:08:27 | 6,8 % / 99,5 % | 24,16 GiB | 3,2 / 1,8 MiB/s |
| WSL · Kapazität | 09:08:29–09:08:39 | 5,9 % / 99,5 % | 24,19 GiB | 0,0 / 2,0 MiB/s |
| VM · erster Start | 09:08:41–09:10:26 | 9,7 % / 100,0 % | 23,14 GiB | 45,8 / 1,7 MiB/s |
| Rust-Modell | 09:10:28–09:12:29 | 46,6 % / 100,0 % | 23,86 GiB | 13,5 / 260,7 MiB/s |
| Forschungsharness | 09:12:31–09:16:14 | 64,3 % / 100,0 % | 23,35 GiB | 37,9 / 242,5 MiB/s |
| Nachlauf | 09:16:16–09:16:18 | 4,0 % / 46,0 % | 24,18 GiB | 0,1 / 0,4 MiB/s |
| Leerlauf (Snapshot-Versuch) | 09:16:24 | 1,3 % / 5,0 % | 24,20 GiB | 0,0 / 0,1 MiB/s |
| Leerlauf (VM mit zwei vCPUs) | 09:16:53 | 1,1 % / 5,6 % | 24,18 GiB | 0,0 / 0,0 MiB/s |
| VM · Neustart (VM mit zwei vCPUs) | 09:16:55–09:17:21 | 9,6 % / 97,0 % | 23,21 GiB | 0,9 / 22,3 MiB/s |
| VM · Komplexitätsfälle und Adapter (VM mit zwei vCPUs) | 09:17:23–09:19:56 | 10,4 % / 100,0 % | 23,05 GiB | 0,2 / 13,4 MiB/s |
| Leerlauf (VM mit vier vCPUs) | 09:20:04 | 1,4 % / 6,5 % | 24,20 GiB | 0,0 / 0,3 MiB/s |
| VM · Neustart (VM mit vier vCPUs) | 09:20:06–09:20:26 | 16,5 % / 96,6 % | 23,27 GiB | 0,4 / 22,1 MiB/s |
| VM · Komplexitätsfälle und Adapter (VM mit vier vCPUs) | 09:20:28–09:25:22 | 18,0 % / 100,0 % | 22,93 GiB | 2,9 / 37,9 MiB/s |

Über 573 Messpunkte blieben mindestens 22,82 GiB RAM verfügbar. Der schon vor dem Test belegte Swap lag zwischen 2,52 und 2,53 GiB. Gemessene neue Swap-Auslagerungen betrugen 0,00 MiB. Der Anteil vollständiger Speicher-Wartezeit lag bei maximal 0,00 %. Der I/O-Druck erreichte kurz 83,8 % im Sinne von Linux PSI. Das ist der Anteil im Messfenster, in dem alle aktiven Aufgaben auf I/O warteten.

Zu Beginn waren auf dem Windows-Laufwerk C: rund 18 GiB frei. WSL stellte keine auslesbaren CPU-Temperatursensoren bereit. Die Abfrage der GPU über NVML scheiterte am Betriebssystemzugriff. Die Messwerte erlauben daher keine Aussage zu Temperatur oder GPU-Auslastung.

[Hardware-Zeitreihe WSL](hardware-wsl.csv) · [Hardware-Zeitreihe des Snapshot-Versuchs](hardware-vm-snapshot.csv) · [Hardware-Zeitreihe der VM mit zwei vCPUs](hardware-vm-2-vcpu.csv) · [Hardware-Zeitreihe der VM-Wiederholung](hardware-vm-4-vcpu.csv) · [Fallvergleich JSON](vergleich-wsl-debian.json) · [Prüfsummen der beiden Testprogramme](binary-sha256.txt) · [Git-Stände und lokale Änderungen](revisions.json)

Das vollständige Arbeitsarchiv liegt im lokalen Laufordner `research/results/testserie-20261211-090652/`.
