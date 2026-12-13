# H212 · Warum nach einem erkannten l ein Leerzeichen folgen kann

[Plan](H212.md) · [Nachlauf](relay_history.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/fe2b0b6ff5b0bf884ba835d174f7780ce7fcfdd4/research/validation/CheckRelayHistory.lean)

**Ein einziger Unterschied in der Weiterleitung während einer
externen Vorführung genügte, um zwölf Fenster später eine freie
Taste zu ändern.** Die Ursache ließ sich in beiden Richtungen
nachrechnen. Die alternative Motorik blieb vollständig außerhalb
des Gasts.

## Dieselben Bilder bis zur Wahl

Die Indizes zählen im gesamten Lernfilm ab null. Der gestörte
Verlauf beginnt bei 136. Nach einer Eingabe von l und einer
äußeren Rücktaste verliert [H209](H209-results.md) bei 163
die 78 leitenden Kontakte der lokalen l-Zelle. Die in H211
eingesetzte [Lernregel](H210-results.md) lässt diese Zuordnung
bestehen. Während einer späteren Demonstration zeigt das Terminal
dasselbe l. Beide Male ist das Senden an die Tastatur gesperrt.

| Fenster | H209 im Vollfilm | H211 im Vollfilm | Unterschied |
|---:|---:|---:|---|
| 163 | 01:48,1 | 01:48,8 | Wirkung des gelöschten l auf die Kontaktleitung |
| 188 | 02:04,6 | 02:05,4 | Vorschlag r bzw. l während der Vorführung |
| 200 | 02:11,5 | 02:12,3 | Eigene Wahl l bzw. Leerzeichen |
| 201 | 02:11,9 | 02:12,7 | Erstmals verschiedene Eingabebilder |

**Die Motorzelle für l feuerte in 188 mit der neuen Regel fünfmal,
mit der ursprünglichen keinmal.** Ihr lokaler Musterantrieb betrug
78 gegenüber −1 170. Die fünf Motorimpulse lagen in den Teiltakten
1, 3, 5, 6 und 8. Das Labor tippte in beiden Verläufen dieselbe
Demonstration. Der abweichende Vorschlag erreichte den Gast nie.

## Was bis zur freien Wahl erhalten blieb

Wir prüften beide Originalverläufe am vollständigen Motorzustand
nach jeweils 68 Fenstern und 2 176 Takten. Vom gemeinsamen Start
bis einschließlich 200 waren alle Kernankünfte an der Motorik
gleich. Der einzige Unterschied in den weitergeleiteten lokalen
Impulsen war der Beitrag für l in Fenster 188. Die lokalen
Antriebe selbst unterschieden sich auch in anderen Fenstern.

| Fenster | Impulse der l-Motorzelle H209 / H211 | Intrinsischer Strom am Ende H209 / H211 |
|---|---:|---:|
| 188 | 0 / 5 | 5,009 / −0,344 |
| 190 | 8 / 6 | 1,157 / −3,109 |
| 193 | 7 / 5 | −3,517 / −6,164 |
| 194 bis 199 zusammen | 0 / 0 | 5,485 / 3,127 nach 199 |
| 200 | 1 / 0 | 6,383 / 4,627 |

Ein Tausch allein der lokalen Weiterleitung von l in 188
reproduzierte auf beiden Seiten sämtliche 2 080 Motortakte,
65 Fensterendzustände und Vorschläge des Partners bis 200.
Zwischen 188 und 200 unterschied sich am Ende jedes Fensters
genau eine Motorzelle, die für l. Die sechs Fenster ohne l-Impuls
löschten diesen Unterschied nicht. Das Ausbleiben von Impulsen
dieser Zelle erlaubt keine Aussage über beabsichtigtes Warten.

Bei 200 feuerte keine der lokalen Musterzellen. In H209 hatten
l, Leerzeichen und a jeweils einen Motorimpuls im Teiltakt 19.
Der externe Ausleser entschied anhand der Kernankünfte mit
423 vor 410 und 398 für l. In H211 blieb l stumm und die
Leertaste gewann vor a. In einer ergänzenden Prüfung tauschten
wir nach Fenster 199 allein den intrinsischen Strom der l-Zelle
aus. In beiden Richtungen kippte die Wahl. Das belegt die
Wirksamkeit des Stroms in diesen beiden Zuständen. Die übrigen
Zustandsgrößen waren bei dieser Zusatzprüfung nicht ausgetauscht.

## Reichweite des Beweises

Lean behandelt eine deterministische Motorik, in der jeder Port
seinen eigenen Zustand weiterentwickelt. Der Ausleser darf alle
Ports vergleichen. Bei sonst gleichen Eingängen liefert der
einzelne Tausch sämtliche Zwischenstände des Partners. Ergibt
sich unter einem gemeinsamen weiteren Verlauf eine andere Wahl,
muss der Zustand des betroffenen Ports an jedem Zwischenschnitt
verschieden geblieben sein. Die Gleichheit der Eingänge, die
tatsächliche Dynamik und die Stromwerte sind Messbefunde.
Die Formulierung legt weder ein bestimmtes Zeichen noch die
Bedeutung des Auftrags fest.

Ab `research/` mit den privaten H209- und H211-Aufnahmen, dem
geprüften Motorprogramm aus H135 und einer freien Ausgabedatei.

```sh
python -B -m unittest intrinsic.test_relay_history
python -B -m intrinsic.relay_history "$INTR" "$INTR/setup-H212/results.json"
```

SHA-256 der Auswertung
`be0566d277d0f933b20b6dcca803c1bc59ed90c02dfc562444d2b660063b28b5`.
