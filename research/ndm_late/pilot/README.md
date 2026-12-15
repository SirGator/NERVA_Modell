# Technische Vorläufe

Die beiden Pilotversionen dienten der Kalibrierung auf Netz 85000 und
Umgebung 8500. Sie gingen den unabhängigen Reihen voraus und gehören
nicht zur Bestätigung. Pro Version liefen die Arme `joint`, `frozen`
und `uncapped` jeweils 60 simulierte Sekunden.

| Eingriff | A | B |
|---|---:|---:|
| Anfangsstärke im Körper bei Abstand d | 0,033 + 0,24 / (1 + (d/2,5)⁴) | 0,024 + 0,37 / (1 + (d/2,5)⁴) |
| Basisterm der Schwellenanhebung | 0,12 | 0,20 |
| Potenzierung | 0,032 | 0,016 |
| Lernfenster in µs | 1100 | 750 |
| Obergrenze des Lerngewichts | 0,65 | 0,44 |
| Ausgangsfaktor | 2,75 bis 3,25 | 1,50 bis 1,80 |
| Eingangsfaktor | 1,50 bis 2,00 | 1,10 bis 1,40 |
| Gesättigte Takte mit beiden Budgets | 361 von 600 | 0 von 600 |
| Gesättigte Takte ohne Budgets | 461 von 600 | 354 von 600 |

Jedes Archiv enthält die drei Ausgaben und die SHA-256-Werte von
Programm und Quellen. Für jede Version beschreibt eine eigene Patchdatei
die Änderungen vom jetzigen Quellstand zurück zur damaligen Fassung.
Die beiden Fassungen vor der Uhrenkorrektur setzten Proben relativ zum
letzten verarbeiteten Ereignis an. Ein Neustart konnte deshalb bei
ereignislosen Restintervallen scheitern. Die bestätigte Fassung schließt
das gesamte Fenster am physikalischen Messzeitpunkt und prüft diesen
Zeitpunkt beim Laden.

Die Pilotdateien ausschließlich in einer temporären Kopie rekonstruieren.
Aus dem Ordner `NERVA_Modell/research` erzeugt dieser Befehl für A ein
neues Verzeichnis. Für B die Variable entsprechend setzen.

```bash
version=A
temp=$(mktemp -d)
cp -R examples/ndm0.rs examples/ndm0 "$temp/"
patch -p0 -d "$temp" < "ndm_late/pilot/$version.patch"
sha256sum "$temp/ndm0.rs" "$temp"/ndm0/*.rs
```
