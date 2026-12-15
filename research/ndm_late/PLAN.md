# NDM-0 · Später zugängliche Wirkungen

Ergänzende Prüfung, vor Ausführung festgelegt. Anlass waren die Ergebnisse
des Piloten und der ersten Hauptserie. Wenn alle sieben Zuordnungen schon
zur Halbzeit gelingen, ist ein weiterer erstmaliger Erwerb dort ausgeschlossen.
Die Hauptkriterien bleiben bestehen. Diese Untersuchung prüft nur das
gemeinsame Auftreten von Erwerb und Erhalt auf neuen Starts.

## Versuchsaufbau

Zwei Serien mit je vier Graphen und drei räumlichen Belegungen (85401–04
× 8541–43 und 85411–14 × 8551–53). Das unveränderte NDM-0-Programm
erhält ausschließlich RGB-Bilder über seinen Live-Eingang. Sieben
unterschiedliche Flächen in einem Raster von 16 × 16 Pixeln ändern
bei einer Aktion ihren Helligkeitszustand. Zwei zufällig bestimmte
Schalter reagieren zunächst nicht. Die jeweiligen Motorentladungen und
Aktionskopien bleiben möglich. Der erste Schritt zeigt nur Schwarz.

Bei t = 30 s die Sitzung inklusive Gewebe, Sensorzustand und ausstehender
Aktion speichern. Aus demselben Zustand werden drei Welten bis t = 60 s
fortgesetzt. Die erste ausstehende Wirkung gehört noch zur alten Welt.
Die Aufteilung ist eine äußere Versuchsbedingung. Das Gewebe erfährt
weder eine Phasenkennung noch den erwarteten Effekt.

| Welt | Bisherige fünf Funktionen | Späte zwei Funktionen |
|---|---|---|
| open | verfügbar | neu verfügbar |
| replace | blockiert | neu verfügbar |
| blocked | verfügbar | weiter blockiert |

Zusätzlich ein von Anfang an eingefrorener Durchlauf mit Öffnung.
Kopien nach 0, 15, 30, 45 und 60 s. Strikte motorische Zuordnung wie
in [NDM-0](../ndm0/PLAN.md) mit mindestens vier eigenen Zellen,
eindeutigem Vorsprung und Fehlen der richtigen Antwort bei Kappung
aller Kopiezweige der ausgelösten Aktion. Zusätzlich jeweils eine
gleich große Kontrollkappung am nächsten Motor. Es werden ausschließlich
Antworten 1,5 ms nach einer Einzelanregung auf Kopien gezählt.
Natürliche Gleichzeitigkeit wird durch eine gleichzeitige Leerkopie
abgezogen. Die Auswertung erhält Gewichts- und Gewebezustand nur lesend.

## Entscheidung

A gilt für eine der fünf alten Funktionen bei Misserfolg vor Erfahrung,
tatsächlich sichtbarer Wirkung und Erfolg bei 30, 45 und 60 s. B gilt
für eine der zwei späten Funktionen bei Misserfolg vor Öffnung in allen
drei Tests, Ausführung mit sichtbarer Wirkung danach und Erfolg nach
60 s. Mindestens zwei A und ein B im selben Verlauf. In jeder Serie
mindestens sechs von zwölf offenen Verläufen und ≥25 Prozentpunkte
Vorteil mit strikt positiver unterer Intervallgrenze gegenüber `blocked`
und dem eingefrorenen Arm. Zusatzvergleich `replace` gegen `open` für
Erhalt ohne erneute sichtbare Wirkung. Für die Blockadekontrolle zählen
auch zufällige späte Treffer ohne tatsächliche Wirkung als mögliche
Scheinzuordnung. Sonst würde die Sperre bereits per Definition zum
Misserfolg führen. Alle späten Scheinzuordnungen separat berichten.

Gepaarter Bootstrap über Netz und Belegung mit 4 000 Ziehungen, Seed 8540,
95-%-Perzentilintervalle. 2 GiB pro Prozess, 90 Sekunden pro Abschnitt.
Alle Verläufe wiederholen, einschließlich der gespeicherten Zustände.
Keine Zuschreibung von Planung oder langfristiger Konsolidierung.
