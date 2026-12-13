# H260 · Getrennte Gruppen mit und ohne Nachbarschaft

[Versuchsplan](H260.md) · [Erzeugung der Beobachter](https://github.com/SirGator/NERVA_Modell/blob/3d075afc76ad9c394074d613d632e16694ed5723/research/intrinsic/edge_context_build.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/b21902926debe1b51ac6307e33ad014c65b4539a/research/validation/CheckNeighbourRoles.lean)

Beide Beobachter lesen denselben vollständigen Zustand von
[H248](H248-results.md). Der Kontrollarm prüft die 3 676
wechselnden Stellen in vier Gruppen. Mit zwei Nachbarpixeln
je Seite ergeben sich 7 047 Stellen über dieselben Gruppen.
Die Zahl der unterrichteten Kontakte bleibt bei 16. In beiden
Varianten leiten alle Treffer gleichzeitig an den bisherigen
Motorweg weiter. Die Aufteilung und Suche sind experimentell
vorgegeben. Bei der Prüfung bleiben die gelernten Zuordnungen
eingefroren.

## Was die Kontrolle erfasst

Im ersten Testlauf widersprach die Kontrolle ohne Nachbarpixel
der erwarteten Ruheausgabe. Auf einem künstlichen Bild aus zwei
Pixeln konnte bei bestätigten Kontakten das erste Pixel eine
Taste und das zweite gleichzeitig Ruhe vorschlagen. Der alte
Test erwartete allein die Taste. Wir prüften daraufhin explizit
beide Lagen und die Konkurrenz. Bei erweitertem Feld scheidet
die zweite Lage am Bildrand aus. Der Eingriff betraf die
Testannahme. Beide Programme bestanden danach je 29 Tests,
einschließlich Zeilengrenzen, doppelter Stellen, unvollständiger
Überdeckung und gemeinsamer Verschiebung aller Nachbarpixel.

Lean beweist für die Viereraufteilung bei gegebener Maske,
dass bei unveränderter Präsenz der Treffer in allen Gruppen
auch die Vereinigung der Ausgänge gleich bleibt. Die Fundorte
dürfen dabei wechseln. Ein konstruiertes Tauschpaar liefert
bei beiden Reihenfolgen beide Vorschläge. Eine gemeinsame
Umgebung mit genau einer passenden Lage kann die Konkurrenz
ausschließen, wenn der Zieltreffer erhalten bleibt und jede
andere Vorlage an mindestens einer Stelle dieser Gruppe
abweicht. Über die Wahl des gesamten Netzes entscheidet der
Satz nichts.

Die Prüfung im Gast erfolgt in [H261](H261.md) und
[H262](H262.md). Die Motorwirkung der beiden Änderungen
untersucht [H263](H263.md) auf übereinstimmenden Vorgeschichten.
Der ursprüngliche Abruf von H254 bleibt verfügbar.

Ab research mit den privaten Vorgängern ab H248 und freiem H260.

```sh
mkdir "$INTR/H260"
OPENBLAS_NUM_THREADS=1 python -B -m intrinsic.edge_context_build "$INTR/H260"
```

| Privater Nachweis | SHA-256 |
|---|---|
| Lernstand | `292185638be8b0273769f1b32fbf3e1c5dcc36d0343178a9a324f8d28d79a530` |
| Vier Gruppen | `c9740af207cd1f969d6ac7c31b8d617759a2dec7544ece6458b52e800f160977` |
| Vier Gruppen mit Rand | `dc3700894fb34307a64e876e8c7546280bd00ecdd1682f52df3584b21ef4da0d` |
| Herkunft und Quellstände | `4b8ce487237fa0e06e946027db8c382b85e68ccbb2e225627e8935243360675e` |
