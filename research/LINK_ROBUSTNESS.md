# LR-0081 bis LR-0083 · Was verhindert den Aufbau längerer Erfahrungsketten?

15. Dezember 2026 · [Ausgangspunkt LR-0080](LR-0080.md) ·
[Mathematische Grenzen](https://github.com/SirGator/NERVA_Math/blob/main/research/validation/LinkStudy.md)

**Der wichtigste Engpass ist die Weitergabe eines bereits erkannten
Musters.** In einem dichten Netz blieben bei ähnlichen Reizen 143 von
144 einzeln ausgelösten Antworten korrekt. Beim alleinigen Start mit X
gelang keine der 48 vollständigen Ketten. Eine richtig zugeordnete
Zwischenantwort kann viele weitere Zellen aktivieren. An der letzten
Stufe konkurrieren dann mehrere vollständig aktive Muster.

## Die entscheidende Gegenprobe

Gemeinsam sind jeweils vier der 16 Eingänge in jeder Gruppe von X bis W.
Die Gruppen liegen auf demselben zufällig verbundenen Gewebe mit 256
stationären Zellen. Die Paarungen X→Y, Y→Z und Z→W wurden separat
erlebt. Zwei Serien mit je drei Graphen, zwei Reizbelegungen und vier
gemeinsam erlernten Zuordnungen je Sitzung. Für dieselben 48 Pfade
wurde die tatsächliche Y-Welle nach Ruhe auf getrennten Kopien
wieder eingespielt. Z bezeichnet die zweite Antwort nach X.

| Stimulation der Kopie | Z korrekt, Serie 1 | Z korrekt, Serie 2 |
|---|---:|---:|
| Nur die tatsächlich aktiven Zellen des vorgesehenen Y | 24/24 | 24/24 |
| Dazu alle beobachteten Zusatzquellen | 6/24 | 1/24 |
| Statt der beobachteten Zusätze gleich viele zufällige Quellen gleicher Polarität | 15/24 | 22/24 |
| Unveränderter Verlauf ab X zum Vergleich | 7/24 | 1/24 |

Die [Diagnose](dense_transfer/REENTRY.md) zeigt einen Effekt der
konkreten Mitaktivierung. Die Schnittmenge mit dem vorgesehenen Y
verwendet außerhalb des Gewebes bekannte Gruppen. Sie ist ausschließlich
eine Messintervention. Kein Eingriff liefert dem lernenden Gewebe einen
Zielwert. Selbst im günstigsten Eingriff erreichte W nur 11/48 korrekte
Einzelantworten. Eine allgemeine Lösung für die Weiterleitung fehlt.

## Was jeweils gemessen wurde

| Reihe | Ergebnis und Grenze |
|---|---|
| [LR-0081 · Grad, Masse, Kontaktbudget](density_links/README.md) | Bei 256 Zellen und gleichem Einzelgewicht gelangen mit 64 Eingängen 83 und 73 von je 128 strengen Ketten, bei 8 Eingängen jeweils null. Bei gleicher anfänglicher Betragssumme blieben 38 und 30 Erfolge. Die zweite Serie unterschritt die verlangten 25 Punkte Vorsprung. |
| [LR-0081 · Übertragung auf ähnliche Reize](dense_transfer/README.md) | Mit 128 Eingängen und begrenzter Anfangssumme gelangen bei disjunkten Gruppen zweimal 24/24, mit vier gemeinsamen Eingängen auf allen Stufen zweimal 0/24. Auf allen 48 letzten Antworten war mindestens eine falsche Gruppe vollständig aktiv. |
| [LR-0082 · Überlappung und Konkurrenz](overlap_learning/README.md) | Vier gemeinsame Eingänge nur in X ergaben 37 und 42 von je 72 strengen Erfolgen. Mit gleicher Überlappung auf allen Stufen blieben 18 und 24. Lokaler Abzug ließ Konkurrenz und oft auch die richtige Antwort verstummen. Der Vorteil gegenüber einer schwächeren, aktivitätsangepassten Regel reichte für das ursprüngliche Ziel nicht aus. |
| [LR-0083 · Zeitliche Robustheit](timing_links/README.md) | ±200 µs Pulsstreuung allein im Training ergab 9 und 13 von je 48 strengen Erfolgen, nur beim Abruf 27 und 26. Bei adaptiven Leitungszeiten machte ein zweites vorab festgelegtes Raster auf frischen Starts mehr Antworten sichtbar. Ob NERVA diese intern nutzen kann, bleibt offen. |
| [LR-0083 · Gemeinsame Belastung](link_stress/README.md) | Bei gemeinsamen Eingängen, gestreuten Laufzeiten, Pulsversatz und Hintergrund erreichte ein kürzerer Paarabstand 4 und 8 von je 48 Prüfungen. Die Mindestzahl 12 wurde verfehlt. |
| [LR-0083 · Synapsenausfall](contact_loss/README.md) | Bei acht fest gesperrten Kontakten von 64 je Ziel gelangen dieselben 7/15 und 6/13 Erfolge wie in der Referenz. Bei wechselnden Sperren blieben 2/15 und 0/13. Eingriff ab Beginn, keine isolierte Gedächtnislöschung. |

Strenge Erfolge verlangen Erwerb und Erhalt aller direkten Übergänge
und der jeweiligen Teilketten auf voller und verkürzter Eingabe.
LR-0081 im Raster und LR-0082 verwenden wie vorab festgelegt
`strict`. Der dichte Übertragungstest und die Zeitreihen verlangen
mit `strict_prior` zusätzlich eine fehlende Antwort unmittelbar vor
dem jeweiligen Lernblock. Einzeltreffer nach Ruhe haben ein anderes
Kriterium. Die unterschiedlichen Nenner und Kontrollen dürfen nicht
zu einer Gesamtleistung verrechnet werden.

## Theorie und technische Prüfung

Die elf [Lean-Module](https://github.com/SirGator/NERVA_Math/tree/main/research/lean/Research/LinkStudy)
umfassen 84 bedingte Sätze und Gegenbeispiele. Besonders relevant ist
die Voraussetzung bei der Komposition. Dieselbe Zustandsabbildung muss
auf dem tatsächlich weitergegebenen Zwischenwert wirken. Ein identischer
Name der siegreichen Gruppe garantiert keine gleichen Folgezustände.
Die Beweise betreffen endliche Modelle. Sie verifizieren weder die
Messdaten noch den Simulator als Ganzes.

Alle Eingriffe nutzen den unveränderten NERVA-Kern, die nativen
Rust-Versuche und externe Versuchssteuerung. Koordinaten bleiben
stationär. Keine Gradienten, globale Fehlerfunktion, Aufgabenbelohnung,
Antwortetiketten im Lernen oder festgelegte Kommunikation zwischen
Hirnregionen. Die auswertenden Skripte besitzen die Zielzuordnung.
Die synthetischen Eingangsgruppen sind vorgegeben. Zu ihrer Entstehung
aus Pixeln liefern die Versuche keinen Nachweis.

| Versuch | Geplante und ausgeführte Sitzungen einschließlich technischer und Kontrollarme | Technisch nachgerechnet |
|---|---:|---:|
| [Dichte](density_links/REPRODUCE.md) | 1587 | 1587 |
| [Transfer](dense_transfer/README.md) | 156 | 156 |
| [Überlappung](overlap_learning/REPRODUCE.md) | 1817 | 600 inklusive aller Validierungen |
| [Zeit](timing_links/README.md) | 640 + 72 | 640 + 72 |
| [Gemeinsame Belastung](link_stress/README.md) | 264 | 264 |
| [Ausfall](contact_loss/README.md) | 60 | 60 |

Die 4596 Aufträge umfassen Wiederverwendung von Reizen, Kontrollen,
Kalibrierungen und jeweils gekoppelte Graphen. Die zwölf weiteren
Wiederholungen mit Diagnosekopien verwenden dieselben Verläufe.
Sie bilden keine neue Stichprobe. Die Dichtestudie dokumentiert auch
abgebrochene Erstversuche, höhere Zeitlimits und nicht eindeutig
ausführbare Sperren. Prüfsummen und Rohzähler stehen bei jeder Reihe.

Aus `NERVA_Modell/research` mit NumPy, lokalem Cargo-Cache und
benachbartem `NERVA` lassen sich die Studien einzeln wiederholen.

```bash
export PYTHON=python3 WORKERS=4
bash density_links/verify.sh
bash dense_transfer/verify.sh
bash overlap_learning/verify.sh --main
bash timing_links/verify.sh
bash timing_links/verify_phase.sh
bash link_stress/verify.sh
bash contact_loss/verify.sh
```

Der vollständige Kalibrierlauf für LR-0082 ist über
`bash overlap_learning/verify.sh` erreichbar. Der separate Prüfweg
für die Mathematik ist `bash check.sh` in `NERVA_Math`.

## Nächste Entscheidung

Zuerst sollte geprüft werden, **welche zusätzlichen Kontakte die
falschen Gruppen rekrutieren**. Gleiche Zahl und Polarität kontrollieren
weder synaptische Gewichtssumme noch Empfänger. Ein Vergleich bei
auch diesen Größen angeglichenen Zusatzquellen kann die Hypothese
weiter eingrenzen. Der [Folgeplan](LINK_NEXT.md) beschreibt den
nächsten Versuch und die Abfolge bis zur isolierten Debian-Umgebung.

### Technische Reproduktion der Messstände

Die Manifeste dokumentieren jeweils den Ausgangscommit, die tatsächlich
ausgeführte Binärdatei und lokale Änderungen über Quelldigests. Der
spätere gemeinsame Fensteraufruf für Dichte und Ausfall ist in der
[Reproduktionsanleitung](density_links/REPRODUCE.md) beschrieben.
Für das Zeitexperiment und die Kontaktsperren wurden danach ausschließlich
Rust-Datenhaltung und die Iteration über Kontaktlisten vereinfacht.
Die Rückwärtsdifferenzen für [Zeit](timing_links/results/measurement.patch)
und [Ausfall](contact_loss/results/measurement.patch) dokumentieren
die bei den ersten Messungen verwendeten Fassungen. Die 640 + 72
Zeitversuche, alle 264 kombinierten Belastungen und alle 60
Kontaktausfallversuche lieferten nach Neubau wieder dieselben
deterministischen Ergebnisse.
