# LR-0084 · Vorabfestlegung der Kalibrierung

Ausgangspunkt ist die [Lastreihe in LR-0079](../fixed_vision/LOAD.md).
Getrennte Kalibrierung auf den archivierten Debian-Paaren 81 und 82,
gekreuzt mit Netzstarts 84001–84004. Weder diese Zuordnungen noch diese
Starts dienen der Bestätigung. Neue Bildpaare werden vor Abschluss
der Kalibrierung nicht für die Auswahl verwendet.

Das Rückweggewebe mit 256 Zellen und 2048 Kontakten bleibt räumlich
fixiert. Rezeptoranordnung NestedBranches mit 16er und 64er Kacheln.
Physische Dosis 2 aus der Lastreihe. Die vorbereitete Reizfolge
übernimmt LR-0080 mit 24 wechselnden Paarbeispielen einzeln und mit q,
384 ms Pause, zwölf weitere Beispiele des jeweils anderen Kalibrierpaars,
erneute 384 ms Pause. Für jede Phase liegen die vollen Eingaben aller
Darstellungen auf getrennten Diagnosekopien vor.

Mit r² = (y−0,875)² + (z−0,875)² gilt am Ort eines Neurons
s = exp(−4x²) · (0,9 + 0,1 · exp(−r²)). Dieser kontinuierliche Wert
beeinflusst die Parameter ohne Gruppen-ID. Die Grundschwelle ist
1 − b(1−s). Der native Anpassungszustand addiert nach jeder eigenen
Entladung a·s² und klingt mit Zeitkonstante 1280 ms ab. Dadurch setzen
häufig aktive Zellen ihre Schwelle herauf und erhalten sie in Ruhe
zurück. Die tiefere Grundschwelle ist eine räumliche Vorannahme.
Unabhängiger Schalter für eine von 4 bis 10 ms ansteigende
Membranzeitkonstante 4000 + 6000(1−s) in µs.

Erste Auswahl unter a ∈ {0,04, 0,10, 0,20} und b ∈ {0,16, 0,28, 0,40},
ohne längere Membranzeit. Es zählt allein, wie häufig S und C je ein
bis 57 Zellen sowohl bei Einzelzeichen als auch mit qs rekrutieren.
Alle drei Nachmessungen müssen je physischem Motiv zugleich bestehen.
Bei Gleichstand die kleinere Summe der vier Abweichungsanteile
(S gesättigt bei qs, C stumm beim Einzelzeichen, C gesättigt bei qs,
S stumm beim Einzelzeichen) über die drei Nachmessungen, dann
kleineres a und b. Keine Muster- oder Erfolgslabels für die Auswahl.

Zweite Auswahl eines festen Schwellenfelds 1 − b(1−s) + d·s² bei
d ∈ {0, 0,125, 0,25, 0,5, 0,75, 1, 1,5, 2}. Das b der ersten
Auswahl bleibt gleich. Jeweils separat für beide Membranzeitfelder.
Die Synapsen des festen Vergleichs bleiben eingefroren. Kleinste
maximale Abweichung zur plastischen dynamischen Variante über
Anteile für Stille, Sättigung und mittlere Rekrutierung geteilt durch
64, jeweils S und C, Einzelzeichen und qs, gepoolt über alle drei
Nachmessungen. Dann kleinste Summe absoluter Differenzen, dann kleineres
d. Angleichung in einer Bestätigungsserie gilt nur bei allen zwölf
Abweichungen ≤0,10. Ohne diese Bedingung verbleibende Aktivitätsunterschiede
mitberichten. Keine Nachjustierung.

Acht Archivvergleiche vor der Messung aus der LR-0079-Lastreihe.
Netz 79011, Paar 81, Dosis 2, vier Ausgangsgeometrien, plastischer
und eingefrorener Zustand. Nur bei gleicher Eingabe- und vollständiger
Ausgabeprüfsumme fortfahren.
