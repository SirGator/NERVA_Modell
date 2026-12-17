# LR-0090-I · Vorabplan zur lokalen Abschwächung bei ausbleibender Koinzidenz

Das [Ausgangsbudget](../budget/README.md) beeinträchtigte bereits den
gemeinsamen Erwerb. Dieser Folgeversuch prüft eine gezieltere lokale
Regel ohne Summenbudget. Die alten Folgen und Gegenbeispiele sind
bekannt. Dies ist ein gepaarter Mechanismenversuch auf früheren
Erfahrungen.

## Ein einziger zusätzlicher Schritt

Im Lernfenster bleibt STDP aktiv. Beim Abschluss des Fensters von
64 ms wird pro plastischem Merkmalskontakt einmal geprüft, ob seine
Quelle im Fenster gefeuert hat und ob der Zielzelle während desselben
Fensters ein positives Signal über ihren eigenen festen, verzögerten
Motoranschluss zugestellt wurde. Nur im ersten Fall ohne den zweiten
gilt für die neue Gewichtsstärke nach STDP

```text
w_neu = max(0, w_nach_STDP − 0,022)
```

Der Schritt übernimmt den bestehenden Wert von a_minus. Die Bedingung
verwendet tatsächliche Aktivität und lokale Zustellungen. Weder der
eigene Planmotor-Spike noch der vorhergesagte Tastenname zählen als
motorische Rückmeldung. Inaktive Merkmale werden nicht abgeschwächt.
Die Zusatzregel läuft nur bei wiedergegebenen motorischen Erfahrungen.
Physische Wartefolgen und eingefrorene Prüfforks erhalten keinen
Zusatzschritt. Keine Zielbewertung, kein Belohnungssignal, keine
nachträgliche Anpassung des Schritts.

## Vergleich und Entscheidung

Wir übernehmen die [Umkehrfolge](../reversal/PLAN.md) für die zwölf
Netzstarts 93601–93612. Je Start gibt es zwei Zuordnungen im Zeitverlauf
mit und ohne Zusatzregel. Alle verwenden dasselbe native Netz,
dieselben Motoranschlüsse und die gepaarten Reihenfolgen mit den
bestätigten Debian-Effekten. Die rechnerische Umkehr vertauscht die
Sensorfolgen der beiden Motoranschlüsse. Sie ist ein Eingriff im Replay.
Die Kontrolle behält die ursprüngliche Zuordnung durchgehend.
Alle unbehandelten Antworten, Erwerbsspuren und Graphhashes müssen mit
dem ursprünglichen Umkehrarchiv übereinstimmen.

Wir prüfen dieselben elf Zeitpunkte sowie den Zustand vor Erwerb auf
vergänglichen Kopien. Ein korrektes Zielpaar verlangt je ein exklusives
Quorum der richtigen Motorgruppe mit mindestens sechs von acht Zellen
und stilles Warten. Nach 24 ursprünglichen Blöcken darf der Erwerb
gegenüber der freien Kontrolle nicht sinken. Nach 48 weiteren
umgekehrten Blöcken müssen mindestens 9/12 Paare korrekt umgekehrt
sein, nach 48 anschließenden ursprünglichen Blöcken mindestens 9/12
wieder richtig. Alle drei Bedingungen müssen gemeinsam für mindestens
neun Netzstarts erfüllt sein und gegenüber der freien Umkehrfolge
einen Gewinn von mindestens drei ergeben. Die Zusatzregel muss unter
durchgehend unveränderter Zuordnung an allen drei Zeitpunkten gemeinsam
mindestens neun Startnetze erfolgreich halten. Jede Warteprobe bleibt
stumm. Zwischenwerte, Stille und Doppelquoren sind diagnostisch.
