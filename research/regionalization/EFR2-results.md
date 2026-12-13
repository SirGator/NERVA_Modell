# EFR2 · Wie weit trägt das vertraute Fragebild?

[Plan](EFR2.md) · [Messung](https://github.com/SirGator/NERVA_Modell/blob/c0e1a3f5694c405248cfca9fa99cd29be123ae84/research/intrinsic/retinal_wording.py) · [Geometrische Kontrolle](../examples/retinal_geometry.rs) · [Tests](../intrinsic/test_retinal_wording.py)

**Beim Wechsel von „letter“ zu „symbol“ erzielte D über
alle 128 abgetasteten Stellen des Fragetexts 81,28 %
balancierte Treffer. An den tatsächlich geänderten Stellen
waren es nur 8,64 %. Bei umgestellter Wortfolge lag die
Trefferquote im Fragebereich in allen Varianten bei rund 50 %.**

## Was die Schaltungen wahrnehmen konnten

Wir verwendeten das erste Fragebild in Fenster 9 von [H271](../intrinsic/H271-results.md).
Die beiden Ordnerlisten blieben je Frage gleich. Statt des früheren
„Give the first letter …“ erschien „Show the first letter …“,
„Give the first symbol …“ oder „In the last folder name give the
first letter.“ Je Block standen beide Listen mit je zwei Fragen
zu Anfang oder Ende eines Namens auf dem Bildschirm.

Die [EFR1b](EFR1-results.md)-Netze erhielten je 128 Bildstellen
der Frage und der Liste, gezogen aus den in H268 wechselnden
Stellen. Verwendet wurde exakt die gespeicherte Zuordnung.
Die folgende Tabelle zählt geänderte binäre Stellen über je
vier Bilder im Vergleich zum ersten Block. Eine Stelle kann
in mehreren Durchgängen zählen.

| Fassung | Ganzes Bild | Ausgewählte Fragestellen | Ausgewählte Listenstellen |
|---|---:|---:|---:|
| Give, letter | 0 | 0 | 0 |
| Show | 2 936 | 0 | 0 |
| symbol | 4 144 | 64 | 0 |
| Umgestellt | 27 364 | 244 | 0 |

**Die Ersetzung von „Give“ durch „Show“ war für die Schaltungen
unsichtbar.** Alle 734 geänderten Bildpunkte je Versuch lagen
außerhalb der Stichprobe. Die beiden Fassungen erzeugten
identische Antworten bis hin zu allen Kontrollausfällen. Die
vier ersten Eingaben stimmten zudem mit den zugehörigen
Fragebildern aus H269 in der Stichprobe überein. Insgesamt
erreichten zwölf verschiedene Muster die Schaltungen.

In der ersten Fassung unterscheiden sich die beiden Fragerollen
an allen 128 Fragestellen. Bei „symbol“ blieben 104 Unterschiede und
bei der Umstellung 60. Die beiden Listen änderten sich beim
Wechsel des Wortlauts an keiner ausgewählten Stelle.

Vier Proben deckten nacheinander je ein Viertel der Bildstellen
mit allen ihren Zellkopien ab. Pro Zelle zählt nur die Antwort
bei verdeckter Eingangsposition. Wir mitteln die Trefferquoten
für beide Bitwerte mit gleichem Gewicht. 50 % entsprechen einer
konstanten Ausgabe. Die Messung betrifft die Ergänzung eines
Bildes im Nachlauf ohne Verbindung zum Gast. Keine der hier
untersuchten Zellen war für die Tasten in H271 zuständig.

## Was die Netze ergänzten

Ausgangspunkt waren die 36 Entwicklungen mit 1 024, 4 096 oder
16 384 Zellen und den Startwerten 71, 83 und 97. Alle hatten
zuvor zwölfmal dieselben 16 H268-Bilder erhalten. A behielt
seine anfänglichen Quellen. B verglich für den Austausch die
lokale Mitaktivität. C ergänzte Konkurrenz und ein örtliches Feld.
D veränderte außerdem die Schwelle, schützte bestätigte Kontakte
stärker und prüfte gelegentlich entfernte Quellen. G ist der
unten beschriebene Vergleich zu B.

Alle Angaben sind Mittelwerte in Prozent über neun Läufe pro
Arm. Jede Zelle der Tabelle gibt die Trefferquote **insgesamt /
Frage / Liste** an. „Show“ entspricht exakt der ersten Spalte.

| Arm | Give und Show | symbol | Umgestellt |
|---|---:|---:|---:|
| A | 50,84 / 50,02 / 51,64 | 50,91 / 50,15 / 51,57 | 51,17 / 49,53 / 52,45 |
| B | 63,56 / 72,28 / 54,39 | 59,84 / 64,76 / 54,32 | 53,11 / 50,00 / 54,78 |
| C | 71,15 / 85,98 / 55,74 | 65,96 / 75,18 / 55,94 | 55,59 / 50,66 / 57,39 |
| D | 76,20 / 93,31 / 58,74 | 70,24 / 81,28 / 59,10 | 57,19 / 49,88 / 61,17 |
| G | 52,77 / 53,32 / 52,18 | 52,37 / 52,51 / 52,18 | 51,56 / 49,84 / 53,03 |

Der Vergleich allein an den geänderten Stellen zeigt, wie stark
die unveränderten Teile zur Gesamtleistung beitragen. Als
Kontrolle verwenden wir die bisherige neuronale Antwort auf
das zugehörige Bild des ersten Blocks. Die zwei Spalten je
Fassung sind wieder balancierte Trefferquoten in Prozent.

| Arm | symbol | Frühere Antwort | Umgestellt | Frühere Antwort |
|---|---:|---:|---:|---:|
| A | 49,72 | 50,23 | 49,36 | 50,32 |
| B | 30,07 | 27,28 | 48,44 | 27,70 |
| C | 16,17 | 13,57 | 47,14 | 14,23 |
| D | 8,64 | 6,54 | 45,49 | 6,97 |
| G | 47,04 | 47,41 | 49,31 | 47,50 |

Bei „symbol“ änderten die Zellen in D an den geänderten
Stellen nur 4,13 % ihrer Antworten. Ohne Gewichtung der
Bitklassen entsprachen 91,37 % der Antworten dort dem alten
Bildwert. Nach der Umstellung änderten sich an den betroffenen
Stellen 48,03 % der Antworten. Das hob die Leistung gegenüber
der alten Antwort deutlich an. Die balancierte Quote blieb
unter 50 %. Die beiden Vergleiche betreffen unterschiedliche
Teilmengen und sind keine Lernschritte.

## Welche Gruppe zur bevorzugten Frage beitrug

Die Gruppengrenzen, die ausgewählte Gruppe und ihre bevorzugte
Frage stammen aus H268 in EFR1b. Wir unterbrachen die ausgehende
synaptische Übertragung der Gruppe. Feld und Konkurrenz blieben
bestehen. Der Verlust auf der anderen Frage wird vom Verlust
auf der bevorzugten Frage abgezogen. Davon ziehen wir den
mittleren Unterschied aus vier Kontrollen ab. Die Kontrolle
enthält pro Bildstelle gleich viele Zellen wie die untersuchte
Gruppe und hat mit ihr so wenig Zellen wie möglich gemeinsam.

Die Tabelle nennt die bereinigten Verluste in Prozentpunkten
und in Klammern die Zahl positiver Vergleiche unter neun.
Positive Werte bedeuten einen stärkeren selektiven Ausfall
als bei gleichem Eingang und kleinstmöglicher Überlappung.

| Arm | Give und Show | symbol | Umgestellt |
|---|---:|---:|---:|
| A | −0,01 (3) | +0,31 (4) | −0,03 (4) |
| B | +1,59 (9) | +1,03 (9) | +0,07 (3) |
| C | +1,46 (9) | +0,79 (9) | −0,08 (5) |
| D | +0,58 (8) | +0,63 (7) | −0,01 (5) |
| G | +0,71 (8) | +0,12 (7) | +0,14 (5) |

In A, B und C bevorzugten alle ausgewählten Gruppen schon
in H268 die Frage nach dem Ende des ersten Namens. In D waren
es sieben von neun. Bei „symbol“ blieb die Aktivitätspräferenz
in allen 36 Originalnetzen erhalten. Bei umgestellter Frage
blieb sie in A einmal, in B sechsmal und in C und D je
achtmal erhalten. In C und D ging der selektive Beitrag zur
Bildleistung trotzdem im Mittel gegen null.

Die Kontrollwahl beeinflusste die Größe des Effekts. Im
Folgenden stehen pro Zelle die drei bereinigten Verluste
für **Give / symbol / Umstellung**, jeweils in Prozentpunkten.
Die erste Kontrolle mischt die Gruppenzugehörigkeit innerhalb
der Kopien jeder Bildstelle. Die letzte erhält zusätzlich die
Verteilung des Ausgangsgrads innerhalb jeder Bildstelle exakt.
Innerhalb dieser kleineren Mengen wird der Schnitt minimiert.

| Arm | Nur gleicher Eingang | Zusätzlich gleicher Ausgangsgrad | Gemeinsame Zellen bei kleinstem Schnitt / mit Gradkontrolle |
|---|---:|---:|---:|
| A | −0,01 / +0,25 / +0,13 | −0,08 / −0,22 / −0,03 | 0,48 % / 36,04 % |
| B | +1,11 / +0,64 / −0,06 | +0,57 / +0,44 / −0,29 | 3,43 % / 40,59 % |
| C | +1,12 / +0,68 / −0,20 | +0,54 / +0,22 / −0,17 | 3,69 % / 37,18 % |
| D | +0,02 / +0,20 / +0,01 | +0,06 / +0,30 / +0,07 | 59,94 % / 75,31 % |
| G | +0,45 / −0,01 / +0,08 | +0,26 / −0,14 / −0,04 | 3,43 % / 34,76 % |

Mit gleichem Ausgangsgrad wurden exakt gleich viele Kontakte
unterbrochen. Zugleich blieben wesentlich mehr Zellen beiden
Ausfällen gemeinsam. Einen Rückgang des gemessenen Effekts
kann man deshalb keinem der beiden Faktoren allein zuordnen.

## Gleicher Austauschplan mit zufälligen Nachbarn

Bei B rekonstruieren wir nach jeweils vier Bildern die gewechselten
Quellen. In G bleiben Ausgangsgraph, Bildstellen, Zeitpunkte,
Zielzellen und Kontaktplätze fest. Nur die neue Quelle wird
zufällig aus den jeweils 16 Nachbarn links und rechts gewählt.
Schon belegte Quellen scheiden aus. Der neue Kontakt startet
ohne Bestätigung und lernt mit der Regel von B. Der Zufallsstart
ist der jeweilige Netzstartwert plus 275. Auch in G verwenden
wir für die Ausfälle die ursprünglichen Gruppen von B.

Alle 640 950 Austausche der neun B-Läufe erhielten in G
denselben Zeitpunkt, Empfänger und Platz. Die Tabelle zeigt
die Differenz **B minus G** in Prozentpunkten. In Klammern
steht die Zahl der höheren B-Werte unter neun Paaren.

| Fassung | Gesamt | Frage | Liste |
|---|---:|---:|---:|
| Give und Show | +10,79 (9) | +18,96 (9) | +2,21 (9) |
| symbol | +7,46 (9) | +12,24 (9) | +2,15 (9) |
| Umgestellt | +1,55 (9) | +0,16 (4) | +1,74 (9) |

Die Auswahl nach Mitaktivität trug in dieser Anordnung
besonders zur Ergänzung vertrauter Schriftbilder bei. Auf
dem umgestellten Fragetext reichten die Unterschiede von
−1,65 bis +2,64 Prozentpunkten. Ein verlässlicher Vorteil auf
der geänderten Wortfolge ist damit offen.

Der Eingriff trennt die Wahl der Quelle bei festem Plan.
Die Auswahl der Zeitpunkte, Empfänger und zu ersetzenden Kontakte
enthält weiterhin Information aus B. Gruppengrenzen aus B können
für G ungeeignet sein. Pro Netz gab es nur einen zufälligen
Austauschverlauf. Die neun Vergleiche je Arm beruhen auf drei
Größen und denselben drei Startwerten.

## Nachweise und Wiederholung

Alle 36 Originalverläufe stimmten über 192 Lernbilder in den
Antworten, Impulszahlen, Bestätigungszuwächsen und Austauschzahlen
mit EFR1b überein. Nach Bild 16 und 192 prüften wir Graphen,
Kontaktstufen und Schwellen. Die H268- und H269-Antworten nach
Bild 192 stimmten exakt. Die getrennte Implementierung von B
erhielt zur Kontrolle zunächst die ursprünglichen Quellen.
Sie reproduzierte in allen neun Fällen die Entwicklung, die
vollständigen H271-Maskenproben und alle 13 Ausfallantworten
je Bild für die verdeckten Stellen. Erst dann lief G ohne
Übergabe der ursprünglichen neuen Quellen.

[Lean zur unvermeidbaren Überlappung](https://github.com/SirGator/NERVA_Math/blob/e9ca01df479c9a0cdde41c473230cd9e0c14e16e/research/validation/CheckRegionalOverlap.lean)
beweist die Untergrenze je Sensor und für die Summe über
getrennte Sensorgruppen. Die tatsächlichen Leistungsunterschiede
sind empirische Ergebnisse.

Ab research mit dem archivierten [EFR1b-Programm](../examples/retinal_regions.rs)
und [NERVA](https://github.com/SirGator/NERVA/tree/b4f8fff1225ca80003b0cdf8163cae77b7f1d20e/src)
aus derselben Fassung. Die Zusatzschaltung wurde in einer
separaten Kopie kompiliert. Das Ziel muss frei von früheren
Messreihen sein. Zwei Rust-Tests und zwölf Python-Tests
bestanden. Die Messung lief unter 8 GiB ohne Swap.

```sh
cargo build --offline --locked --release --example retinal_geometry
cargo test --offline --locked --release --example retinal_geometry
python -B -m unittest intrinsic.test_retinal_wording intrinsic.test_retinal_regions
python -B -m intrinsic.retinal_wording "$INTR" "$EFR1B" "$PROGRAM" "$GEOMETRY" "$EFR2"
```

Die lokalen NPZ-Dateien enthalten je Lernbild die drei Impulszahlen,
die Antwort aller Zellen, die eingehenden und gruppenübergreifenden
Signale sowie die Austausche. Für die Prüfungen enthalten sie alle
Maskenproben, Ausfälle, Grade und Antworten je Bild. Die Prüfsummen
der einzelnen Läufe stehen in runs.jsonl.

| Privater Nachweis | SHA-256 |
|---|---|
| Ursprüngliches Programm | `3f13933772e4575d60a4fe7a072a21bb72d2536f3efa43aa4bf5dc42377db01c` |
| Geometrische Kontrolle | `9697898b3843226305562ccf19276933df96a128d31dec2986acb7a64a703b7c` |
| retina.npz | `5638db50f45411b70c39d65ad17fdc986ef906198a574c538e90a526fc7e44b4` |
| runs.jsonl | `ce24d610ac3356bf1424ebff725942f6889ddc2a05826fc7424f0425993597f2` |
| summary.json | `2b76133e0b206508faf4bafaadc27cee8f3c0b0c8882de0c775de58f6c7b949d` |
