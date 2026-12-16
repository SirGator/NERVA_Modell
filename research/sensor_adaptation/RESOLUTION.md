# LR-0088 · Nachprüfung der Auflösung

Explorativ nach dem Hauptversuch. Die 24 natürlichen Debian-Proben
bleiben dieselben. Dasselbe Rezeptormodell erhält Rastergrößen
16 × 16, 32 × 20, 64 × 40 und 160 × 100. Ort, Zahl und Fläche
der Rezeptorfelder ändern sich dadurch gemeinsam. Die Zahl der
orthogonalen Nachbarn je innerem Feld bleibt vier. Die physische
Reichweite dieser Nachbarn ändert sich mit der Feldgröße.
Ein reiner Effekt der Zahl der Neuronen folgt daraus nicht.

Nach 128 Takten messen wir für jede Auflösung die absolute Anregung,
den räumlichen Kontrast und die räumlich zentrierte Kombination.
Die Kriterien und die Schwelle 0,85 sind wie im Hauptplan. Zusätzlich
vergleichen wir den kleinsten Eigenkosinus mit dem größten
Fremdkosinus. Liegt der kleinste Eigenkosinus strikt über dem größten
Fremdkosinus, existiert auf den vorliegenden Aufnahmen eine einzige
trennende Schwelle. Wir kalibrieren diese Schwelle nicht für neue
Aufnahmen. Das Kriterium ist ein Deskriptor und keine unabhängige
Bestätigung einer geänderten Schwelle.
