# H167 · Was kommt von der Satzstellung an der Zelle an?

[Plan](H167.md) · [Berechnung](clause_current.py) · [Tests](test_clause_current.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/a63200fdfa11dfa359d30d79bb9dc9699a01218c/research/validation/CheckClauseCurrent.lean) · [Wiederholung](H166-reproduction.md)

## Vom Bildschirm zum lokalen Strom

In [H166](H166-results.md) wechselt die Aufforderung zwischen
Kopieren und Warten. Die vier Texte ordnen dieselben Wörter
unterschiedlich an. Wir vergleichen die Eingänge der Kontextzellen,
während w oder x gerade zu sehen ist. Diese Zellen verwenden in
diesem Moment die vorherige Vorschau mit leerem Terminal.

Wir ordnen die Werte in der Folge 34, 35, 36, 37 und nennen sie
a, b, c und d. Für die Aufträge a und c soll der Buchstabe
kopiert werden. Für b und d soll das Netz still bleiben.
In a und d steht „copy“ jeweils vor „wait“. In a und b steht
„Please“ am Anfang. Der Kontrast a − b + c − d erfasst, ob sich
der Unterschied zwischen den Verbreihenfolgen mit der Stellung
von „Please“ ändert.

**Kein einzelner gedämpfter Bildpunkt hatte einen von null
verschiedenen Kontrast dieser Art.** Die Texte selbst sind
deutlich verschieden. Addiert man aber die zwei Kopierbilder,
ergibt sich an jedem Punkt und in jeder Farbe genau die Summe
der zwei Wartebilder. Dadurch kann keine feste gewichtete Summe
dieser Farbwerte mit anschließender Schwelle alle vier Fälle
richtig einordnen.

Geordnete Paare von 2 × 2 Bildfeldern über die gesamte Fläche
enthalten eine solche Wechselwirkung. Von 4 096 Häufigkeiten
hatten 463 einen von null verschiedenen Kontrast. Die verwendete
ganzzahlige Wurzelkodierung verlor ihn in 160 Kanälen. In 62
anderen Kanälen entstand er erst bei der Kodierung. Damit blieben
365 Eingänge mit Wechselwirkung übrig. Diese Zahlen stimmten
zwischen den zwölf Gruppen überein.

| Abstand in Pixeln | Rechts roh | Rechts kodiert | Unten roh | Unten kodiert |
|---|---:|---:|---:|---:|
| 4, 8, 16, 24 jeweils | 0 | 0 | 0 | 0 |
| 32 | 69 | 25 | 0 | 0 |
| 48 | 103 | 62 | 0 | 0 |
| 64 | 142 | 100 | 0 | 0 |
| 96 | 149 | 118 | 0 | 60 |

## Was tragen die gelernten Kontakte bei?

Die sechs Lernstände hatten jeweils 1 000 000 Kernzellen
und dieselben 118 784 möglichen Kontextkontakte. Die Tabelle
unterscheidet die gespeicherten Koeffizienten ungleich null,
die Zahl der tatsächlich von null verschiedenen Beiträge zum
Strom über alle 29 Zellen je Vorschau und die Beiträge zur
Wechselwirkung an einer einzelnen Vorlagenzelle. Die Spanne
umfasst alle 16 Prüfungen pro Lernstand.

| Lernbild | Vorführung | Koeffizienten | Beiträge je Vorschau | Zur Wechselwirkung je w oder x |
|---|---|---:|---:|---:|
| Aktuell | Passend | 14 639 | 14 519–14 625 | 263 |
| Aktuell | Umgekehrt | 14 640 | 14 520–14 640 | 263 |
| Aktuell | Gemischt | 14 636 | 14 516–14 625 | 263 |
| Vorher | Passend | 30 225 | 30 180–30 195 | 331 |
| Vorher | Umgekehrt | 30 225 | 30 180–30 210 | 331 |
| Vorher | Gemischt | 30 225 | 30 165–30 195 | 331 |

Alle 2 784 Ströme bei sichtbarer Vorlage ließen sich aus der
vorigen Bildaufnahme und dem jeweiligen Speicherstand exakt
rekonstruieren. Bei der Differenzbildung über vier Texte fallen
die Zentrierungsterme weg. Die Summe der Beiträge aus den 16
Richtungs- und Abstandsgruppen ergab in allen zwölf Fällen
den direkt gemessenen Kontrast.

## Würde eine andere Schwelle reichen?

Für die lokale Abklingrate gilt langsam ab null und schnell
unter null. Alle 48 Ströme der jeweiligen Vorlagenzelle waren
bei den vier neuen Texten negativ. Eine andere gemeinsame
Schwelle für einen Buchstaben und einen Lernstand müsste für
die Kopieraufträge höchstens min(a,c) und für die Warteaufträge
größer als max(b,d) sein.

Lean beweist, dass der doppelte Abstand dieser Grenzen genau
der Wechselwirkung i abzüglich des größeren der beiden absoluten
Haupteffekte entspricht.

```
s = a + b − c − d
v = a − b − c + d
i = a − b + c − d
2 (min(a,c) − max(b,d)) = i − max(|s|, |v|)
```

**Bei allen zwölf Gruppen übertraf der Betrag des Verbeffekts
|v| den Betrag der Wechselwirkung |i|.** Auch die umgekehrte
Zuordnung ließ sich damit in keiner Gruppe vollständig trennen.
Bei den passenden und gemischten Vorführungen lag die Obergrenze
bei drei von vier richtigen Raten, bei den umgekehrten bei zwei.
Für die umgekehrte Zielrichtung waren diese Grenzen vertauscht.
Im Experiment blieb die Schwelle unverändert bei null.

Ein Beispiel liefert w nach passendem Unterricht mit dem vorigen
Bild. Für die beiden Kopieraufträge lagen die Ströme bei
−271 073 344 und −2 506 251 328. Die beiden Warteaufträge
ergaben −3 942 994 624 und −1 010 459 968. Der zweite Kopierwert
liegt also unter einem Wartewert. Trotz positiver Wechselwirkung
von 2 176 129 920 liegt der Betrag des Effekts der Verbreihenfolge
mit 5 167 712 640 deutlich höher.

Das belegt eine Begrenzung des konkreten gelernten Signals
auf diesen vier Ansichten. Es schließt andere Lernfolgen, andere
Kontakte oder ein Zusammenspiel mehrerer Zellen nicht aus.
[H168](H168-results.md) prüft den Einfluss der übrigen Zellen
auf die erste freie Wahl. Die lokale Auswertung steht in
`setup-H166/currents.json` mit SHA-256
`bcdc885be91fd2b47e881eada0b1c86c93031de8f46347ef35566cb42d702c0e`.
