# H188 · Was festigt die lokale Bestätigung?

[Plan und Regel](H188.md) · [Implementierung](confirmation.py) · [Vergleich](confirmation_replay.py) · [Tests](test_confirmation.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/b4a07a3a7f764187e5174c92217dddf084108358/research/validation/CheckConfirmation.lean)

**Die Bestätigungsspur verbesserte die erste freie Wahl insgesamt
nicht.** Sie brachte in sechs Fällen den fehlenden Buchstaben, löste
aber zehn zusätzliche Tasten bei Warteaufträgen aus. Im Ergebnis
sank die Zahl passender erster Entscheidungen von 40 auf 36.
Schon eine einzelne passende Aktivierung genügen zu lassen ergab 34.
Die Grundregel bleibt als Referenz erhalten.

## Welche Ergebnisse stammen aus der VM?

In [H186](H186-results.md) bearbeitete das Netz 48 Aufträge im
Debian-Gast. In H188 verwendeten wir dieselben verlustfreien
Sensorbilder des Unterrichts, dieselben Anfangszähler und die
geprüften Motorzustände am Beginn jeder Prüfung. Der lokale
Zusatz wurde ausschließlich im Nachlauf gelernt. An der
Motorik des Unterrichts änderten wir nichts. Die Ausgabe war dort
vollständig gesperrt. Die getestete Änderung betrifft die
Wirksamkeit der Kontakte beim Auslesen.

Die Gegenrechnung beginnt vor der ersten Beobachtung der Prüfung.
Bei der ersten abweichenden freigegebenen Aktion endet sie. Danach wäre
die Bildfolge der veränderten VM unbekannt. Die Zahlen unten beziehen
sich allein auf **die erste freie Wahl**. Ein Tastendruck kann in
einem vollständigen Versuch noch korrigiert oder wiederholt werden.
H188 erhält deshalb keine zusätzlichen Erfolge im Gast zugeschrieben.

| Unterricht | Basis | Bestätigung mit Spur | Festigung schon beim ersten passenden Impuls |
|---|---:|---:|---:|
| NN, ein Leerzeichen | 14/16 | 14/16 | 14/16 |
| WW, drei Leerzeichen | 14/16 | 12/16 | 12/16 |
| RR, vertauschte Demonstrationen | 12/16 | 10/16 | 8/16 |
| Buchstabe verlangt | 18/24 | 24/24 | 24/24 |
| Pause verlangt | 22/24 | 12/24 | 10/24 |
| Gesamt | 40/48 | 36/48 | 34/48 |

Dies sind paarweise Vergleiche an einem Ausgangsnetz. Die letzten
beiden Teilgruppen schneiden dieselben 48 Prüfungen nach Auftrag.
Alle 16 Änderungen durch die Spur waren Wechsel von Pause zu Taste.
Die Kontrollen in [H187](H187-results.md) zeigen, wie die Motorik
eine mögliche Taste durch schnelles Abklingen zurückhalten kann.

## Was wird lokal bestätigt?

Ein gespeicherter Kontaktwert B wirkt vorübergehend mit dem Faktor
q/8 zusätzlich zum Grundkoeffizienten C. Nur eine gleichgerichtete,
bereits vorhandene Spur und eine passende lokale Koaktivität können
q erhöhen. Der Impuls trägt eine Richtung, die Bestätigung selbst
ist nichtnegativ. Ein negatives B kann damit ebenfalls gestützt werden.
Fehlende Bestätigung lässt die zusätzliche Wirkung auslaufen.
Die bisherigen Grundzähler lernen weiter. Weder der Testauftrag
noch seine Bewertung werden an diese Regel übergeben.

| Verlauf | Bestätigungen nach 1 Fenster | Nach 2 Fenstern | Verschiedene bestätigte Kontakte | Am Ende noch wirksam |
|---|---:|---:|---:|---:|
| NN | 190847 | 38186 | 24396 | 21525 |
| WW | 190299 | 38071 | 23969 | 21732 |
| RR | 192999 | 42926 | 26141 | 13963 |

Der zeitliche Abstand bezieht sich auf den letzten passenden Impuls.
Die ersten beiden Spalten zählen auch Wiederholungen am selben
Kontakt. In RR gab es mit 235925 Bestätigungen sogar mehr als in
den beiden anderen Verläufen. Häufigkeit ist hier kein Maß für die
Richtigkeit des Unterrichts. Die Regel kann weder die Quelle
beglaubigen noch aus einer Pause allein auf aktives Warten schließen.

## Dauer und Korrekturfähigkeit

Bei unveränderten Grundzählern ließen wir die zusätzliche Wirkung
in Einzelschritten abklingen. Jede Spalte ist ein eigener Test ab dem
gleichen Motorzustand. Es wurden keine weiteren Bilder gelernt.

| Schritte ohne Bestätigung | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Spur, richtige Erstwahlen | 36 | 40 | 38 | 40 | 42 | 40 | 40 | 40 | 40 |
| Einmal, richtige Erstwahlen | 34 | 34 | 36 | 40 | 40 | 40 | 42 | 40 | 40 |
| Spur, Abweichungen zur Basis | 16 | 12 | 10 | 8 | 6 | 0 | 0 | 0 | 0 |

Die 42 Treffer bei vier bzw. sechs Schritten sind nachträglich
sichtbare Spitzen in denselben Daten. Sie rechtfertigen keine
Wahl einer optimalen Wartezeit. Ab Schritt fünf stimmt für die
Spur die erste Entscheidung wieder überall mit der Basis überein,
obwohl einzelne Kontaktzusätze noch bis Schritt sechs wirken.

Lean beweist, dass der Zusatz bei fehlender Bestätigung spätestens
nach acht Schritten null ist. B kann dann noch gespeichert sein.
Bei beschränkten Grundkoeffizienten bleibt auch nach beliebig
vielen Schritten der Einfluss beschränkt. Der konkrete Zahlenbeweis
für die MM-Zähler gilt bis 288 Beobachtungen. Die Festigung ist
keine Garantie für längeres Behalten richtiger Zuordnungen.

Ein synthetisches Gegenbeispiel in Lean zeigt, dass bloßes
Verdoppeln derselben Beobachtung eine Bestätigung auslösen kann.
Ein anderes Beispiel zeigt einen Grundwert von −3 bei noch
positivem Gesamtwert +8 in Achteln. Nach zwei aktiven Gegenimpulsen
ist der Gesamtwert −588 in Achteln. Falsche Festigung kann eine
Berichtigung verzögern. Das beweist Korrigierbarkeit in diesem
Beispiel. Schutz vor absichtlicher Manipulation, langfristige
Gedächtnisleistung und weitere Exploration bleiben offen.

[H189](H189-results.md) untersucht die Verschiebung zur Taste.
[H190](H190-results.md) prüft widersprüchliche Wiederholungen.

## Nachrechnung

Die unveränderte Rechnung stimmt mit den Grundzählern aller drei
Verläufe, sämtlichen Testströmen, Motortakten und 48 Motorendständen
überein. Eine zweite Berechnung der Spuren über Zeitstempel bestätigte
die Unterrichtswerte und alle 48 untersuchten Bahnströme je Variante.
Für drei Prüfungen wurden zudem alle 19 Motorverläufe je Prüfung
ohne Wiederverwendung gleicher Zustände kontrolliert. Die zusätzlichen
Rechnungen beruhen auf demselben Material.

```bash
export OPENBLAS_NUM_THREADS=1
python -B -m unittest intrinsic.test_confirmation
python -B -m intrinsic.confirmation_replay "$INTR/H186" "$INTR/setup-H188/confirmation.json"
cd ../../NERVA_Math
lake env lean -j2 -DwarningAsError=true research/validation/CheckConfirmation.lean
```

Der Ausgabepfad muss frei sein. SHA-256 der lokalen Rechnung
`0b3a5b98ab0bf352f0fc9229b37ac4a753af796c146aa5d40784351a0f4b956b`.
