# H236 · Andere Desktop-Leiste, andere Aktivität, gleiche Tasten

[Plan](H236.md) · [Kreuzvergleich](panel_cross.py) · [Tests](test_panel_cross.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/27b2fa64d0808cd9c41c5a97ba96d2e583245de8/research/validation/CheckPanelCross.lean)

In [H234](H234-results.md) unterschieden sich beim ersten
Blick auf Texte 30 und 31 nach derselben Pfadausgabe außer
den 2 000 Sensorpixeln der Aufgabe noch 262 Pixel in der
oberen Leiste. Beim Austausch der Leiste in beiden Richtungen
**blieben alle acht freien Wahlen je Text unverändert**.
Die Messwerte änderten sich in jedem dieser Fenster.

## Die vier ersten Wahlen

Die ersten neun Eingaben und Netzantworten beider Folgen
stimmten vor dem Textwechsel überein. In Fenster 9 waren
alle übrigen Bildbereiche identisch. Wir wiederholten beide
Originale und kreuzten die oberen 27 Zeilen beider Sensordaten.
Der Austausch blieb bis zum Ende wirksam. Die Leiste selbst
war innerhalb jeder zweiten Aufgabe unverändert.

| Text | Leiste aus | Vertraute Muster | Fehlend l / p | Kernimpulse | Motorimpulse | Taste |
|---|---|---:|---|---:|---:|---|
| 30 | 30 | 16 560 | 4 / 25 | 3 581 412 | 340 | l |
| 30 | 31 | 16 560 | 4 / 25 | 3 511 728 | 330 | l |
| 31 | 31 | 16 836 | 376 / 10 | 3 551 834 | 332 | e |
| 31 | 30 | 16 836 | 376 / 10 | 3 621 474 | 340 | e |

Bei Text 30 lautete die ganze Folge `l s Enter` und fünf
Pausen. Bei Text 31 lautete sie `e j g e e Enter Enter` und
eine Pause. Der Fehler blieb in der Kontrolle bestehen.
Für die beiden untersuchten Leisten und diese Vorgeschichte
erklärt der unterschiedliche Text die Wahl im ersten Fenster.
Die Motorik kann auf andere Leisten oder eine andere
Vorgeschichte anders reagieren.

Die Kontrolle war ein externer Austausch von Sensorpixeln in
einem isolierten Nachlauf. Nur die beiden Originale stammen
aus echten Handlungen im Gast. Lean zeigt die Aussagekraft
und Grenzen der vier Beobachtungen. Gleichbleibende Wahlen
lassen Veränderungen des internen Zustands zu.

Ab `research/` mit den privaten H234-Daten und 8 GiB ohne Swap.

```sh
python -B -m unittest intrinsic.test_panel_cross
python -B -m intrinsic.panel_cross "$INTR/H234" "$INTR/setup-H236/results.json"
```

SHA-256 der lokalen Kontrolle
`a8af38a4cb262aafa180b6362d39cf870afcb72f6d0dbf7d7ffed8ea9f87aee3`.
