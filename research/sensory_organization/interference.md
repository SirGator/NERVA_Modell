# Wo geht die zuvor gelernte Antwort verloren?

**Von 351 verlorenen Zuordnungen kehren 307 zurück, wenn eine Testkopie
nur die früheren motorischen Gewichte erhält. Mit den früheren inneren
Gewichten allein sind es neun.** Alle neun gehören auch zur ersten
Gruppe. Bei 44 Verlusten genügt keine der beiden einzelnen Rücknahmen.

Das spricht in diesem Versuch für einen starken Beitrag der motorischen
Kontakte. Die Rücknahme verwendet gespeicherte Gewichte. Sie ist ein
Eingriff von außen und belegt weder selbständige Erholung noch, dass im
aktuellen Netz eine vollständige unzugängliche Erinnerung erhalten ist.

[Ausgangsbefund](savings.md) · [Native Eingriffe][engine] ·
[Versuchsablauf](interference.py) · [Rohdaten](results/interference.json.gz) ·
[Einzelmessungen](results/interference-estimates.json.gz) ·
[Vergleiche](results/interference-report.json.gz) · [Nachzählung](audit_interference.py)

## Wie verändert die Auffrischung beide Aufgaben?

Aus dem [Wiederlernversuch](savings.md) werden alle 48 Netzstarts
mit beiden Aufgabenreihenfolgen und vier Handlungsbelegungen
übernommen. Der erste Block übt A 36-mal, der zweite B 36-mal.
Nach diesen 72 Übungen stimmen die Netzantworten und Messwerte
zwischen allen vier Lernbedingungen überein. Bei 36 weiteren
A-Übungen variiert, welche Kontakte weiterlernen dürfen. Die
Eingangskontakte bleiben in allen Bedingungen unverändert.

Die Tabelle zählt für A und B jeweils 1.152 Fälle auf neuen Ansichten.
Jeder Fall verlangt zwei richtige Handlungen bei gegensätzlicher
Belegung desselben Bildes. Die letzte Spalte zählt ausschließlich
Verluste unter den 385 nach Schritt 72 erfolgreichen B-Fällen.

| Lernfähig bei erneuter A-Übung | A richtig | B richtig | Davon B erhalten | B verloren |
|---|---:|---:|---:|---:|
| Keine Kontakte | 299 | 385 | 385 | 0 |
| Nur innere Kontakte | 299 | 364 | 339 | 46 |
| Nur motorische Kontakte | 416 | 41 | 40 | 345 |
| Beide Bereiche | 369 | 35 | 34 | 351 |

Wenn nur die inneren Kontakte weiterlernen, bleibt die Summe richtiger
A-Fälle gleich. 27 zuvor richtige Fälle gehen dabei verloren und
27 kommen hinzu. Wenn beide Bereiche lernen, bleiben von 299 richtigen
A-Fällen 171 übrig. 198 kommen hinzu, darunter 153 Rückkehrer, die nach
der ersten Übung bereits richtig waren. Eine gleichbleibende oder
steigende Trefferquote kann also erhebliche Verluste verdecken.

## Was geschieht beim Austausch auf einer Kopie?

Nach der erneuten A-Übung mit beiden lernfähigen Bereichen bleiben alle
elektrischen Zustände auf dem letzten Stand. Unmittelbar vor den Tests
werden auf Kopien nur die gewählten Gewichte auf den Stand nach
72 Übungen zurückgesetzt.

| Frühere Gewichte auf der Kopie | A richtig | B richtig | Von den 351 verlorenen B-Fällen zurück |
|---|---:|---:|---:|
| Keine | 369 | 35 | 0 |
| Nur innere | 407 | 39 | 9 |
| Nur motorische | 299 | 364 | 307 |
| Beide Bereiche | 299 | 385 | 351 |

Mit beiden Gewichtsgruppen zurück stimmen alle 384 Antwortserien
einschließlich der motorischen Zeiten exakt mit den Antworten nach
72 Übungen überein. Nach Aufheben des Eingriffs stimmen sie wieder mit
den späteren Antworten überein. Die motorischen Zellen besitzen im
verwendeten Netz keinen Rückweg ins innere Gewebe. Eine Änderung der
inneren Gewichte kann die Aktivität an den motorischen Eingängen und
dadurch deren späteres Lernen beeinflussen. Die umgekehrte Wirkung ist
baulich ausgeschlossen.

Im regulären Verlauf ohne Eingriff erhöht die erneute A-Übung den
Anteil richtiger Wechsel bei A um 6,08 Prozentpunkte und senkt ihn bei
B um 30,38 Punkte. Der Mittelwert sinkt um 12,15 Punkte mit einem
beschreibenden 95-%-Intervall von −14,32 bis −10,07. Zwölf weitere
B-Übungen führen zu 309 richtigen A-Fällen und 101 B-Fällen. Die
gemeinsame Quote steigt um 0,26 Punkte mit einem Intervall von −0,87
bis +1,43. Die Abfolge verschiebt damit vor allem den Erfolg zwischen
den Aufgaben.

## Aussagegrenzen und Prüfung

Die Auswertung ist eine nachträgliche Ursachenprüfung auf bekannten
Starts. Die [Intervalle](displacement_report.py) ziehen 99.999-mal
ganze Starts. Beide Reihenfolgen und alle zugehörigen Belegungen
bleiben zusammen. Die [unabhängige Kontrolle](audit_interference.py)
prüft 2.304 ursprüngliche Fälle, 29.952 Wechsel und 6.240 Kennwerte.
Bei zwei Unterbrechungen blieben vollständige Gruppen erhalten. Alle
384 Gruppen wurden über Programmkennung und Eingaben geprüft, keine
wurde im Ergebnis doppelt gezählt. Ihre gespeicherten Laufzeiten
summieren sich auf 1.728 s über alle Arbeiter.

~~~sh
export OPENBLAS_NUM_THREADS=1
p=sensory_organization/results
python3 -B -m sensory_organization.interference "$p/interference.json.gz" \
  --estimates "$p/interference-estimates.json.gz"
python3 -B -m sensory_organization.audit_interference "$p/interference.json.gz" \
  "$p/interference-estimates.json.gz" "$p/savings-estimates.json.gz"
python3 -B -m sensory_organization.displacement_report "$p/interference.json.gz" \
  "$p/interference-estimates.json.gz" "$p/interference-report.json.gz"
~~~

Für eine Neuaufnahme mit [Version d56b682][engine] beim ersten Befehl
neue Dateipfade und zusätzlich `--binary target/release/examples/sensory_organization
--folder /tmp/nerva-interference --jobs 4` verwenden.

[engine]: https://github.com/SirGator/NERVA_Modell/blob/d56b682e9d5e7cac210f85582745336598b3de0e/research/examples/sensory_organization/partition.rs
