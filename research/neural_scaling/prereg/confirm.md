# Festlegung vor den neuen Reizfolgen und Debian-Aufnahmen

Ausgangspunkt ist die abgeschlossene Matrix aus 432 Läufen. Die 24
abgebrochenen Kalibrierungen der Zusatzvergleiche betrafen ausschließlich
256 und 512 Eingangszellen. Ihre Messnetze erhalten genügend Zellen
für den Eingang, alle 504 Vergleiche werden wiederholt.

## E04, E06, E12

Primärer Kontrast ist der Vorteil des Rasters mit vier Abschnitten
gegenüber der Zellmenge aus genau denselben Spikes bei p=2, N=512,
d=24. Im Pilot betrug die SD der gepaarten Differenz über sechs
Netzmittel 0,234 und über zwei Quellenmittel 0,059. Für einen relevanten
Effekt von 0,15 wählen wir 16 neue Netze und vier Quellen, grob
1,96 √(0,234²/16 + 0,059²/4) ≈ 0,13 Halbbreite. Diese Rechnung
vernachlässigt Interaktionen. Keine garantierte Teststärke. Unabhängige
Wiederholung mit nochmals 16 × 4. Beide Punktschätzer müssen mindestens
0,15 betragen und beide zweiseitigen 95%-Perzentilintervalle über null
liegen. Gekreuzter Bootstrap über Netze und Quellen, 4000 Ziehungen.
Jeweils vollständige, gepaarte Blöcke. Startwerte 201–216 mit 31–34,
301–316 mit 41–44. Sechs Alternativen, 18 Entscheidungen wie im Pilot.
Ein Gewinn gilt nur für die externe Auslese. Gleiche Latenz und
Aktivität durch identische Versuche. Kein zusätzliches Tuning.

Die Leistungsfläche wird vorab auf den 36 Matrixpunkten geschätzt.
Vorgaben sind konstantes Modell, Logit auf log2(p/2), log2(N/512),
log2(d/16) und quadratische Erweiterung mit paarweisen Interaktionen.
Ridge 0,1 ohne Interzeptstrafe. Kleinste mittlere quadratische Abweichung
bei jeweils ganz zurückgehaltener N-Stufe wählt das Modell je Ziel.
Für stetige Messgrößen gilt lineare Regression auf denselben Basen.
Startwerte und Quellen werden je gemeinsam resampelt. Alle Prognosen
werden vor Beginn der Vergleichsläufe gespeichert. Primär gilt ein
maximaler Absolutfehler von 0,10 je Gruppe und Wiederholung für den
Anteil strikter Treffer bei N=768 und 3072 mit p=2 und d=16. Zusätzliche
Übertragungstests bei 768 mit p=3, unabhängiger Verzweigung oder
1 ms zusätzlicher Verzögerungsstreuung bleiben getrennt. Bei Wechsel
von Layout bzw. Verzögerung wird die ursprüngliche Prognose unverändert
verwendet. Sekundär p=2, d=16, N=512 und 1024. Keine Schätzung eines
Massenexponenten ohne identifizierte Grenze der Zulässigkeit.

Ein zulässiger Punkt benötigt gemeinsam mindestens 50 % Treffer, maximal
je 10 % Stille und Sättigung, empirisches 90%-Latenzquantil ≤ 10 ms
(ohne Antwort 12001 µs), mindestens 75 % Erhalt der tatsächlich nach
A erkannten Fälle, A und B jeweils mindestens zur Hälfte erkannt.
Budget je Lauf 4096 Zellen, 98304 Kontakte, 2 GiB und 90 s.
Unbekannte Retention genügt nicht. Kein Abschneiden stummer Läufe.

## Folgeversuche

Explorativ mit eigenen Quellen und Starts. Die Häufung von Sättigung bei
breiter Projektion und Ausbleiben früher motorischer Zuordnungen begründen
den Vergleich räumlicher Umverteilung, getrennter Schnitte und lokaler
Entwicklung. Regionaler Zugewinn muss bei gleichem Zell- und Kontaktbudget
die Kontrolle übertreffen und Stille sowie Sättigung innerhalb fünf
Prozentpunkten halten. Der E08-Test verlangt beide Richtungen mit
passender Vertauschung und scheiternder motorischer Alleinerklärung.
Für E10 bleiben auf dem Debian-Zweig vier getrennte Aufnahmeserien mit
neuen Zeichen und je sechs Netzstarts reserviert. Unveränderte Auslese,
Vergleich mit der alten Verdichtung und eingefrorenem System. Frische
Einzelaufnahmen eines gemeinsamen Gasts sind keine unabhängigen VMs.
