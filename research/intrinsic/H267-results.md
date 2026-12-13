# H267 · Vier getrennt gelernte Bildränder

[Plan](H267.md) · [Kalibrierung](https://github.com/SirGator/NERVA_Modell/blob/42bc17f2c2435b0cba74ac8069286107987a4154/research/intrinsic/margin_build.py) · [Lean zum Rand hinter einem Zeichen](https://github.com/SirGator/NERVA_Math/blob/6ffdbddaaa67d4e895cb8c42c7c9ec997c202b32/research/validation/CheckFollowingInk.lean)

Aus 136 früheren Sensorbildern des verbundenen Arms von H249
übernahm der Beobachter die vier Grenzpaare, die [H266](H266-results.md)
getrennt nachgerechnet hatte. Nur eindeutige örtliche Lagen trugen
zur Kalibrierung bei. Die Bezeichnungen der Gruppen stammen aus
der nachträglichen Sichtprüfung.

| Bereich | Beitragende Bilder | Reichweiten links und rechts | Zusätzliche Pixel beim Abruf | Geprüfte Bildstellen |
|---|---:|---|---|---:|
| Frage | 64 | 16 und 16 | 2 und 2 | 6 420 |
| Erster Name | 104 | 12 und 16 | 2 und 6 | 136 |
| Eingabe | 104 | 16 und 16 | 2 und 2 | 456 |
| Letzter Name | 104 | 16 und 2 | 16 und 2 | 219 |

Die unabhängige Bildrechnung bestätigte alle 136 Schritte.
Nach 54 Bildern unterbrachen wir eine zweite Kalibrierung.
Wiederherstellung und restliche 82 Bilder lieferten denselben
vollständigen Speicher wie der ununterbrochene Lauf. Kennung
SHA-256 `967fa0172c57b30636143ec8bc7a845056e85f16ae3198b2715a8ffaeaef20fc`.
Im Hauptarm und bei einheitlichem Rand bestanden jeweils
32 native Prüfungen.

Das Labor hielt die eine Million Kernzellen bei Takt 33 840 an.
Alle 44 000 000 Bytes des Zellbereichs und alle übrigen Kopffelder
blieben gegenüber H248 gleich. Nur die zwölf Zahlen zu den
Reichweiten und Beobachtungshäufigkeiten kamen hinzu.
Die entwickelte Ausleseregel beruht auf den bekannten Fehlern.
Sie vergleicht Bildausschnitte. Ob die Fundorte bis zu einer
anderen Taste wirken, prüfen H268 bis H270.

Lean beschreibt Bedingungen, unter denen zusätzliche Bildstellen
einen Kandidaten mit nachfolgender Schrift ausschließen. Wie viel
Abstand dabei nötig ist, hängt von den sichtbaren Pixeln ab.
Daraus folgt keine allgemeine Erkennung eines Wortendes.
