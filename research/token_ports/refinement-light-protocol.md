# Verändert dieselbe Hemmung die Benennung bei unterschiedlicher Helligkeit?

Beim [letzten Versuch](refinement-update.md) fielen Zielspikes bei
dunkleren Bildern häufiger aus. Die bisherige Reihenfolge koppelt die
Helligkeit an gerade und ungerade Besuche. Wir trennen die Helligkeit
des aktuellen Bildes von Maske, Bildklasse und Vorgeschichte.

## 40 neue Grundgraphen

22181 bis 22220, wieder vier gelernte Benennungen. B/B mit vollständig
zentrierter Anpassung der neuen Gewichte. Die kleine Änderung aus dem
vorherigen Versuch entfällt wegen fehlenden Vorteilnachweises. Nach
320 Trainingspaaren folgt die Testreihe mit den bekannten zwei
Lichtstufen, den bisher ausgesparten Masken und einer neuen
Klassenreihenfolge pro Graph.

Nach jeder Pause beginnt **vor** dem aktuellen Bild eine Reihe
getrennter Modellkopien. Jede Kopie sieht dieselbe Maske bei Licht 190
oder 235. Wir sperren nur bei diesem Bild entweder keine der neu
hinzugekommenen hemmenden Synapsen, nur die zu den Eingabezellen,
nur die zu den Ausgängen oder beide Gruppen. Eventuell noch anstehende
Übertragungen der gesperrten Verbindungen werden gezählt und entfernt.
Nur der unveränderte Zweig mit der planmäßigen Helligkeit bestimmt die
Vorgeschichte des nächsten Versuchs. Die Reizfolge dieses Zweigs wird
mit einem unabhängigen Durchlauf ohne Verzweigungen verglichen.

Bei 160 und 255 wiederholen wir die Messung mit und ohne die gesamte
neue Hemmung als zusätzliche Prüfung der Grenzen. Diese beiden Stufen
werden bei der primären Bewertung ausgelassen.

## Entscheidung

Für jede Stufe 1.920 Bildpositionen mit jeweils vier Benennungen.
Die beiden Besuche derselben Maske bleiben verschiedene Kontexte.
Primär vergleichen wir die Differenz intakt minus beidseitig gesperrt
bei 235 mit derselben Differenz bei 190. Ein helligkeitsabhängiger
Vorteil verlangt einen Anstieg um mindestens 96 vollständig benannte
Bildpositionen und einen positiven Unterschied auf mindestens 26 der
40 Grundgraphen. Zusätzlich prüfen wir, ob sich bei 190 mindestens
96 fehlende Zielreaktionen mehr als bei 235 durch die Sperre aufheben
lassen. Der Vergleich verwendet die Differenz der Anzahlen, mit
umgekehrten Wechseln als Verlust. Wir trennen die Wirkungen der beiden
Kontaktgruppen und berichten die Fehlertypen. Die Versuche messen den
Einfluss der Hemmung während der aktuellen Antwort. Sie beantworten
keine Fragen zu ihrer Wirkung auf die gesamte Vorgeschichte.
