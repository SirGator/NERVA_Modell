# H261 · Eine einzelne Antwort in allen zwölf Durchgängen

[Versuchsplan](H261.md) · [Gastlauf](https://github.com/SirGator/NERVA_Modell/blob/3d075afc76ad9c394074d613d632e16694ed5723/research/intrinsic/edge_context_study.py) · [Prüfung](https://github.com/SirGator/NERVA_Modell/blob/fdeca9bffcc3c2c2fae5d387b08b8d0bbe68296c/research/intrinsic/edge_context_audit.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/b21902926debe1b51ac6307e33ad014c65b4539a/research/validation/CheckNeighbourRoles.lean)

**11 von 12 Doppelaufgaben gelangen.** Bei der früheren
Prüfung [H257](H257-results.md) waren bei denselben Namen
und Fragen zwölf zusätzliche Tasten stehen geblieben. Nun
gab es keine zusätzliche Taste. In einem Fall blieb die
erste Antwort falsch.

## Sichtbarer Ablauf in Debian 13

Das Labor richtete die Ordner in Thunar ein. Die Datei
Aufgabe.txt und das Terminal waren vorab geöffnet. NERVA
erzeugte jedes Mal l, s und Enter einzeln. Die sichtbare
Ordnerliste blieb beim externen Wechsel des Fragetextes
erhalten. A fragt nach dem ersten Zeichen des letzten Ordners,
B nach dem letzten Zeichen des ersten Ordners. Die Antworten
blieben ohne Enter an der Eingabezeile stehen.

| Erster und letzter Ordner | A erwartet | A sichtbar | B erwartet | B sichtbar |
|---|---|---|---|---|
| Brinxx und Ymint | y | y | x | x |
| Brinxy und Ymint | y | y | y | **x** |
| Brinyy und Xmint | x | x | y | y |
| Brinyx und Xmint | x | x | x | x |
| Brinax und Ymint | y | y | x | x |
| Brinay und Xmint | x | x | y | y |

In den 84 freien Fenstern nach dem jeweils ersten Buchstaben
lieferte der Zusatzweg ausschließlich einen Ruhevorschlag.
Es kam zu keinem weiteren Motorimpuls. Auch die falsche
Antwort wurde so beibehalten. Das ist keine Fehlererkennung.

## Welches Ende war gemeint?

Bei Brinxx und Brinyy passte ein Vorbild an zwei Orten, am
ursprünglichen Ort und zehn Pixel rechts. Bei Brinax und
Brinay passte jeweils eines nur am verschobenen Ort. Bei
Brinxy und Brinyx gab es zwei passende Vorbilder an verschiedenen
Orten. Für A schlugen beide dasselbe Zeichen vor. Für B
erreichten beide Buchstaben das Relais. Die Motorzellen für
x und y erzeugten in beiden Fällen 19 und 18 Impulse. Es gewann
zweimal x, einmal zu Recht und einmal zu Unrecht.

Die [Auslese H260](H260-results.md) verwendet einen extern
konstruierten Vergleich mit lokal erlernten Kontakten aus
H248. Die Parameter stammen aus der Untersuchung bekannter
Aufnahmen. Alle Durchgänge starteten am selben Zustand einer
Million Kernzellen. Der Versuch zeigt den Effekt des geänderten
Abrufs auf bekannte Bedingungen. Die Gegenrechnung
[H263](H263.md) trennt Gruppierung und Nachbarpixel. Für den
gezielten Tausch mit sonst identischer Liste siehe [H262](H262.md).

## Aufzeichnung und Nachlauf

Die 48 eigenen Tasten waren von der Einrichtung getrennt.
Alle 204 verlustfreien Sensorbilder enthielten die richtige
Aufgabe. Der Nachlauf reproduzierte alle 204 neuronalen
Antworten und zwölf Endzustände exakt. Der Gastfilm enthält
3 245 Bilder in 324,5 Sekunden einschließlich 106 Wiederholungen.
Bei 958 geprüften Kamerabildern lagen 28 Pixel in zwei Bildern
(1520 und 3118, ab null) über der Helligkeitstoleranz von 24.
Der größte Fehler betrug 32. Die zweite Prüfung verglich die
komprimierten Aufgabenzeilen mit allen 47 Texten. Der Abstand
zur nächsten Alternative übertraf den doppelten Fehler in
jedem Bild um mindestens 109 Stufen. Die Überschreitungen
betreffen ausschließlich die komprimierte Kamera.

Ab research mit privaten Vorgängern, separatem Gast und freiem H261.

```sh
export OPENBLAS_NUM_THREADS=1
mkdir "$INTR/H261"
python -B -m intrinsic.edge_context_study "$INTR/H261" --guest "$GUEST"
python -B -m intrinsic.edge_context_audit "$INTR/H261"
```

| Privater Nachweis | SHA-256 |
|---|---|
| Versuch | `8a5a548eff4f27272874884c03cbdbb7fd05dfb1ecf802a1d6b8095bf107a14f` |
| Gastfilm | `63bb341521db7b96dbd6119a6923c65f04f4eb50613b548b04c9c4ac782898b9` |
| Messverlauf | `0b1f0f5b09ef6fc93003489117b3da8d613df093725e68937cdf2f83ed6afa64` |
| Prüfung | `4921d0d88a3119d523d997d16811e71ba09082d2c1fddf42c0708498933d6ced` |
